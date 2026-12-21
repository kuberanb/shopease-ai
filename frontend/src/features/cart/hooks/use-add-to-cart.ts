"use client";

import { useRouter } from "next/navigation";
import { useState } from "react";
import { toast } from "sonner";
import { cartApi, useSetCartQuantityMutation } from "@/features/cart/api";
import { setPendingCartItem } from "@/features/cart/pending";
import { nextQuantity } from "@/features/cart/quantity";
import { useSession } from "@/features/auth/hooks/use-session";
import { useAppDispatch } from "@/store/hooks";
import type { ApiError } from "@/types/api";

/**
 * "Add to cart".
 *  - A guest is sent to the login page. The product is remembered and added after the login.
 *  - A logged-in user: load the current cart, add to the quantity, save it.
 */
export function useAddToCart() {
  const session = useSession();
  const router = useRouter();
  const dispatch = useAppDispatch();
  const [setQuantity] = useSetCartQuantityMutation();
  const [isAdding, setIsAdding] = useState(false);

  async function addToCart(product: { id: string; name: string }, quantity = 1): Promise<void> {
    if (session.status === "guest") {
      setPendingCartItem({ productId: product.id, name: product.name, quantity });
      // Read in the click handler: the address is not known while the page is prerendered.
      const next = `${window.location.pathname}${window.location.search}`;
      router.push(`/login?next=${encodeURIComponent(next)}`);
      return;
    }
    if (session.status !== "loggedIn") return; // still checking: the button is disabled

    setIsAdding(true);
    try {
      // Always the latest cart, because the quantity is SET: another tab may have changed it.
      const cart = await dispatch(
        cartApi.endpoints.getCart.initiate(undefined, { subscribe: false, forceRefetch: true }),
      ).unwrap();
      const current = cart.items.find((line) => line.product_id === product.id)?.quantity ?? 0;
      await setQuantity({
        productId: product.id,
        quantity: nextQuantity(current, quantity),
      }).unwrap();
      toast.success("Added to cart", { description: product.name });
    } catch (error) {
      toast.error("Could not add to cart", { description: (error as ApiError).message });
    } finally {
      setIsAdding(false);
    }
  }

  return {
    addToCart,
    isAdding,
    canAdd: session.status === "guest" || session.status === "loggedIn",
  };
}
