"use client";

import { useEffect } from "react";
import { toast } from "sonner";
import { subscribeAuth } from "@/features/auth/auth-channel";
import { hasLoginFlag } from "@/features/auth/login-flag";
import { becameGuest, checkingStarted, sessionEnded } from "@/features/auth/slice";
import { api } from "@/store/api";
import { useAppDispatch, useAppSelector, useAppStore } from "@/store/hooks";
import { refreshSession } from "@/store/refresh";

/** Refresh this long before the access token expires, so requests never meet an expired one. */
const REFRESH_EARLY_MS = 60_000;
const RETRY_AFTER_FAILURE_MS = 30_000;

/**
 * Keeps the login alive. It renders nothing and lives once, in the root layout.
 *
 *  1. Page load:    restores the login from the refresh cookie, or becomes a guest.
 *  2. Timer:        refreshes the access token a minute before it expires.
 *  3. Tab wakes up: refreshes if the token is about to expire (timers sleep in hidden tabs).
 *  4. Other tabs:   follows a login or logout done in another tab.
 *
 * All of them call refreshSession(), which makes sure only one refresh runs at a time.
 */
export function AuthBootstrap() {
  const store = useAppStore();
  const dispatch = useAppDispatch();
  const status = useAppSelector((state) => state.auth.status);
  const expiresAt = useAppSelector((state) => state.auth.expiresAt);

  // 1. Restore the login.
  useEffect(() => {
    if (status !== "checking") return;
    if (!hasLoginFlag()) {
      dispatch(becameGuest()); // a guest never sends a request just to find that out
      return;
    }
    void refreshSession(store).then((result) => {
      if (result.kind !== "unavailable") return; // "ok" and "ended" already updated the state
      // The cookie may still be valid, so the flag stays and a reload tries again.
      dispatch(becameGuest());
      toast.error("We could not restore your login", {
        description: "Please check your connection and reload the page.",
      });
    });
  }, [status, store, dispatch]);

  // 2. Refresh before the token expires.
  useEffect(() => {
    if (status !== "authenticated" || expiresAt === null) return;
    let timer: ReturnType<typeof setTimeout>;
    let stopped = false;

    const schedule = (delay: number) => {
      timer = setTimeout(async () => {
        const result = await refreshSession(store);
        if (stopped || result.kind !== "unavailable") return; // success sets a new expiresAt
        toast.error("Connection problem", { description: "We will try again in a moment." });
        schedule(RETRY_AFTER_FAILURE_MS); // keep the login, try again
      }, delay);
    };
    schedule(Math.max(expiresAt - Date.now() - REFRESH_EARLY_MS, 0));

    return () => {
      stopped = true;
      clearTimeout(timer);
    };
  }, [status, expiresAt, store]);

  // 3. A tab that was asleep. Its timer may not have run.
  useEffect(() => {
    const onVisible = () => {
      if (document.visibilityState !== "visible") return;
      const { status: current, expiresAt: expiry } = store.getState().auth;
      if (
        current === "authenticated" &&
        expiry !== null &&
        expiry - Date.now() < REFRESH_EARLY_MS
      ) {
        void refreshSession(store);
      }
    };
    document.addEventListener("visibilitychange", onVisible);
    return () => document.removeEventListener("visibilitychange", onVisible);
  }, [store]);

  // 4. Another tab logged in or out.
  useEffect(() => {
    return subscribeAuth((message) => {
      if (message === "logout") {
        dispatch(sessionEnded({ broadcast: false })); // do not echo it back
      } else {
        dispatch(api.util.resetApiState());
        dispatch(checkingStarted()); // step 1 then restores the login from the cookie
      }
    });
  }, [dispatch]);

  return null;
}
