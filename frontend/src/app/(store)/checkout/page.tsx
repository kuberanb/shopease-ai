import type { Metadata } from "next";
import { PageHeader } from "@/components/ui/page-header";
import { RequireUser } from "@/features/auth/components/route-guards";
import { CheckoutView } from "@/features/checkout/components/checkout-view";

export const metadata: Metadata = { title: "Checkout", robots: { index: false } };

export default function CheckoutPage() {
  return (
    <>
      <PageHeader title="Checkout" />
      <RequireUser>
        <CheckoutView />
      </RequireUser>
    </>
  );
}
