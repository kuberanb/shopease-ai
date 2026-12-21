"use client";

import { ShoppingCart } from "lucide-react";
import Link from "next/link";
import { buttonStyles } from "@/components/ui/button";
import { useSession } from "@/features/auth/hooks/use-session";
import { useGetCartQuery } from "@/features/cart/api";

/** The cart button with the number of items. A guest sees no number: there is no cart yet. */
export function CartLink() {
  const session = useSession();
  const { data: cart } = useGetCartQuery(undefined, { skip: session.status !== "loggedIn" });
  const count = cart?.items.reduce((total, item) => total + item.quantity, 0) ?? 0;

  return (
    <Link
      href="/cart"
      className={buttonStyles({ variant: "ghost", size: "icon", className: "relative" })}
      aria-label={count > 0 ? `Cart, ${count} items` : "Cart"}
    >
      <ShoppingCart className="size-5" aria-hidden="true" />
      {count > 0 ? (
        <span
          aria-hidden="true"
          className="absolute top-1 right-0.5 flex min-w-5 items-center justify-center rounded-full bg-accent px-1 text-xs font-bold text-accent-foreground"
        >
          {count > 99 ? "99+" : count}
        </span>
      ) : null}
    </Link>
  );
}
