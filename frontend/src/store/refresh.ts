import type { UnknownAction } from "@reduxjs/toolkit";
import { callApi, toApiError } from "@/lib/api-client";
import { sessionEnded, tokenRefreshed, type AuthState } from "@/features/auth/slice";
import { withAuthLock } from "@/store/auth-lock";
import type { ApiError } from "@/types/api";

/**
 * The only code that refreshes a login. How it works: CLAUDE.md, "Login and roles".
 */

export type AccessTokenResponse = { access_token: string; expires_in: number };

/** What a caller needs from the store. The type is small on purpose, so this file stays simple. */
export type StoreLike = {
  dispatch: (action: UnknownAction) => unknown;
  getState: () => unknown;
};

export type RefreshResult =
  /** There is a new access token. */
  | { kind: "ok"; accessToken: string }
  /** The API refused the cookie: the login is over, and the session has been ended. */
  | { kind: "ended" }
  /** The API or the network had a problem. The login may still be valid, so keep it. */
  | { kind: "unavailable"; error: ApiError }
  /** A login or logout happened while this waited. Do nothing. */
  | { kind: "stale" };

const MAX_CONFLICT_RETRIES = 2;
const CONFLICT_WAIT_MS = 500;

let inFlight: Promise<RefreshResult> | null = null;

const readEpoch = (store: StoreLike): number =>
  (store.getState() as { auth: AuthState }).auth.epoch;
const wait = (ms: number) => new Promise<void>((resolve) => setTimeout(resolve, ms));

/**
 * Gets a new access token with the refresh cookie.
 *
 * Many requests can fail with a 401 at the same moment. All of them wait for this one call
 * and share its result, so a login is never refreshed twice in parallel.
 */
export function refreshSession(store: StoreLike): Promise<RefreshResult> {
  inFlight ??= runRefresh(store).finally(() => {
    inFlight = null;
  });
  return inFlight;
}

async function runRefresh(store: StoreLike): Promise<RefreshResult> {
  const epochAtStart = readEpoch(store);

  return withAuthLock(async () => {
    // A login or logout was done while we waited for our turn. Its result is the truth.
    if (readEpoch(store) !== epochAtStart) return { kind: "stale" };

    for (let attempt = 0; ; attempt += 1) {
      try {
        const data = await callApi<AccessTokenResponse>("/auth/refresh", {
          method: "POST",
          credentials: "include", // sends the refresh cookie, and saves the new one
        });
        store.dispatch(tokenRefreshed(data.access_token, data.expires_in));
        return { kind: "ok", accessToken: data.access_token };
      } catch (caught) {
        const error = toApiError(caught);
        // 409: another tab refreshed a moment ago. Its new cookie is now in the browser.
        if (error.status === 409 && attempt < MAX_CONFLICT_RETRIES) {
          await wait(CONFLICT_WAIT_MS);
          continue;
        }
        // 401: the cookie is missing, expired, or the login was ended on the server.
        if (error.status === 401) {
          store.dispatch(sessionEnded());
          return { kind: "ended" };
        }
        // 429, 503, no network, anything else: do NOT log out. Try again later.
        return { kind: "unavailable", error };
      }
    }
  });
}
