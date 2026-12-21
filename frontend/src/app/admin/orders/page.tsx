import type { Metadata } from "next";
import { Suspense } from "react";
import { Skeleton } from "@/components/ui/skeleton";
import { AdminOrdersList } from "@/features/admin/orders/components/admin-orders-list";

export const metadata: Metadata = { title: "Orders", robots: { index: false } };

export default function AdminOrdersPage() {
  return (
    <Suspense fallback={<Skeleton className="h-64" />}>
      <AdminOrdersList />
    </Suspense>
  );
}
