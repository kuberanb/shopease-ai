import type { Middleware } from "@reduxjs/toolkit";
import { chatReset } from "@/features/support-chat/slice";
import { clearPrivateBrowserData } from "@/lib/session-data";
import { api } from "@/store/api";
import { broadcastAuth } from "@/features/auth/auth-channel";
import { setLoginFlag } from "@/features/auth/login-flag";
import { loggedIn, sessionEnded, tokenRefreshed } from "@/features/auth/slice";

/**
 * Everything that must happen when a login starts or ends, in one place.
 * Whichever way a login ends (logout, a refused refresh, another tab), the clean-up is the same.
 *
 * This is a plain middleware and not RTK's createListenerMiddleware on purpose: that one makes
 * random ids when the store is created, and Next.js (Cache Components) refuses randomness
 * while a page is prerendered on the server.
 */
export const sessionMiddleware: Middleware = (store) => (next) => (action) => {
  const result = next(action);

  if (loggedIn.match(action)) {
    setLoginFlag(); // remember the login, so a reload can restore it
    broadcastAuth("login");
  } else if (tokenRefreshed.match(action)) {
    setLoginFlag();
  } else if (sessionEnded.match(action)) {
    clearPrivateBrowserData(); // login flag, pending product, checkout key
    store.dispatch(chatReset()); // closes the chat. Its messages disappear with it
    store.dispatch(api.util.resetApiState()); // every cached answer: cart, orders, profile
    if (action.payload.broadcast) broadcastAuth("logout");
  }

  return result;
};
