import type { BaseQueryFn } from "@reduxjs/toolkit/query";
import { callApi, toApiError, type OnStreamEvent } from "@/lib/api-client";
import { buildQueryString } from "@/lib/query-string";
import { sessionEnded, type AuthState } from "@/features/auth/slice";
import { refreshSession } from "@/store/refresh";
import type { ApiError } from "@/types/api";

/** What an endpoint hands to the base query. */
export type RequestArgs = {
  url: string;
  method?: "GET" | "POST" | "PUT" | "PATCH" | "DELETE";
  body?: unknown;
  formData?: FormData;
  /** Query parameters. Empty values are left out, because the API answers 422 to them. */
  params?: Record<string, string | number | boolean | null | undefined>;
  headers?: Record<string, string>;
  credentials?: RequestCredentials;
  /** No token is sent and a 401 is not refreshed. For register and other open endpoints. */
  public?: boolean;
  /** Another service than the store API, see `CallOptions`. */
  baseUrl?: string;
  plain?: boolean;
  onEvent?: OnStreamEvent;
};

type Outcome = { data: unknown } | { error: ApiError };

/**
 * Sends a request to the API with the access token, and unwraps the response.
 * On a 401 it refreshes the login once and repeats the request once.
 */
export const baseQuery: BaseQueryFn<RequestArgs, unknown, ApiError> = async (args, queryApi) => {
  const { getState, dispatch, signal } = queryApi;
  const readAuth = (): AuthState => (getState() as { auth: AuthState }).auth;

  const attempt = async (token: string | null): Promise<Outcome> => {
    try {
      const data = await callApi<unknown>(`${args.url}${buildQueryString(args.params)}`, {
        method: args.method,
        body: args.body,
        formData: args.formData,
        headers: args.headers,
        credentials: args.credentials,
        baseUrl: args.baseUrl,
        plain: args.plain,
        onEvent: args.onEvent,
        token,
        signal,
      });
      return { data };
    } catch (caught) {
      return { error: toApiError(caught) };
    }
  };

  const before = readAuth();
  const first = await attempt(args.public ? null : before.accessToken);
  const needsRefresh =
    "error" in first && first.error.status === 401 && !args.public && before.accessToken !== null;
  if (!needsRefresh) return first;

  const refreshed = await refreshSession({ dispatch, getState });

  // If a login or logout happened meanwhile, this request belongs to the old login. Drop it.
  if (refreshed.kind === "ok" && readAuth().epoch === before.epoch) {
    const second = await attempt(refreshed.accessToken);
    // A fresh token was refused too, so the login really is over. Never loop.
    if ("error" in second && second.error.status === 401) dispatch(sessionEnded());
    return second;
  }
  // The server or network had a problem: show that, not a misleading "please log in".
  if (refreshed.kind === "unavailable") return { error: refreshed.error };
  return first;
};
