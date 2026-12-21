import type { ProductFilters, ProductSort } from "@/types/catalog";

/** The filters that can be in the address of a product list. Anything else is ignored. */
export const SORT_OPTIONS: { value: ProductSort; label: string }[] = [
  { value: "newest", label: "Newest" },
  { value: "price_low", label: "Price: low to high" },
  { value: "price_high", label: "Price: high to low" },
  { value: "name", label: "Name" },
];

export const PAGE_SIZE = 20;
const PRICE = /^\d{1,10}(\.\d{1,2})?$/;

type ParamReader = { get(name: string): string | null };

/**
 * Reads the filters from the address of the page (?search=shirt&sort=price_low).
 * The address can be typed by anybody, so every value is checked, and a bad one is dropped.
 * The API answers 422 to bad values, so they must never reach it.
 */
export function filtersFromParams(params: ParamReader, category?: string): ProductFilters {
  const filters: ProductFilters = { page_size: PAGE_SIZE };

  const search = params.get("search")?.trim().slice(0, 100);
  if (search) filters.search = search;

  const wantedCategory = category ?? params.get("category")?.slice(0, 200);
  if (wantedCategory) filters.category = wantedCategory;

  const min = params.get("min_price");
  if (min && PRICE.test(min)) filters.min_price = min;
  const max = params.get("max_price");
  if (max && PRICE.test(max)) filters.max_price = max;

  if (params.get("in_stock") === "true") filters.in_stock = true;

  const sort = params.get("sort");
  if (SORT_OPTIONS.some((option) => option.value === sort)) filters.sort = sort as ProductSort;

  const page = Number.parseInt(params.get("page") ?? "", 10);
  if (Number.isInteger(page) && page >= 1 && page <= 100_000) filters.page = page;

  return filters;
}

/** True when nothing but the default view is asked for. */
export function hasNoFilters(params: { toString(): string }): boolean {
  return params.toString() === "";
}
