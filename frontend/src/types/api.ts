/** What every API response looks like, for success and for errors. */
export type ApiEnvelope<T> = {
  status: boolean;
  message: string;
  data: T | null;
  error: boolean;
};

/** Every list from the API comes one page at a time. */
export type Page<T> = {
  items: T[];
  page: number;
  page_size: number;
  total: number;
};

/**
 * Every failed request becomes this one shape, so components never look at raw responses.
 * It is a plain object (not an Error), because Redux only stores values it can serialize.
 */
export type ApiError = {
  /** The HTTP status, or "network" when no response arrived. */
  status: number | "network";
  /** Safe to show to the user. It comes from the API. */
  message: string;
  /** Messages for single form fields, from the `errors` of a 422. */
  fields: Record<string, string>;
  /** Extra data of the response, such as the products that are out of stock. */
  data: unknown;
  /** Seconds to wait, from the Retry-After header of a 429. */
  retryAfter: number | null;
  /** The X-Request-ID header. Shown with a crash, so the log line can be found. */
  requestId: string | null;
};

export type ListParams = {
  page?: number;
  page_size?: number;
};
