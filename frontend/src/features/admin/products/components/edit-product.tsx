"use client";

import Link from "next/link";
import { Alert } from "@/components/ui/alert";
import { ErrorState } from "@/components/ui/error-state";
import { PageHeader } from "@/components/ui/page-header";
import { Skeleton } from "@/components/ui/skeleton";
import { useGetAdminProductQuery } from "@/features/admin/products/api";
import { ImageManager } from "@/features/admin/products/components/image-manager";
import { ProductForm } from "@/features/admin/products/components/product-form";
import { StockForm } from "@/features/admin/products/components/stock-form";
import type { ApiError } from "@/types/api";

/** Everything about one product: its details, stock and images. */
export function EditProduct({ id }: { id: string }) {
  const { data: product, error, refetch } = useGetAdminProductQuery(id);

  if (error) {
    const apiError = error as ApiError;
    return apiError.status === 404 || apiError.status === 422 ? (
      <Alert tone="warning" title="Product not found">
        <Link href="/admin/products" className="underline">
          Back to the products
        </Link>
      </Alert>
    ) : (
      <ErrorState error={apiError} onRetry={() => void refetch()} />
    );
  }
  if (!product) return <Skeleton className="h-96" />;

  return (
    <>
      <PageHeader
        title={product.name}
        description={product.is_active ? "Shown in the shop." : "Hidden from the shop."}
        actions={
          product.is_active ? (
            <Link href={`/products/${product.slug}`} className="text-sm text-primary underline">
              View in the shop
            </Link>
          ) : null
        }
      />
      <div className="space-y-6">
        {/* `key` makes the form start again with the saved values after a change. */}
        <ProductForm key={product.updated_at} product={product} />
        <StockForm productId={product.id} stock={product.stock} />
        <ImageManager productId={product.id} images={product.images} />
      </div>
    </>
  );
}
