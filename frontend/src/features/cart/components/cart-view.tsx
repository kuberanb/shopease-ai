"use client";

import { ImageOff, Minus, Plus, Trash2 } from "lucide-react";
import Image from "next/image";
import Link from "next/link";
import { useState } from "react";
import { toast } from "sonner";
import { Alert } from "@/components/ui/alert";
import { Badge } from "@/components/ui/badge";
import { Button, buttonStyles } from "@/components/ui/button";
import { ConfirmDialog } from "@/components/ui/confirm-dialog";
import { EmptyState } from "@/components/ui/empty-state";
import { ErrorState } from "@/components/ui/error-state";
import { Card } from "@/components/ui/page-header";
import { Price } from "@/components/ui/price";
import { Skeleton } from "@/components/ui/skeleton";
import {
  useEmptyCartMutation,
  useGetCartQuery,
  useRemoveCartItemMutation,
  useSetCartQuantityMutation,
} from "@/features/cart/api";
import { MAX_QUANTITY, MIN_QUANTITY } from "@/features/cart/quantity";
import type { ApiError } from "@/types/api";
import type { Cart, CartItem } from "@/types/cart";

/** The cart page. Every price and total on it comes from the API. */
export function CartView() {
  const { data: cart, error, refetch } = useGetCartQuery();
  const [emptyCart, { isLoading: emptying }] = useEmptyCartMutation();
  const [confirmEmpty, setConfirmEmpty] = useState(false);

  if (error) return <ErrorState error={error as ApiError} onRetry={() => void refetch()} />;
  if (!cart) return <Skeleton className="h-64" />;
  if (cart.items.length === 0) {
    return (
      <EmptyState
        title="Your cart is empty"
        description="Add something you like and it will show up here."
        action={
          <Link href="/products" className={buttonStyles()}>
            Continue shopping
          </Link>
        }
      />
    );
  }

  const hasUnavailable = cart.items.some((item) => !item.available);

  async function onEmpty() {
    try {
      await emptyCart().unwrap();
      setConfirmEmpty(false);
    } catch (caught) {
      toast.error("Could not empty the cart", { description: (caught as ApiError).message });
    }
  }

  return (
    <div className="gap-8 lg:grid lg:grid-cols-[1fr_22rem] lg:items-start">
      <div className="space-y-4">
        {hasUnavailable ? (
          <Alert tone="warning" title="Some items cannot be ordered right now">
            Remove them or lower the quantity, then you can check out.
          </Alert>
        ) : null}
        <ul className="space-y-3">
          {cart.items.map((item) => (
            <CartLine key={item.product_id} item={item} currency={cart.currency} />
          ))}
        </ul>
        <Button variant="ghost" onClick={() => setConfirmEmpty(true)}>
          <Trash2 className="size-4" aria-hidden="true" />
          Empty cart
        </Button>
      </div>

      <CartSummary cart={cart} canCheckout={!hasUnavailable} />

      <ConfirmDialog
        open={confirmEmpty}
        onOpenChange={setConfirmEmpty}
        title="Empty your cart?"
        description="All items will be removed from your cart."
        confirmLabel="Empty cart"
        danger
        loading={emptying}
        onConfirm={() => void onEmpty()}
      />
    </div>
  );
}

