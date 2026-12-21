"use client";

import { Minus, Plus } from "lucide-react";
import { useState } from "react";
import { Button } from "@/components/ui/button";
import { useAddToCart } from "@/features/cart/hooks/use-add-to-cart";
import { MAX_QUANTITY, MIN_QUANTITY } from "@/features/cart/quantity";

/** Quantity and the "Add to cart" button of a product page. */
export function AddToCart({
  product,
}: {
  product: { id: string; name: string; in_stock: boolean };
}) {
  const [quantity, setQuantity] = useState(MIN_QUANTITY);
  const { addToCart, isAdding, canAdd } = useAddToCart();

  if (!product.in_stock) {
    return (
      <Button disabled size="lg" className="w-full sm:w-auto">
        Out of stock
      </Button>
    );
  }

  return (
    <div className="flex flex-wrap items-center gap-3">
      <div
        className="inline-flex items-center rounded-control border border-border-strong"
        role="group"
        aria-label="Quantity"
      >
        <Button
          variant="ghost"
          size="icon"
          aria-label="One less"
          disabled={quantity <= MIN_QUANTITY}
          onClick={() => setQuantity((value) => Math.max(MIN_QUANTITY, value - 1))}
        >
          <Minus className="size-4" aria-hidden="true" />
        </Button>
        <span className="w-10 text-center font-medium" aria-live="polite">
          {quantity}
        </span>
        <Button
          variant="ghost"
          size="icon"
          aria-label="One more"
          disabled={quantity >= MAX_QUANTITY}
          onClick={() => setQuantity((value) => Math.min(MAX_QUANTITY, value + 1))}
        >
          <Plus className="size-4" aria-hidden="true" />
        </Button>
      </div>
      <Button
        size="lg"
        className="flex-1 sm:flex-none"
        loading={isAdding}
        disabled={!canAdd}
        onClick={() => void addToCart(product, quantity)}
      >
        Add to cart
      </Button>
    </div>
  );
}
