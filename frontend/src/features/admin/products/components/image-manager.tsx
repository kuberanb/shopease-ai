"use client";

import { ArrowDown, ArrowUp, Trash2, Upload } from "lucide-react";
import Image from "next/image";
import { useRef, useState } from "react";
import { toast } from "sonner";
import { Alert } from "@/components/ui/alert";
import { Button } from "@/components/ui/button";
import { ConfirmDialog } from "@/components/ui/confirm-dialog";
import { TextField } from "@/components/ui/field";
import { Card } from "@/components/ui/page-header";
import {
  useDeleteImageMutation,
  useReorderImagesMutation,
  useUpdateImageMutation,
  useUploadImageMutation,
} from "@/features/admin/products/api";
import type { ApiError } from "@/types/api";
import type { ProductImage } from "@/types/catalog";

// The same limits as the API. The API checks them again, and also looks INSIDE the file.
const MAX_IMAGES = 8;
const MAX_BYTES = 5 * 1024 * 1024;
const TYPES = ["image/jpeg", "image/png", "image/webp"];

export function ImageManager({ productId, images }: { productId: string; images: ProductImage[] }) {
  const [upload, { isLoading: uploading }] = useUploadImageMutation();
  const [reorder, { isLoading: reordering }] = useReorderImagesMutation();
  const [removeImage, { isLoading: removing }] = useDeleteImageMutation();
  const [altText, setAltText] = useState("");
  const [problem, setProblem] = useState<string | null>(null);
  const [deleting, setDeleting] = useState<ProductImage | null>(null);
  const fileInput = useRef<HTMLInputElement>(null);

  const full = images.length >= MAX_IMAGES;

  async function onUpload() {
    const file = fileInput.current?.files?.[0];
    if (!file) return setProblem("Choose an image first.");
    // Quick checks for a quick message. The API does the real check.
    if (!TYPES.includes(file.type)) return setProblem("Choose a JPEG, PNG or WebP image.");
    if (file.size > MAX_BYTES) return setProblem("The image is larger than 5 MB.");
    setProblem(null);
    try {
      await upload({ productId, file, altText: altText.trim() }).unwrap();
      toast.success("Image added");
      setAltText("");
      if (fileInput.current) fileInput.current.value = "";
    } catch (caught) {
      setProblem((caught as ApiError).message);
    }
  }

  /** The API wants every image id, in the new order. The first one is the main image. */
  async function move(index: number, direction: -1 | 1) {
    const ids = images.map((image) => image.id);
    const target = index + direction;
    if (target < 0 || target >= ids.length) return;
    [ids[index], ids[target]] = [ids[target]!, ids[index]!];
    try {
      await reorder({ productId, imageIds: ids }).unwrap();
    } catch (caught) {
      toast.error("Could not change the order", { description: (caught as ApiError).message });
    }
  }

  async function onDelete() {
    if (!deleting) return;
    try {
      await removeImage({ productId, imageId: deleting.id }).unwrap();
      toast.success("Image deleted");
    } catch (caught) {
      toast.error("Could not delete the image", { description: (caught as ApiError).message });
    }
    setDeleting(null);
  }

  return (
    <Card className="space-y-4">
      <h2 className="text-lg font-semibold">
        Images ({images.length} of {MAX_IMAGES})
      </h2>
      <p className="text-sm text-foreground-muted">
        The first image is the main image of the product.
      </p>

      {images.length > 0 ? (
        <ul className="space-y-3">
          {images.map((image, index) => (
            <ImageRow
              key={image.id}
              productId={productId}
              image={image}
              isFirst={index === 0}
              isLast={index === images.length - 1}
              busy={reordering}
              onMove={(direction) => void move(index, direction)}
              onDelete={() => setDeleting(image)}
            />
          ))}
        </ul>
      ) : null}

      <div className="space-y-3 border-t border-border pt-4">
        {problem ? <Alert tone="danger">{problem}</Alert> : null}
        {full ? (
          <Alert tone="info">
            A product can have at most {MAX_IMAGES} images. Delete one to add another.
          </Alert>
        ) : (
          <>
            <div className="space-y-1.5">
              <label htmlFor="image-file" className="block text-sm font-medium">
                New image (JPEG, PNG or WebP, up to 5 MB)
              </label>
              <input
                ref={fileInput}
                id="image-file"
                type="file"
                accept={TYPES.join(",")}
                className="block w-full text-sm file:mr-3 file:min-h-11 file:rounded-control file:border-0 file:bg-muted file:px-4 file:font-medium"
              />
            </div>
            <TextField
              label="Description of the image (for screen readers)"
              value={altText}
              maxLength={300}
              onChange={(event) => setAltText(event.target.value)}
            />
            <Button loading={uploading} onClick={() => void onUpload()}>
              <Upload className="size-4" aria-hidden="true" />
              Upload image
            </Button>
          </>
        )}
      </div>

      <ConfirmDialog
        open={deleting !== null}
        onOpenChange={(open) => !open && setDeleting(null)}
        title="Delete this image?"
        description="It disappears from the product page at once."
        confirmLabel="Delete image"
        danger
        loading={removing}
        onConfirm={() => void onDelete()}
      />
    </Card>
  );
}

function ImageRow({
  productId,
  image,
  isFirst,
  isLast,
  busy,
  onMove,
  onDelete,
}: {
  productId: string;
  image: ProductImage;
  isFirst: boolean;
  isLast: boolean;
  busy: boolean;
  onMove: (direction: -1 | 1) => void;
  onDelete: () => void;
}) {
  const [updateImage, { isLoading: saving }] = useUpdateImageMutation();
  const [alt, setAlt] = useState(image.alt_text);

  async function saveAlt() {
    try {
      await updateImage({ productId, imageId: image.id, altText: alt.trim() }).unwrap();
      toast.success("Description saved");
    } catch (caught) {
      toast.error("Could not save the description", { description: (caught as ApiError).message });
    }
  }

  return (
    <li className="flex flex-wrap items-start gap-3 rounded-card border border-border p-3">
      <div className="relative size-20 shrink-0 overflow-hidden rounded-control bg-muted">
        <Image
          src={image.url}
          alt={image.alt_text || "Product image"}
          fill
          sizes="80px"
          className="object-cover"
        />
      </div>
      <div className="min-w-48 flex-1">
        <TextField
          label="Description"
          value={alt}
          maxLength={300}
          onChange={(event) => setAlt(event.target.value)}
        />
        <Button
          variant="secondary"
          size="sm"
          className="mt-2"
          loading={saving}
          disabled={alt.trim() === image.alt_text}
          onClick={() => void saveAlt()}
        >
          Save description
        </Button>
      </div>
      <div className="flex gap-1">
        <Button
          variant="ghost"
          size="icon"
          aria-label="Move up"
          disabled={isFirst || busy}
          onClick={() => onMove(-1)}
        >
          <ArrowUp className="size-4" aria-hidden="true" />
        </Button>
        <Button
          variant="ghost"
          size="icon"
          aria-label="Move down"
          disabled={isLast || busy}
          onClick={() => onMove(1)}
        >
          <ArrowDown className="size-4" aria-hidden="true" />
        </Button>
        <Button variant="ghost" size="icon" aria-label="Delete image" onClick={onDelete}>
          <Trash2 className="size-4" aria-hidden="true" />
        </Button>
      </div>
    </li>
  );
}
