"use client";

import { SlidersHorizontal } from "lucide-react";
import { useRouter } from "next/navigation";
import { useEffect, useRef, useState, type FormEvent, type ReactNode } from "react";
import { Button } from "@/components/ui/button";
import { Drawer } from "@/components/ui/drawer";
import { EmptyState } from "@/components/ui/empty-state";
import { ErrorState } from "@/components/ui/error-state";
import { CheckboxField, SearchInput, SelectField, TextField } from "@/components/ui/field";
import { useGetCategoriesQuery, useGetProductsQuery } from "@/features/catalog/api";
import { ProductGrid, ProductGridSkeleton } from "@/features/catalog/components/product-card";
import { ProductPages } from "@/features/catalog/components/product-pages";
import { SORT_OPTIONS, filtersFromParams, hasNoFilters } from "@/features/catalog/filters";
import { useDebouncedValue } from "@/lib/use-debounced-value";
import { useUrlParams, type ParamPatch } from "@/lib/use-url-params";
import type { ApiError } from "@/types/api";

type Patch = ParamPatch;

/**
 * A product list with search, filters, sorting and pages. Everything the visitor chooses is
 * in the address (?search=...&sort=...), so a page can be shared and the back button works.
 *
 * Plain view (no filters): shows `children`, the first page that the server already drew
 * and cached. This is what search engines and a first visit get.
 * Any filter: the browser asks the API itself (RTK Query), so every visitor uses their own
 * rate limit and not the website server's.
 */
export function ProductBrowser({
  category,
  children,
}: {
  /** A category slug: the list is limited to it and has no category filter. */
  category?: string;
  children: ReactNode;
}) {
  const router = useRouter();
  const { params, update, pathname } = useUrlParams();
  const [drawerOpen, setDrawerOpen] = useState(false);

  const filters = filtersFromParams(params, category);
  const isPlainView = hasNoFilters(params);
  const { data, error, isFetching, refetch } = useGetProductsQuery(filters, { skip: isPlainView });

  const panel = <FilterPanel params={params} showCategories={!category} update={update} />;

  return (
    <div className="gap-8 lg:grid lg:grid-cols-[16rem_1fr]">
      <aside className="hidden lg:block" aria-label="Filters">
        {panel}
      </aside>

      <div className="min-w-0 space-y-4">
        <div className="flex flex-wrap items-end gap-3">
          <SearchBox params={params} update={update} />
          <SelectField
            label="Sort by"
            className="w-full sm:w-52"
            value={filters.sort ?? "newest"}
            onChange={(event) =>
              update({ sort: event.target.value === "newest" ? null : event.target.value })
            }
          >
            {SORT_OPTIONS.map((option) => (
              <option key={option.value} value={option.value}>
                {option.label}
              </option>
            ))}
          </SelectField>
          <Button variant="secondary" className="lg:hidden" onClick={() => setDrawerOpen(true)}>
            <SlidersHorizontal className="size-4" aria-hidden="true" />
            Filters
          </Button>
        </div>

        <Drawer open={drawerOpen} onOpenChange={setDrawerOpen} title="Filters">
          <FilterPanel
            params={params}
            showCategories={!category}
            update={(patch) => {
              update(patch);
              setDrawerOpen(false);
            }}
          />
        </Drawer>

        <div aria-live="polite">
          {isPlainView ? (
            children
          ) : error ? (
            <ErrorState error={error as ApiError} onRetry={() => void refetch()} />
          ) : !data ? (
            <ProductGridSkeleton />
          ) : data.items.length === 0 ? (
            <EmptyState
              title="No products found"
              description="Try fewer filters or a different search."
              action={
                <Button variant="secondary" onClick={() => router.push(pathname)}>
                  Clear filters
                </Button>
              }
            />
          ) : (
            <div className={isFetching ? "opacity-60 transition-opacity" : "transition-opacity"}>
              <p className="mb-3 text-sm text-foreground-muted">{data.total} products</p>
              <ProductGrid products={data.items} />
              <ProductPages page={data.page} pageSize={data.page_size} total={data.total} />
            </div>
          )}
        </div>
      </div>
    </div>
  );
}

