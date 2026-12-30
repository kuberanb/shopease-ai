import type { Metadata } from "next";
import Link from "next/link";
import { connection } from "next/server";
import { Suspense } from "react";
import { buttonStyles } from "@/components/ui/button";
import { ServerErrorState } from "@/components/ui/server-error-state";
import { Skeleton } from "@/components/ui/skeleton";
import { ProductGrid, ProductGridSkeleton } from "@/features/catalog/components/product-card";
import { getCategories, getProductPage } from "@/lib/catalog";

export const metadata: Metadata = {
  title: { absolute: "ShopEase: everyday things, delivered" },
  description:
    "Shop everyday things online at ShopEase. Browse every category and pay with cash on delivery.",
  alternates: { canonical: "/" },
};

export default function HomePage() {
  return (
    <div className="space-y-12">
      <section className="rounded-card bg-primary px-6 py-10 text-primary-foreground sm:px-10 sm:py-14">
        <h1 className="max-w-xl text-3xl font-bold tracking-tight sm:text-4xl">
          Everyday things, delivered to your door.
        </h1>
        <p className="mt-3 max-w-lg text-primary-soft">
          Browse the shop, pay when it arrives. Cash on delivery on every order.
        </p>
        <Link
          href="/products"
          className={buttonStyles({ variant: "secondary", size: "lg", className: "mt-6" })}
        >
          Shop now
        </Link>
      </section>

      <section aria-labelledby="categories-heading">
        <h2 id="categories-heading" className="mb-4 text-xl font-semibold">
          Shop by category
        </h2>
        <Suspense fallback={<Skeleton className="h-24" />}>
          <CategoryTiles />
        </Suspense>
      </section>

      <section aria-labelledby="new-heading">
        <div className="mb-4 flex items-center justify-between">
          <h2 id="new-heading" className="text-xl font-semibold">
            New arrivals
          </h2>
          <Link href="/products" className="text-sm font-medium text-primary underline">
            See all
          </Link>
        </div>
        <Suspense fallback={<ProductGridSkeleton count={8} />}>
          <NewArrivals />
        </Suspense>
      </section>
    </div>
  );
}

async function CategoryTiles() {
  await connection(); // read at request time, so the build does not need the API
  // The try/catch holds only the request: React cannot catch an error of JSX built inside it.
  let categories;
  try {
    categories = await getCategories();
  } catch {
    return <ServerErrorState />;
  }
  if (categories.length === 0) return <p className="text-foreground-muted">No categories yet.</p>;
  return (
    <ul className="grid grid-cols-2 gap-3 sm:grid-cols-3 lg:grid-cols-4">
      {categories.map((category) => (
        <li key={category.id}>
          <Link
            href={`/categories/${category.slug}`}
            className="flex min-h-20 items-center justify-center rounded-card border border-border bg-surface p-4 text-center font-medium shadow-card hover:border-primary hover:text-primary"
          >
            {category.name}
          </Link>
        </li>
      ))}
    </ul>
  );
}

async function NewArrivals() {
  await connection();
  let page;
  try {
    page = await getProductPage({ page_size: 8 });
  } catch {
    return <ServerErrorState />;
  }
  if (page.items.length === 0) return <p className="text-foreground-muted">No products yet.</p>;
  return <ProductGrid products={page.items} />;
}
