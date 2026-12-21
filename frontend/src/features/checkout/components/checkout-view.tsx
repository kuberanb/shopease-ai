"use client";

import { Plus } from "lucide-react";
import Link from "next/link";
import { useRouter } from "next/navigation";
import { useState, useTransition } from "react";
import { Alert } from "@/components/ui/alert";
import { Button, buttonStyles } from "@/components/ui/button";
import { Dialog } from "@/components/ui/dialog";
import { EmptyState } from "@/components/ui/empty-state";
import { ErrorState } from "@/components/ui/error-state";
import { LoadingOverlay } from "@/components/ui/loading-overlay";
import { Card } from "@/components/ui/page-header";
import { Skeleton } from "@/components/ui/skeleton";
import { useCreateAddressMutation, useGetAddressesQuery } from "@/features/addresses/api";
import { AddressForm } from "@/features/addresses/components/address-form";
import { toAddressInput } from "@/features/addresses/mappers";
import { AddressText } from "@/features/addresses/components/address-text";
import { useGetCartQuery } from "@/features/cart/api";
import { CartTotals } from "@/features/cart/components/cart-view";
import {
  checkoutSignature,
  clearCheckoutKey,
  getCheckoutKey,
} from "@/features/checkout/checkout-key";
import { usePlaceOrderMutation } from "@/features/orders/api";
import { Price } from "@/components/ui/price";
import { api } from "@/store/api";
import { useAppDispatch } from "@/store/hooks";
import type { ApiError } from "@/types/api";
import type { UnavailableItems } from "@/types/order";

function readUnavailable(error: ApiError): UnavailableItems["items"] {
  const items = (error.data as UnavailableItems | null)?.items;
  return Array.isArray(items) ? items : [];
}

const placingOverlay = (
  <LoadingOverlay title="Placing your order…" description="Please do not close this page." />
);

