import type { Metadata } from "next";
import { PageHeader } from "@/components/ui/page-header";
import { RequireUser } from "@/features/auth/components/route-guards";
import { CartView } from "@/features/cart/components/cart-view";

export const metadata: Metadata = { title: "Your cart", robots: { index: false } };

export default function CartPage() {
  return (
    <>
      <PageHeader title="Your cart" />
      <RequireUser>
        <CartView />
      </RequireUser>
    </>
  );
}
