import "server-only";
import { cacheLife } from "next/cache";
import { ApiRequestError, callApi } from "@/lib/api-client";
import { internalApiBase } from "@/lib/config";
import { buildQueryString } from "@/lib/query-string";
import type { Page } from "@/types/api";
import type { Category, Product, ProductFilters, ProductListItem } from "@/types/catalog";

/**
 * Public catalog data for pages that the Next.js server builds: home, categories, products.
 *
 * - Only public data. The server never has a token and never loads anything personal.
 * - Each function is cached for about a minute ("use cache"), so a flood of visitors, or a
 *   search engine, costs the API one request a minute. All server requests come from one
 *   IP address and share the API's rate limit, which makes this cache important.
 * - A thrown error is never cached. A 404 is: it returns null.
 * - Search and filters of a visitor do NOT go through here. The browser asks the API itself.
 */

const ONE_MINUTE = { stale: 60, revalidate: 60, expire: 3600 };

const get = <T>(path: string) => callApi<T>(path, { baseUrl: internalApiBase() });

export async function getCategories(): Promise<Category[]> {
  "use cache";
  cacheLife(ONE_MINUTE);
  return (await get<Page<Category>>("/categories?page_size=100")).items;
}

export async function getProductPage(filters: ProductFilters = {}): Promise<Page<ProductListItem>> {
  "use cache";
  cacheLife(ONE_MINUTE);
  return get<Page<ProductListItem>>(`/products${buildQueryString({ ...filters })}`);
}

/** Returns null for an unknown or inactive product, so the page can answer "not found". */
export async function getProduct(slug: string): Promise<Product | null> {
  "use cache";
  cacheLife(ONE_MINUTE);
  try {
    return await get<Product>(`/products/${encodeURIComponent(slug)}`);
  } catch (error) {
    if (error instanceof ApiRequestError && error.apiError.status === 404) return null;
    throw error;
  }
}