function CartLine({ item, currency }: { item: CartItem; currency: string }) {
  const [setQuantity, { isLoading: saving }] = useSetCartQuantityMutation();
  const [remove, { isLoading: removing }] = useRemoveCartItemMutation();

  async function change(quantity: number) {
    try {
      await setQuantity({ productId: item.product_id, quantity }).unwrap();
    } catch (caught) {
      toast.error("Could not change the quantity", { description: (caught as ApiError).message });
    }
  }

  async function onRemove() {
    try {
      await remove(item.product_id).unwrap();
    } catch (caught) {
      toast.error("Could not remove the item", { description: (caught as ApiError).message });
    }
  }

  return (
    <li className="flex gap-3 rounded-card border border-border bg-surface p-3 shadow-card sm:gap-4 sm:p-4">
      <Link
        href={`/products/${item.slug}`}
        className="relative size-20 shrink-0 overflow-hidden rounded-control bg-muted sm:size-24"
      >
        {item.image_url ? (
          <Image
            src={item.image_url}
            alt={item.image_alt_text || item.name}
            fill
            sizes="96px"
            className="object-cover"
          />
        ) : (
          <span className="flex size-full items-center justify-center text-foreground-muted">
            <ImageOff className="size-6" aria-label="No image" />
          </span>
        )}
      </Link>

      <div className="flex min-w-0 flex-1 flex-col gap-2">
        <div className="flex items-start justify-between gap-2">
          <div className="min-w-0">
            <Link
              href={`/products/${item.slug}`}
              className="line-clamp-2 font-medium hover:text-primary"
            >
              {item.name}
            </Link>
            <Price
              amount={item.price}
              currency={currency}
              className="text-sm text-foreground-muted"
            />
            {item.available ? null : (
              <div className="mt-1">
                <Badge tone="danger">Unavailable</Badge>
              </div>
            )}
          </div>
          <Price amount={item.line_total} currency={currency} className="font-semibold" />
        </div>

        <div className="mt-auto flex items-center justify-between gap-2">
          <div
            className="inline-flex items-center rounded-control border border-border-strong"
            role="group"
            aria-label={`Quantity of ${item.name}`}
          >
            <Button
              variant="ghost"
              size="icon"
              aria-label="One less"
              disabled={saving || item.quantity <= MIN_QUANTITY}
              onClick={() => void change(item.quantity - 1)}
            >
              <Minus className="size-4" aria-hidden="true" />
            </Button>
            <span className="w-9 text-center text-sm font-medium" aria-live="polite">
              {item.quantity}
            </span>
            <Button
              variant="ghost"
              size="icon"
              aria-label="One more"
              disabled={saving || item.quantity >= MAX_QUANTITY}
              onClick={() => void change(item.quantity + 1)}
            >
              <Plus className="size-4" aria-hidden="true" />
            </Button>
          </div>
          <Button variant="ghost" size="sm" loading={removing} onClick={() => void onRemove()}>
            <Trash2 className="size-4" aria-hidden="true" />
            Remove
          </Button>
        </div>
      </div>
    </li>
  );
}

/** Subtotal, delivery fee and total. Shared with the checkout page. */
export function CartTotals({ cart }: { cart: Cart }) {
  return (
    <dl className="space-y-2 text-sm">
      <div className="flex justify-between">
        <dt className="text-foreground-muted">Subtotal</dt>
        <dd>
          <Price amount={cart.subtotal} currency={cart.currency} />
        </dd>
      </div>
      <div className="flex justify-between">
        <dt className="text-foreground-muted">Delivery</dt>
        <dd>
          <Price amount={cart.shipping_fee} currency={cart.currency} />
        </dd>
      </div>
      <div className="flex justify-between border-t border-border pt-2 text-base font-semibold">
        <dt>Total</dt>
        <dd>
          <Price amount={cart.total} currency={cart.currency} />
        </dd>
      </div>
    </dl>
  );
}

function CartSummary({ cart, canCheckout }: { cart: Cart; canCheckout: boolean }) {
  return (
    <Card className="mt-6 space-y-4 lg:sticky lg:top-40 lg:mt-0">
      <h2 className="text-lg font-semibold">Order summary</h2>
      <CartTotals cart={cart} />
      {canCheckout ? (
        <Link href="/checkout" className={buttonStyles({ size: "lg", className: "w-full" })}>
          Go to checkout
        </Link>
      ) : (
        <Button size="lg" className="w-full" disabled>
          Go to checkout
        </Button>
      )}
      <p className="text-xs text-foreground-muted">Pay with cash when your order arrives.</p>
    </Card>
  );
}
