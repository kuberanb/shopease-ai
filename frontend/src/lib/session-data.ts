import { removeStorage } from "@/lib/browser-storage";

/**
 * Every value that the website keeps in the browser, with its name in one place.
 * None of them is a secret: the access token is only in memory, and the refresh token is in
 * the API's HttpOnly cookie, which our code cannot read.
 */

/** In localStorage. Just "1": it tells a reload to try restoring the login. A guest skips that. */
export const LOGIN_FLAG_KEY = "shopease:was-logged-in";

/** In sessionStorage. A product the visitor wanted to add before logging in. */
export const PENDING_CART_KEY = "shopease:pending-cart";

/** In sessionStorage. The Idempotency-Key of the current checkout attempt. */
export const CHECKOUT_KEY = "shopease:checkout-key";

/** Called when a login ends, so nothing of the old user is left for the next one. */
export function clearPrivateBrowserData(): void {
  removeStorage("local", LOGIN_FLAG_KEY);
  removeStorage("session", PENDING_CART_KEY);
  removeStorage("session", CHECKOUT_KEY);
}