/** The search box. It waits 300 ms after the last key, so typing does not send a request per letter. */
function SearchBox({
  params,
  update,
}: {
  params: URLSearchParams | Readonly<URLSearchParams>;
  update: (patch: Patch) => void;
}) {
  const urlSearch = params.get("search") ?? "";
  const [text, setText] = useState(urlSearch);
  // The last value this box put in the address. It lets us tell "the address changed because
  // I typed" from "the address changed from outside", such as the search of the header.
  const pushed = useRef(urlSearch);
  const debounced = useDebouncedValue(text, 300);

  useEffect(() => {
    if (urlSearch !== pushed.current) {
      pushed.current = urlSearch;
      setText(urlSearch);
    }
  }, [urlSearch]);

  useEffect(() => {
    const trimmed = debounced.trim();
    if (trimmed !== pushed.current) {
      pushed.current = trimmed;
      update({ search: trimmed });
    }
  }, [debounced, update]);

  return (
    <div className="min-w-0 flex-1 basis-60 space-y-1.5">
      <label htmlFor="list-search" className="block text-sm font-medium">
        Search
      </label>
      <SearchInput
        id="list-search"
        label="Search in this list"
        placeholder="Search products"
        value={text}
        maxLength={100}
        onChange={(event) => setText(event.target.value)}
      />
    </div>
  );
}

function FilterPanel({
  params,
  showCategories,
  update,
}: {
  params: URLSearchParams | Readonly<URLSearchParams>;
  showCategories: boolean;
  update: (patch: Patch) => void;
}) {
  const { data: categories } = useGetCategoriesQuery(undefined, { skip: !showCategories });
  const [min, setMin] = useState(params.get("min_price") ?? "");
  const [max, setMax] = useState(params.get("max_price") ?? "");

  function applyPrice(event: FormEvent) {
    event.preventDefault();
    update({ min_price: min.trim(), max_price: max.trim() });
  }

  return (
    <div className="space-y-6">
      {showCategories && categories ? (
        <section aria-label="Category">
          <h2 className="mb-2 text-sm font-semibold">Category</h2>
          <ul className="space-y-1">
            <li>
              <FilterLink
                active={!params.get("category")}
                onClick={() => update({ category: null })}
              >
                All
              </FilterLink>
            </li>
            {categories.items.map((item) => (
              <li key={item.id}>
                <FilterLink
                  active={params.get("category") === item.slug}
                  onClick={() => update({ category: item.slug })}
                >
                  {item.name}
                </FilterLink>
              </li>
            ))}
          </ul>
        </section>
      ) : null}

      <form onSubmit={applyPrice} className="space-y-3">
        <h2 className="text-sm font-semibold">Price</h2>
        <div className="flex gap-2">
          <TextField
            label="From"
            inputMode="decimal"
            placeholder="0"
            value={min}
            onChange={(event) => setMin(event.target.value)}
          />
          <TextField
            label="To"
            inputMode="decimal"
            placeholder="Any"
            value={max}
            onChange={(event) => setMax(event.target.value)}
          />
        </div>
        <Button type="submit" variant="secondary" size="sm" className="w-full">
          Apply price
        </Button>
      </form>

      <CheckboxField
        label="In stock only"
        checked={params.get("in_stock") === "true"}
        onChange={(event) => update({ in_stock: event.target.checked ? "true" : null })}
      />
    </div>
  );
}

function FilterLink({
  active,
  onClick,
  children,
}: {
  active: boolean;
  onClick: () => void;
  children: ReactNode;
}) {
  return (
    <button
      type="button"
      onClick={onClick}
      aria-pressed={active}
      className={`flex min-h-11 w-full items-center rounded-control px-3 text-left text-sm hover:bg-muted ${active ? "bg-primary-soft font-medium text-primary-hover" : ""}`}
    >
      {children}
    </button>
  );
}
