import Image from "next/image";
import Link from "next/link";
import { ImageOff } from "lucide-react";
import { Badge } from "@/components/ui/badge";
import { Price } from "@/components/ui/price";
import type { ProductListItem } from "@/types/catalog";

/** One product in a grid. A server component: it needs no JavaScript in the browser. */
export function ProductCard({
  product,
  priority = false,
}: {
  product: ProductListItem;
  priority?: boolean;
}) {
  return (
    <article className="group flex flex-col overflow-hidden rounded-card border border-border bg-surface shadow-card">
      <Link href={`/products/${product.slug}`} className="flex flex-1 flex-col">
        <div className="relative aspect-square bg-muted">
          {product.image_url ? (
            <Image
              src={product.image_url}
              alt={product.image_alt_text || product.name}
              fill
              sizes="(min-width: 1024px) 25vw, (min-width: 768px) 33vw, 50vw"
              className="object-cover transition-transform duration-300 group-hover:scale-105"
              priority={priority}
            />
          ) : (
            <div className="flex size-full items-center justify-center text-foreground-muted">
              <ImageOff className="size-8" aria-label="No image" />
            </div>
          )}
        </div>
        <div className="flex flex-1 flex-col gap-1 p-3">
          <p className="text-xs text-foreground-muted">{product.category_name}</p>
          <h3 className="line-clamp-2 text-sm font-medium group-hover:text-primary">
            {product.name}
          </h3>
          <div className="mt-auto flex items-center justify-between gap-2 pt-2">
            <Price amount={product.price} className="font-semibold" />
            {product.in_stock ? null : <Badge tone="danger">Out of stock</Badge>}
          </div>
        </div>
      </Link>
    </article>
  );
}

export function ProductGrid({ products }: { products: ProductListItem[] }) {
  return (
    <ul className="grid grid-cols-2 gap-3 sm:gap-4 md:grid-cols-3 lg:grid-cols-4">
      {products.map((product, index) => (
        <li key={product.id}>
          <ProductCard product={product} priority={index < 2} />
        </li>
      ))}
    </ul>
  );
}

export function ProductGridSkeleton({ count = 8 }: { count?: number }) {
  return (
    <ul
      className="grid grid-cols-2 gap-3 sm:gap-4 md:grid-cols-3 lg:grid-cols-4"
      aria-busy="true"
      aria-label="Loading products"
    >
      {Array.from({ length: count }, (_, index) => (
        <li key={index} className="space-y-2">
          <div className="aspect-square animate-pulse rounded-card bg-muted" />
          <div className="h-4 w-3/4 animate-pulse rounded-control bg-muted" />
          <div className="h-4 w-1/3 animate-pulse rounded-control bg-muted" />
        </li>
      ))}
    </ul>
  );
}
