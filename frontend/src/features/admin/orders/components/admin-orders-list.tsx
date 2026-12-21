"use client";

import Link from "next/link";
import { useEffect, useRef, useState } from "react";
import { EmptyState } from "@/components/ui/empty-state";
import { ErrorState } from "@/components/ui/error-state";
import { SearchInput, SelectField, TextField } from "@/components/ui/field";
import { PageHeader } from "@/components/ui/page-header";
import { Pagination } from "@/components/ui/pagination";
import { Price } from "@/components/ui/price";
import { ResponsiveTable, type Column } from "@/components/ui/responsive-table";
import { Skeleton } from "@/components/ui/skeleton";
import { useGetAdminOrdersQuery, type AdminOrderFilters } from "@/features/admin/orders/api";
import { OrderStatusBadge } from "@/features/orders/components/order-status-badge";
import { endOfDayIso, formatDateTime, startOfDayIso } from "@/lib/dates";
import { useDebouncedValue } from "@/lib/use-debounced-value";
import { readPage, useUrlParams } from "@/lib/use-url-params";
import type { ApiError } from "@/types/api";
import type { AdminOrderListItem, OrderStatus } from "@/types/order";

const PAGE_SIZE = 20;
const STATUSES: OrderStatus[] = ["pending", "confirmed", "shipped", "delivered", "cancelled"];
const DAY = /^\d{4}-\d{2}-\d{2}$/;

const columns: Column<AdminOrderListItem>[] = [
  {
    header: "Order",
    cell: (order) => (
      <Link href={`/admin/orders/${order.id}`} className="font-medium text-primary underline">
        {order.order_number}
      </Link>
    ),
  },
  { header: "Date", cell: (order) => formatDateTime(order.created_at) },
  { header: "Status", cell: (order) => <OrderStatusBadge status={order.status} /> },
  {
    header: "Total",
    cell: (order) => (
      <Price amount={order.total} currency={order.currency} className="font-medium" />
    ),
    className: "text-right",
  },
];

/** Filters come from the address. A value that is not allowed is dropped, because the API answers 422. */
function readFilters(params: { get(name: string): string | null }): AdminOrderFilters {
  const filters: AdminOrderFilters = { page: readPage(params), page_size: PAGE_SIZE };
  const status = params.get("status");
  if (status && (STATUSES as string[]).includes(status)) filters.status = status as OrderStatus;
  const number = params.get("order_number")?.trim().slice(0, 50);
  if (number) filters.order_number = number;
  const from = params.get("from");
  if (from && DAY.test(from)) filters.date_from = startOfDayIso(from);
  const to = params.get("to");
  if (to && DAY.test(to)) filters.date_to = endOfDayIso(to);
  return filters;
}

export function AdminOrdersList() {
  const { params, update } = useUrlParams();
  const filters = readFilters(params);
  const { data, error, isFetching, refetch } = useGetAdminOrdersQuery(filters);

  const urlNumber = params.get("order_number") ?? "";
  const [text, setText] = useState(urlNumber);
  const pushed = useRef(urlNumber);
  const debounced = useDebouncedValue(text, 300);
  useEffect(() => {
    const trimmed = debounced.trim();
    if (trimmed !== pushed.current) {
      pushed.current = trimmed;
      update({ order_number: trimmed });
    }
  }, [debounced, update]);

  return (
    <>
      <PageHeader title="Orders" />
      <div className="mb-4 flex flex-wrap items-end gap-3">
        <div className="min-w-0 flex-1 basis-52 space-y-1.5">
          <label htmlFor="admin-order-number" className="block text-sm font-medium">
            Order number
          </label>
          <SearchInput
            id="admin-order-number"
            label="Search by order number"
            value={text}
            maxLength={50}
            onChange={(event) => setText(event.target.value)}
          />
        </div>
        <SelectField
          label="Status"
          className="w-full sm:w-44"
          value={filters.status ?? ""}
          onChange={(event) => update({ status: event.target.value })}
        >
          <option value="">All</option>
          {STATUSES.map((status) => (
            <option key={status} value={status}>
              {status[0]!.toUpperCase() + status.slice(1)}
            </option>
          ))}
        </SelectField>
        <TextField
          label="From"
          type="date"
          className="w-full sm:w-44"
          value={params.get("from") ?? ""}
          onChange={(event) => update({ from: event.target.value })}
        />
        <TextField
          label="To (included)"
          type="date"
          className="w-full sm:w-44"
          value={params.get("to") ?? ""}
          onChange={(event) => update({ to: event.target.value })}
        />
      </div>

      {error ? (
        <ErrorState error={error as ApiError} onRetry={() => void refetch()} />
      ) : !data ? (
        <Skeleton className="h-64" />
      ) : data.items.length === 0 ? (
        <EmptyState title="No orders found" description="Change the filters to see more." />
      ) : (
        <div className={isFetching ? "opacity-60 transition-opacity" : "transition-opacity"}>
          <p className="mb-2 text-sm text-foreground-muted">{data.total} orders</p>
          <ResponsiveTable
            columns={columns}
            rows={data.items}
            rowKey={(order) => order.id}
            caption="Orders"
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
