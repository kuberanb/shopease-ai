"use client";

import { ImageOff, Plus } from "lucide-react";
import Image from "next/image";
import Link from "next/link";
import { useEffect, useRef, useState } from "react";
import { Badge } from "@/components/ui/badge";
import { buttonStyles } from "@/components/ui/button";
import { EmptyState } from "@/components/ui/empty-state";
import { ErrorState } from "@/components/ui/error-state";
import { SearchInput, SelectField } from "@/components/ui/field";
import { PageHeader } from "@/components/ui/page-header";
import { Pagination } from "@/components/ui/pagination";
import { Price } from "@/components/ui/price";
import { ResponsiveTable, type Column } from "@/components/ui/responsive-table";
import { Skeleton } from "@/components/ui/skeleton";
import { useGetAdminProductsQuery, type AdminProductFilters } from "@/features/admin/products/api";
import { useDebouncedValue } from "@/lib/use-debounced-value";
import { readPage, useUrlParams } from "@/lib/use-url-params";
import type { ApiError } from "@/types/api";
import type { AdminProductListItem } from "@/types/catalog";

const PAGE_SIZE = 20;

const columns: Column<AdminProductListItem>[] = [
  {
    header: "Product",
    cell: (product) => (
      <Link href={`/admin/products/${product.id}`} className="flex items-center gap-3 text-left">
        <span className="relative size-10 shrink-0 overflow-hidden rounded-control bg-muted">
          {product.image_url ? (
            <Image src={product.image_url} alt="" fill sizes="40px" className="object-cover" />
          ) : (
            <ImageOff className="m-3 size-4 text-foreground-muted" aria-hidden="true" />
          )}
        </span>
        <span className="font-medium text-primary underline">{product.name}</span>
      </Link>
    ),
  },
  { header: "SKU", cell: (product) => product.sku },
  { header: "Category", cell: (product) => product.category_name },
  { header: "Price", cell: (product) => <Price amount={product.price} />, className: "text-right" },
  {
    header: "Stock",
    cell: (product) => (
      <span className={product.stock === 0 ? "font-medium text-danger" : undefined}>
        {product.stock}
      </span>
    ),
    className: "text-right",
  },
  {
    header: "Status",
    cell: (product) =>
      product.is_active ? (
        <Badge tone="success">Active</Badge>
      ) : (
        <Badge tone="neutral">Hidden</Badge>
      ),
  },
];

/** Reads the filters from the address. A value that is not allowed is dropped (the API says 422). */
function readFilters(params: { get(name: string): string | null }): AdminProductFilters {
  const filters: AdminProductFilters = {
    page: readPage(params),
    page_size: PAGE_SIZE,
    sort: "newest",
  };
  const search = params.get("search")?.trim().slice(0, 100);
  if (search) filters.search = search;
  const active = params.get("is_active");
  if (active === "true" || active === "false") filters.is_active = active === "true";
  if (params.get("in_stock") === "false") filters.in_stock = false;
  return filters;
}

export function AdminProductsList() {
  const { params, update } = useUrlParams();
  const filters = readFilters(params);
  const { data, error, isFetching, refetch } = useGetAdminProductsQuery(filters);

  const urlSearch = params.get("search") ?? "";
  const [text, setText] = useState(urlSearch);
  const pushed = useRef(urlSearch);
  const debounced = useDebouncedValue(text, 300);
  useEffect(() => {
    const trimmed = debounced.trim();
    if (trimmed !== pushed.current) {
      pushed.current = trimmed;
      update({ search: trimmed });
    }
  }, [debounced, update]);

  return (
    <>
      <PageHeader
        title="Products"
        actions={
          <Link href="/admin/products/new" className={buttonStyles()}>
            <Plus className="size-4" aria-hidden="true" />
            New product
          </Link>
        }
      />
      <div className="mb-4 flex flex-wrap items-end gap-3">
        <div className="min-w-0 flex-1 basis-60 space-y-1.5">
          <label htmlFor="admin-product-search" className="block text-sm font-medium">
            Search
          </label>
          <SearchInput
            id="admin-product-search"
            label="Search products"
            placeholder="Name or description"
            value={text}
            maxLength={100}
            onChange={(event) => setText(event.target.value)}
          />
        </div>
        <SelectField
          label="Shown in the shop"
          className="w-full sm:w-48"
          value={params.get("is_active") ?? ""}
          onChange={(event) => update({ is_active: event.target.value })}
        >
          <option value="">All</option>
          <option value="true">Active</option>
          <option value="false">Hidden</option>
        </SelectField>
        <SelectField
          label="Stock"
          className="w-full sm:w-48"
          value={params.get("in_stock") ?? ""}
          onChange={(event) => update({ in_stock: event.target.value })}
        >
          <option value="">All</option>
          <option value="false">Out of stock</option>
        </SelectField>
      </div>

      {error ? (
        <ErrorState error={error as ApiError} onRetry={() => void refetch()} />
      ) : !data ? (
        <Skeleton className="h-64" />
      ) : data.items.length === 0 ? (
        <EmptyState
          title="No products found"
          description="Change the filters, or add a product."
          action={
            <Link href="/admin/products/new" className={buttonStyles()}>
              New product
            </Link>
          }
        />
      ) : (
        <div className={isFetching ? "opacity-60 transition-opacity" : "transition-opacity"}>
          <p className="mb-2 text-sm text-foreground-muted">{data.total} products</p>
          <ResponsiveTable
            columns={columns}
            rows={data.items}
            rowKey={(product) => product.id}
            caption="Products"
          />
          <Pagination
            page={data.page}
            pageSize={data.page_size}
            total={data.total}
            onPageChange={(page) => update({ page: String(page) })}
          />
        </div>
      )}
    </>
  );
}
