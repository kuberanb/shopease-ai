type QueryValue = string | number | boolean | null | undefined;

/**
 * Builds "?a=1&b=2" from known filters.
 * The API answers 422 to empty values such as `min_price=`, so anything empty is left out.
 */
export function buildQueryString(params: Record<string, QueryValue> = {}): string {
  const search = new URLSearchParams();
  for (const [key, value] of Object.entries(params)) {
    if (value !== undefined && value !== null && value !== "") search.set(key, String(value));
  }
  const text = search.toString();
  return text ? `?${text}` : "";
}
