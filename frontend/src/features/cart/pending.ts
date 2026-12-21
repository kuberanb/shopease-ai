import { readStorage, removeStorage, writeStorage } from "@/lib/browser-storage";
import { PENDING_CART_KEY } from "@/lib/session-data";
import { MAX_QUANTITY, MIN_QUANTITY } from "@/features/cart/quantity";

/**
 * A guest who clicks "Add to cart" is sent to the login page. The product is kept here
 * (in sessionStorage, so it disappears with the tab) and added once after the login.
 */
export type PendingCartItem = { productId: string; name: string; quantity: number };

export function setPendingCartItem(item: PendingCartItem): void {
  writeStorage("session", PENDING_CART_KEY, JSON.stringify(item));
}

/**
 * Reads the product and removes it in the same step. Removing FIRST is what makes sure it is
 * added exactly once, even if the page renders twice or two tabs react to the login.
 * The saved value can be changed by anybody, so it is checked before it is used.
 */
export function takePendingCartItem(): PendingCartItem | null {
  const raw = readStorage("session", PENDING_CART_KEY);
  if (raw === null) return null;
  removeStorage("session", PENDING_CART_KEY);
  try {
    const item = JSON.parse(raw) as Partial<PendingCartItem>;
    if (
      typeof item.productId === "string" &&
      /^[0-9a-f-]{36}$/i.test(item.productId) &&
      typeof item.name === "string" &&
      Number.isInteger(item.quantity) &&
      (item.quantity as number) >= MIN_QUANTITY &&
      (item.quantity as number) <= MAX_QUANTITY
    ) {
      return {
        productId: item.productId,
        name: item.name.slice(0, 200),
        quantity: item.quantity as number,
      };
    }
  } catch {
    // Not JSON: ignore it.
  }
  return null;
}