/** Choose an address, check the order, place it. Payment is cash on delivery. */
export function CheckoutView() {
  const router = useRouter();
  const dispatch = useAppDispatch();
  const cart = useGetCartQuery();
  const addresses = useGetAddressesQuery();
  const [createAddress] = useCreateAddressMutation();
  const [placeOrder] = usePlaceOrderMutation();
  // True from the click until the order page is on the screen, not only until the API answers.
  const [placing, startPlacing] = useTransition();
  const [chosenId, setChosenId] = useState<string | null>(null);
  const [addingAddress, setAddingAddress] = useState(false);
  const [problem, setProblem] = useState<ApiError | null>(null);

  if (cart.error || addresses.error) {
    return (
      <ErrorState
        error={(cart.error ?? addresses.error) as ApiError}
        onRetry={() => {
          void cart.refetch();
          void addresses.refetch();
        }}
      />
    );
  }
  if (!cart.data || !addresses.data) return <Skeleton className="h-64" />;

  if (cart.data.items.length === 0) {
    // A placed order empties the cart a moment before the order page opens.
    if (placing) return placingOverlay;
    return (
      <EmptyState
        title="Your cart is empty"
        description="There is nothing to order. If you just placed an order, you can find it in My orders."
        action={
          <div className="flex gap-2">
            <Link href="/products" className={buttonStyles()}>
              Continue shopping
            </Link>
            <Link href="/account/orders" className={buttonStyles({ variant: "secondary" })}>
              My orders
            </Link>
          </div>
        }
      />
    );
  }

  // The chosen address, or else the default one, or else the first one. Worked out here, not
  // in an effect, so there is no moment without a choice.
  const list = addresses.data.items;
  const addressId = chosenId ?? list.find((a) => a.is_default)?.id ?? list[0]?.id ?? null;
  const unavailable = cart.data.items.some((item) => !item.available);
  const missingItems = problem ? readUnavailable(problem) : [];

  function onPlaceOrder() {
    if (!addressId || !cart.data) return;
    setProblem(null);
    // Same cart and address as a failed try: same key. Anything else: a new key.
    const key = getCheckoutKey(checkoutSignature(addressId, cart.data.items));
    startPlacing(async () => {
      try {
        const order = await placeOrder({ addressId, key }).unwrap();
        clearCheckoutKey();
        // After an `await`, React needs a new transition to count this as part of the wait.
        startPlacing(() => router.replace(`/account/orders/${order.id}?placed=1`));
      } catch (caught) {
        setProblem(caught as ApiError);
        // The cart may have changed (stock). Show what is true now.
        dispatch(api.util.invalidateTags(["Cart"]));
      }
    });
  }

  async function saveNewAddress(values: Parameters<typeof toAddressInput>[0]) {
    const created = await createAddress(toAddressInput(values)).unwrap();
    setChosenId(created.id);
    setAddingAddress(false);
  }

  return (
    <div className="gap-8 lg:grid lg:grid-cols-[1fr_22rem] lg:items-start">
      <div className="space-y-6">
        <section aria-labelledby="address-heading" className="space-y-3">
          <div className="flex items-center justify-between gap-2">
            <h2 id="address-heading" className="text-lg font-semibold">
              Delivery address
            </h2>
            <Button variant="secondary" size="sm" onClick={() => setAddingAddress(true)}>
              <Plus className="size-4" aria-hidden="true" />
              New address
            </Button>
          </div>
          {list.length === 0 ? (
            <EmptyState
              title="Add a delivery address"
              description="We need to know where to bring your order."
            />
          ) : (
            <fieldset className="grid gap-3 sm:grid-cols-2">
              <legend className="sr-only">Choose a delivery address</legend>
              {list.map((address) => (
                <label
                  key={address.id}
                  className={`flex cursor-pointer gap-3 rounded-card border bg-surface p-4 shadow-card ${address.id === addressId ? "border-primary ring-2 ring-primary" : "border-border"}`}
                >
                  <input
                    type="radio"
                    name="address"
                    className="mt-1 size-5 accent-primary"
                    checked={address.id === addressId}
                    onChange={() => setChosenId(address.id)}
                  />
                  <AddressText address={address} />
                </label>
              ))}
            </fieldset>
          )}
        </section>

        <section aria-labelledby="payment-heading" className="space-y-2">
          <h2 id="payment-heading" className="text-lg font-semibold">
            Payment
          </h2>
          <p className="rounded-card border border-border bg-surface p-4 text-sm">
            <span className="font-medium">Cash on delivery.</span> You pay when the order arrives.
          </p>
        </section>
      </div>

      <Card className="mt-6 space-y-4 lg:mt-0">
        <h2 className="text-lg font-semibold">Your order</h2>
        <ul className="divide-y divide-border text-sm">
          {cart.data.items.map((item) => (
            <li key={item.product_id} className="flex justify-between gap-3 py-2">
              <span className="min-w-0">
                {item.name} <span className="text-foreground-muted">× {item.quantity}</span>
                {item.available ? null : <span className="ml-1 text-danger">(unavailable)</span>}
              </span>
              <Price amount={item.line_total} currency={cart.data.currency} />
            </li>
          ))}
        </ul>
        <CartTotals cart={cart.data} />

        {problem ? (
          <Alert tone="danger" title={problem.message}>
            {missingItems.length > 0 ? (
              <ul className="list-disc pl-4">
                {missingItems.map((item) => (
                  <li key={item.product_id}>
                    {item.name}: you want {item.requested}, we have {item.available}
                  </li>
                ))}
              </ul>
            ) : null}
            {problem.status === "network" ||
            (typeof problem.status === "number" && problem.status >= 500) ? (
              <p>
                Your order may have gone through. Press the button again: it is safe, you will not
                be charged twice.
              </p>
            ) : null}
          </Alert>
        ) : null}

        {unavailable ? (
          <Alert tone="warning">
            Some items cannot be ordered.{" "}
            <Link href="/cart" className="underline">
              Go back to your cart
            </Link>
            .
          </Alert>
        ) : null}

        <Button
          size="lg"
          className="w-full"
          loading={placing}
          disabled={!addressId || unavailable}
          onClick={onPlaceOrder}
        >
          Place order
        </Button>
        {!addressId ? (
          <p className="text-xs text-foreground-muted">Add an address to place your order.</p>
        ) : null}
      </Card>

      <Dialog open={addingAddress} onOpenChange={setAddingAddress} title="New delivery address">
        <AddressForm
          submitLabel="Save address"
          onSubmit={saveNewAddress}
          onCancel={() => setAddingAddress(false)}
        />
      </Dialog>

      {placing ? placingOverlay : null}
    </div>
  );
}
