import type { Metadata } from "next";
import Link from "next/link";
import { notFound } from "next/navigation";
import { connection } from "next/server";
import { Suspense } from "react";
import { Badge } from "@/components/ui/badge";
import { ServerErrorState } from "@/components/ui/server-error-state";
import { Price } from "@/components/ui/price";
import { Skeleton } from "@/components/ui/skeleton";
import { AddToCart } from "@/features/catalog/components/add-to-cart";
import { ProductGallery } from "@/features/catalog/components/product-gallery";
import { ProductJsonLd } from "@/features/catalog/components/product-json-ld";
import { getProduct } from "@/lib/catalog";
import type { Product } from "@/types/catalog";

type Props = { params: Promise<{ slug: string }> };

type Loaded = { product: Product | null; failed: boolean };

async function load(slug: string): Promise<Loaded> {
  await connection(); // read at request time, so the build does not need the API
  try {
    return { product: await getProduct(slug), failed: false };
  } catch {
    return { product: null, failed: true };
  }
}

export async function generateMetadata({ params }: Props): Promise<Metadata> {
  const { slug } = await params;
  const { product, failed } = await load(slug);
  if (failed) return { title: "Product unavailable", robots: { index: false } };
  if (!product) return { title: "Product not found", robots: { index: false } };
  return {
    title: product.name,
    description: product.description.slice(0, 160) || undefined,
    alternates: { canonical: `/products/${product.slug}` },
    // This replaces the openGraph of the root layout, so the shared values are repeated.
    openGraph: {
      siteName: "ShopEase",
      type: "website",
      images: product.images[0] ? [product.images[0].url] : undefined,
    },
  };
}

export default function ProductPage({ params }: Props) {
  return (
    <Suspense fallback={<ProductSkeleton />}>
      <ProductContent params={params} />
    </Suspense>
  );
}

async function ProductContent({ params }: Props) {
  const { slug } = await params;
  const { product, failed } = await load(slug);
  if (failed) return <ServerErrorState />;
  if (!product) notFound();

  return (
    <article className="space-y-6">
      <ProductJsonLd product={product} />
      <nav aria-label="Breadcrumb" className="text-sm text-foreground-muted">
        <Link href="/" className="hover:underline">
          Home
        </Link>{" "}
        /{" "}
        <Link href={`/categories/${product.category_slug}`} className="hover:underline">
          {product.category_name}
        </Link>{" "}
        / <span>{product.name}</span>
      </nav>

      <div className="grid gap-8 md:grid-cols-2">
        <ProductGallery images={product.images} name={product.name} />
        <div className="space-y-5">
          <div>
            <h1 className="text-2xl font-bold tracking-tight sm:text-3xl">{product.name}</h1>
            <p className="mt-1 text-sm text-foreground-muted">{product.category_name}</p>
          </div>
          <div className="flex items-center gap-3">
            <Price amount={product.price} className="text-2xl font-bold" />
            {product.in_stock ? (
              <Badge tone="success">In stock</Badge>
            ) : (
              <Badge tone="danger">Out of stock</Badge>
            )}
          </div>
          <AddToCart product={product} />
          {product.description ? (
            <section aria-labelledby="description-heading">
              <h2 id="description-heading" className="mb-2 font-semibold">
                Description
              </h2>
              {/* Plain text. whitespace-pre-line keeps the line breaks. Never HTML. */}
              <p className="whitespace-pre-line text-foreground-muted">{product.description}</p>
            </section>
          ) : null}
        </div>
      </div>
    </article>
  );
}

function ProductSkeleton() {
  return (
    <div className="grid gap-8 md:grid-cols-2" aria-busy="true" aria-label="Loading product">
      <Skeleton className="aspect-square" />
      <div className="space-y-4">
        <Skeleton className="h-9 w-3/4" />
        <Skeleton className="h-8 w-1/3" />
        <Skeleton className="h-12 w-full" />
        <Skeleton className="h-32 w-full" />
      </div>
    </div>
  );
}
