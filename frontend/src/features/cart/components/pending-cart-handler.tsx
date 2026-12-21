"use client";

import { useEffect, useRef } from "react";
import { useSession } from "@/features/auth/hooks/use-session";
import { useAddToCart } from "@/features/cart/hooks/use-add-to-cart";
import { takePendingCartItem } from "@/features/cart/pending";

/**
 * Adds the product that a guest wanted before logging in. Renders nothing.
 * `takePendingCartItem` removes the saved product before it is added, so it is added once.
 */
export function PendingCartHandler() {
  const session = useSession();
  const { addToCart } = useAddToCart();
  const addRef = useRef(addToCart);
  useEffect(() => {
    addRef.current = addToCart; // always the latest version, without restarting the effect below
  });

  const loggedIn = session.status === "loggedIn";
  useEffect(() => {
    if (!loggedIn) return;
    const item = takePendingCartItem();
    if (item) void addRef.current({ id: item.productId, name: item.name }, item.quantity);
  }, [loggedIn]);

  return null;
}
