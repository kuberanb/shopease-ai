import type { Metadata } from "next";
import Link from "next/link";
import { notFound } from "next/navigation";
import { connection } from "next/server";
import { Suspense } from "react";
import { PageHeader } from "@/components/ui/page-header";
import { ServerErrorState } from "@/components/ui/server-error-state";
import { FirstPage } from "@/features/catalog/components/first-page";
import { ProductBrowser } from "@/features/catalog/components/product-browser";
import { ProductGridSkeleton } from "@/features/catalog/components/product-card";
import { getCategories } from "@/lib/catalog";
import type { Category } from "@/types/catalog";

type Props = { params: Promise<{ slug: string }> };

/** `failed` means the API could not be asked. That is not the same as "there is no such category". */
type Loaded = { category: Category | null; failed: boolean };

/** There is no API call for one category, so it is found in the (cached) list of all of them. */
async function load(slug: string): Promise<Loaded> {
  await connection(); // read at request time, so the build does not need the API
  try {
    const categories = await getCategories();
    return { category: categories.find((item) => item.slug === slug) ?? null, failed: false };
  } catch {
    return { category: null, failed: true };
  }
}

export async function generateMetadata({ params }: Props): Promise<Metadata> {
  const { slug } = await params;
  const { category, failed } = await load(slug);
  if (failed) return { title: "Category unavailable", robots: { index: false } };
  if (!category) return { title: "Category not found", robots: { index: false } };
  return {
    title: category.name,
    description: `Shop ${category.name} online at ShopEase. Cash on delivery on every order.`,
    alternates: { canonical: `/categories/${category.slug}` },
  };
}

export default function CategoryPage({ params }: Props) {
  return (
    <Suspense fallback={<ProductGridSkeleton />}>
      <CategoryContent params={params} />
    </Suspense>
  );
}

async function CategoryContent({ params }: Props) {
  const { slug } = await params;
  const { category, failed } = await load(slug);
  if (failed) return <ServerErrorState />;
  if (!category) notFound();

  return (
    <>
      <nav aria-label="Breadcrumb" className="mb-2 text-sm text-foreground-muted">
        <Link href="/" className="hover:underline">
          Home
        </Link>{" "}
        / <span>{category.name}</span>
      </nav>
      <PageHeader title={category.name} />
      <Suspense fallback={<ProductGridSkeleton />}>
        <ProductBrowser category={category.slug}>
          <Suspense fallback={<ProductGridSkeleton />}>
            <FirstPage category={category.slug} />
          </Suspense>
        </ProductBrowser>
      </Suspense>
    </>
  );
}
