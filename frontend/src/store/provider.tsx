"use client";

import { useState, type ReactNode } from "react";
import { Provider } from "react-redux";
import { makeStore } from "@/store/store";

/**
 * Creates the store once for this page load and gives it to every component below.
 *
 * `serverState` is the state the server rendered the page with: the fresh state of a new store
 * (login status "checking"). Parts of a page can hydrate later than the rest, and by then
 * AuthBootstrap may already have changed the status to "guest". Without `serverState`, React
 * would compare the server's HTML with that newer state and report a hydration mismatch.
 * With it, React hydrates with the server's state first, and then updates to the real one.
 */
export function StoreProvider({ children }: { children: ReactNode }) {
  const [{ store, serverState }] = useState(() => {
    const created = makeStore();
    return { store: created, serverState: created.getState() };
  });
  return (
    <Provider store={store} serverState={serverState}>
      {children}
    </Provider>
  );
}
