import { readStorage, removeStorage, writeStorage } from "@/lib/browser-storage";
import { CHECKOUT_KEY } from "@/lib/session-data";

/**
 * The Idempotency-Key of a checkout attempt.
 *
 * The API gives back the SAME order when it sees the same key again. That is what makes a
 * retry safe after a lost answer, a reload or a double click.
 * But a different cart or address must NOT reuse an old key, or the API would return the
 * earlier order instead of creating the new one. So the key belongs to a "signature" of what
 * is being ordered, and a new signature gets a new key.
 */

type Stored = { signature: string; key: string };

export function checkoutSignature(
  addressId: string,
  items: { product_id: string; quantity: number }[],
): string {
  const lines = items.map((item) => `${item.product_id}:${item.quantity}`).sort();
  return [addressId, ...lines].join("|");
}

export function getCheckoutKey(signature: string): string {
  const raw = readStorage("session", CHECKOUT_KEY);
  if (raw) {
    try {
      const stored = JSON.parse(raw) as Partial<Stored>;
      if (stored.signature === signature && typeof stored.key === "string") return stored.key;
    } catch {
      // Damaged value: make a new key below.
    }
  }
  const key = crypto.randomUUID();
  writeStorage("session", CHECKOUT_KEY, JSON.stringify({ signature, key } satisfies Stored));
  return key;
}

/** After a successful order, so the next order starts with a new key. */
export function clearCheckoutKey(): void {
  removeStorage("session", CHECKOUT_KEY);
}
