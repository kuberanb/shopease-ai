import { config } from "@/lib/config";
import type { ApiEnvelope, ApiError } from "@/types/api";

/**
 * The only code that calls `fetch` for the API. It is used by the Redux base query (browser)
 * and by the server-side catalog (Next.js server), so both get the same error handling.
 */

/** What `callApi` throws. The Redux base query turns it into a plain `ApiError`. */
export class ApiRequestError extends Error {
  constructor(readonly apiError: ApiError) {
    super(apiError.message);
    this.name = "ApiRequestError";
  }
}

export type CallOptions = {
  method?: "GET" | "POST" | "PUT" | "PATCH" | "DELETE";
  /** Sent as JSON. */
  body?: unknown;
  /** Sent as a form, for image uploads. Use it instead of `body`. */
  formData?: FormData;
  /** The access token. It is sent as `Authorization: Bearer`. */
  token?: string | null;
  headers?: Record<string, string>;
  /**
   * "include" only for login, refresh and logout: the browser then sends and saves the
   * refresh cookie. Every other request leaves cookies out.
   */
  credentials?: RequestCredentials;
  signal?: AbortSignal;
  /** The API address. The default is the one for the browser. */
  baseUrl?: string;
  /** The answer is plain JSON without the envelope, and errors are `{ detail }`: the AI service. */
  plain?: boolean;
  /** The answer is a stream of server-sent events. Each one is passed on when it arrives. */
  onEvent?: OnStreamEvent;
};

export type OnStreamEvent = (name: string, data: unknown) => void;

const NETWORK_ERROR: ApiError = {
  status: "network",
  message: "Cannot reach the server. Please check your connection and try again.",
  fields: {},
  data: null,
  retryAfter: null,
  requestId: null,
};

/** Whatever was thrown becomes an `ApiError`, so callers never look at raw exceptions. */
export function toApiError(error: unknown): ApiError {
  return error instanceof ApiRequestError ? error.apiError : NETWORK_ERROR;
}

function isEnvelope(value: unknown): value is ApiEnvelope<unknown> {
  const { status, message } = (value ?? {}) as Partial<ApiEnvelope<unknown>>;
  return typeof status === "boolean" && typeof message === "string";
}

/** The `data` of a 422 is `{ errors: [{ field, message }] }`. Keep the first message per field. */
function readFieldErrors(data: unknown): Record<string, string> {
  const fields: Record<string, string> = {};
  const errors = (data as { errors?: unknown } | null)?.errors;
  if (!Array.isArray(errors)) return fields;
  for (const item of errors as ({ field?: unknown; message?: unknown } | null)[]) {
    if (typeof item?.field === "string" && typeof item.message === "string") {
      fields[item.field] ??= item.message;
    }
  }
  return fields;
}

function buildError(response: Response, envelope: ApiEnvelope<unknown> | null): ApiError {
  const retryAfter = Number.parseInt(response.headers.get("Retry-After") ?? "", 10);
  return {
    status: response.status,
    message: envelope?.message ?? `Something went wrong (error ${response.status}).`,
    fields: readFieldErrors(envelope?.data),
    data: envelope?.data ?? null,
    retryAfter: Number.isFinite(retryAfter) ? retryAfter : null,
    requestId: response.headers.get("X-Request-ID"),
  };
}

/** Reads server-sent events, which look like "event: token\ndata: {...}\n\n", until the end. */
async function readEvents(body: ReadableStream<Uint8Array>, onEvent: OnStreamEvent) {
  const decoder = new TextDecoder();
  const reader = body.getReader();
  let buffer = "";
  for (;;) {
    const { done, value } = await reader.read();
    if (done) return;
    buffer += decoder.decode(value, { stream: true });
    const events = buffer.split("\n\n");
    buffer = events.pop() ?? ""; // the last piece may still be incomplete
    for (const event of events) {
      const [, name, data] = /^event: (.*)\ndata: (.*)$/.exec(event) ?? [];
      if (name && data) onEvent(name, JSON.parse(data));
    }
  }
}

/**
 * Calls the API and returns the `data` of the response.
 * Throws `ApiRequestError` for every failure: no connection, an error status, or an answer
 * that is not in the API's format. Never logs anything, because a request can hold a password.
 */
export async function callApi<T>(path: string, options: CallOptions = {}): Promise<T> {
  const { method = "GET", formData, token, credentials, signal } = options;
  const headers = new Headers({ Accept: "application/json", ...options.headers });
  let body: BodyInit | undefined = formData; // the browser adds the multipart boundary itself
  if (!formData && options.body !== undefined) {
    headers.set("Content-Type", "application/json");
    body = JSON.stringify(options.body);
  }
  if (token) headers.set("Authorization", `Bearer ${token}`);

  let response: Response;
  try {
    const url = `${options.baseUrl ?? config.apiBase}${path}`;
    response = await fetch(url, { method, headers, body, credentials, signal });
  } catch (error) {
    // A cancelled request is not a failure. The caller decides what to do with it.
    if (error instanceof DOMException && error.name === "AbortError") throw error;
    throw new ApiRequestError(NETWORK_ERROR);
  }

  if (options.onEvent && response.ok && response.body) {
    await readEvents(response.body, options.onEvent);
    return null as T;
  }

  // An empty or non-JSON answer, such as a gateway error page, becomes null.
  const parsed: unknown = await response.json().catch(() => null);
  if (options.plain) {
    if (response.ok) return parsed as T;
    const detail = (parsed as { detail?: unknown } | null)?.detail;
    const message = typeof detail === "string" ? detail : null;
    throw new ApiRequestError(
      buildError(response, message ? { status: false, message, data: null, error: true } : null),
    );
  }
  const envelope = isEnvelope(parsed) ? parsed : null;
  if (!response.ok || !envelope || envelope.error) {
    throw new ApiRequestError(buildError(response, envelope));
  }
  return envelope.data as T;
}
