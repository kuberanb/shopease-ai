"use client";

import { zodResolver } from "@hookform/resolvers/zod";
import { useRouter } from "next/navigation";
import { useState } from "react";
import { useForm } from "react-hook-form";
import { toast } from "sonner";
import { Alert } from "@/components/ui/alert";
import { Button } from "@/components/ui/button";
import { CheckboxField, SelectField, TextAreaField, TextField } from "@/components/ui/field";
import { Card } from "@/components/ui/page-header";
import { useGetAdminCategoriesQuery } from "@/features/admin/categories/api";
import {
  useCreateProductMutation,
  useUpdateProductMutation,
  type ProductInput,
} from "@/features/admin/products/api";
import {
  newProductSchema,
  productSchema,
  type NewProductValues,
  type ProductValues,
} from "@/features/admin/products/schemas";
import { applyApiErrors } from "@/lib/forms";
import { slugify } from "@/lib/validation";
import type { ApiError } from "@/types/api";
import type { AdminProduct } from "@/types/catalog";

const FIELDS = [
  "category_id",
  "name",
  "slug",
  "sku",
  "description",
  "price",
  "stock",
  "is_active",
] as const;

/** Create a product (no `product`) or change one. A change sends only what was changed. */
export function ProductForm({ product }: { product?: AdminProduct }) {
  const router = useRouter();
  const { data: categories } = useGetAdminCategoriesQuery();
  const [createProduct] = useCreateProductMutation();
  const [updateProduct] = useUpdateProductMutation();
  const [formError, setFormError] = useState<string | null>(null);
  // Once the admin edits the slug, it stops following the name.
  const [slugTouched, setSlugTouched] = useState(Boolean(product));

  const {
    register,
    handleSubmit,
    setError,
    setValue,
    formState: { errors, isSubmitting, dirtyFields },
  } = useForm<NewProductValues>({
    resolver: zodResolver(product ? productSchema : newProductSchema) as never,
    defaultValues: {
      category_id: product?.category_id ?? "",
      name: product?.name ?? "",
      slug: product?.slug ?? "",
      sku: product?.sku ?? "",
      description: product?.description ?? "",
      price: product?.price ?? "",
      stock: 0,
      is_active: product?.is_active ?? true,
    },
  });

  async function onSubmit(values: NewProductValues) {
    setFormError(null);
    const input: ProductInput = {
      category_id: values.category_id,
      name: values.name,
      slug: values.slug,
      sku: values.sku,
      description: values.description,
      price: values.price,
      is_active: values.is_active,
    };
    try {
      if (product) {
        // PATCH: only the fields that changed. Stock has its own form.
        const patch: Partial<ProductInput> = {};
        for (const key of Object.keys(input) as (keyof ProductInput)[]) {
          if (dirtyFields[key]) Object.assign(patch, { [key]: input[key] });
        }
        if (Object.keys(patch).length === 0) {
          toast.info("Nothing to save: no field was changed.");
          return;
        }
        await updateProduct({ id: product.id, patch }).unwrap();
        toast.success("Product saved");
      } else {
        const created = await createProduct({ ...input, stock: Number(values.stock) }).unwrap();
        toast.success("Product added. Now you can add images.");
        router.replace(`/admin/products/${created.id}`);
      }
    } catch (caught) {
      setFormError(applyApiErrors(caught as ApiError, setError, FIELDS));
    }
  }

  const nameField = register("name");
  const slugField = register("slug");

  return (
    <Card>
      <form
        onSubmit={handleSubmit(onSubmit)}
        method="post"
        noValidate
        className="max-w-2xl space-y-4"
      >
        {formError ? <Alert tone="danger">{formError}</Alert> : null}
        <TextField
          label="Name"
          error={errors.name?.message}
          {...nameField}
          onChange={(event) => {
            void nameField.onChange(event);
            if (!slugTouched)
              setValue("slug", slugify(event.target.value), { shouldValidate: false });
          }}
        />
        <TextField
          label="Slug"
          hint="The name in the web address. Lower-case letters, digits and dashes."
          error={errors.slug?.message}
          {...slugField}
          onChange={(event) => {
            setSlugTouched(true);
            void slugField.onChange(event);
          }}
        />
        <div className="grid gap-4 sm:grid-cols-2">
          <TextField
            label="SKU"
            hint="Your own product code."
            error={errors.sku?.message}
            {...register("sku")}
          />
          <TextField
            label="Price"
            inputMode="decimal"
            placeholder="499.90"
            error={errors.price?.message}
            {...register("price")}
          />
        </div>
        <SelectField
          label="Category"
          error={errors.category_id?.message}
          {...register("category_id")}
        >
          <option value="">Choose a category</option>
          {categories?.items.map((category) => (
            <option key={category.id} value={category.id}>
              {category.name}
              {category.is_active ? "" : " (hidden)"}
            </option>
          ))}
        </SelectField>
        {product ? null : (
          <TextField
            label="Stock"
            type="number"
            inputMode="numeric"
            min={0}
            error={errors.stock?.message}
            {...register("stock")}
          />
        )}
        <TextAreaField
          label="Description"
          error={errors.description?.message}
          {...register("description")}
        />
        <CheckboxField label="Show in the shop" {...register("is_active")} />
        <Button type="submit" loading={isSubmitting}>
          {product ? "Save changes" : "Add product"}
        </Button>
      </form>
    </Card>
  );
}

export type { ProductValues };
