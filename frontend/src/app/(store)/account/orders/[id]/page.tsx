import type { Metadata } from "next";
import { Suspense } from "react";
import { Skeleton } from "@/components/ui/skeleton";
import { OrderDetail } from "@/features/orders/components/order-detail";

export const metadata: Metadata = { title: "Order", robots: { index: false } };

export default function OrderPage({ params }: { params: Promise<{ id: string }> }) {
  // The order id is runtime data, and the component reads ?placed=1 as well.
  return (
    <Suspense fallback={<Skeleton className="h-96" />}>
      <OrderContent params={params} />
    </Suspense>
  );
}

async function OrderContent({ params }: { params: Promise<{ id: string }> }) {
  const { id } = await params;
  return <OrderDetail id={id} />;
}
