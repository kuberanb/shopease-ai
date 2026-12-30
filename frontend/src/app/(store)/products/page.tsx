import type { Metadata } from "next";
import { Suspense } from "react";
import { PageHeader } from "@/components/ui/page-header";
import { FirstPage } from "@/features/catalog/components/first-page";
import { ProductBrowser } from "@/features/catalog/components/product-browser";
import { ProductGridSkeleton } from "@/features/catalog/components/product-card";

export const metadata: Metadata = {
  title: "All products",
  description: "Browse all products at ShopEase. Cash on delivery on every order.",
  alternates: { canonical: "/products" }, // filtered lists are not separate pages for search engines
};

export default function ProductsPage() {
  return (
    <>
      <PageHeader title="All products" />
      {/* ProductBrowser reads the address, which needs Suspense. */}
      <Suspense fallback={<ProductGridSkeleton />}>
        <ProductBrowser>
          <Suspense fallback={<ProductGridSkeleton />}>
            <FirstPage />
          </Suspense>
        </ProductBrowser>
      </Suspense>
    </>
  );
}
