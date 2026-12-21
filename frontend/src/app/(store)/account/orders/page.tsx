import type { Metadata } from "next";
import { PageHeader } from "@/components/ui/page-header";
import { OrdersList } from "@/features/orders/components/orders-list";

export const metadata: Metadata = { title: "My orders", robots: { index: false } };

export default function OrdersPage() {
  return (
    <>
      <PageHeader title="My orders" />
      <OrdersList />
    </>
  );
}
