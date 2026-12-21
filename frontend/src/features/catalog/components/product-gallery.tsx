"use client";

import { ImageOff } from "lucide-react";
import Image from "next/image";
import { useState } from "react";
import { cn } from "@/lib/cn";
import type { ProductImage } from "@/types/catalog";

/** The big image with small ones below to choose from. Only the first image loads at once. */
export function ProductGallery({ images, name }: { images: ProductImage[]; name: string }) {
  const [selected, setSelected] = useState(0);
  const current = images[selected];

  if (!current) {
    return (
      <div className="flex aspect-square items-center justify-center rounded-card bg-muted text-foreground-muted">
        <ImageOff className="size-12" aria-label="No image" />
      </div>
    );
  }

  return (
    <div className="space-y-3">
      <div className="relative aspect-square overflow-hidden rounded-card bg-muted">
        <Image
          src={current.url}
          alt={current.alt_text || name}
          fill
          sizes="(min-width: 1024px) 50vw, 100vw"
          className="object-contain"
          priority={selected === 0}
        />
      </div>
      {images.length > 1 ? (
        <ul className="flex gap-2 overflow-x-auto" aria-label="Product images">
          {images.map((image, index) => (
            <li key={image.id}>
              <button
                type="button"
                onClick={() => setSelected(index)}
                aria-label={`Show image ${index + 1} of ${images.length}`}
                aria-pressed={index === selected}
                className={cn(
                  "relative size-16 shrink-0 overflow-hidden rounded-control border-2 bg-muted sm:size-20",
                  index === selected ? "border-primary" : "border-transparent",
                )}
              >
                <Image src={image.url} alt="" fill sizes="80px" className="object-cover" />
              </button>
            </li>
          ))}
        </ul>
      ) : null}
    </div>
  );
}
