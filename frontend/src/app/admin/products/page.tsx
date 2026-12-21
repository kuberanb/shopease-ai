import type { Metadata } from "next";
import { Suspense } from "react";
import { Skeleton } from "@/components/ui/skeleton";
import { AdminProductsList } from "@/features/admin/products/components/admin-products-list";

export const metadata: Metadata = { title: "Products", robots: { index: false } };

export default function AdminProductsPage() {
  // The list reads its filters from the address, which needs Suspense.
  return (
    <Suspense fallback={<Skeleton className="h-64" />}>
      <AdminProductsList />
    </Suspense>
  );
}
