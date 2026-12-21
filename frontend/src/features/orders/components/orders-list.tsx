"use client";

import Link from "next/link";
import { useState } from "react";
import { buttonStyles } from "@/components/ui/button";
import { EmptyState } from "@/components/ui/empty-state";
import { ErrorState } from "@/components/ui/error-state";
import { Pagination } from "@/components/ui/pagination";
import { Price } from "@/components/ui/price";
import { ResponsiveTable, type Column } from "@/components/ui/responsive-table";
import { Skeleton } from "@/components/ui/skeleton";
import { useGetOrdersQuery } from "@/features/orders/api";
import { OrderStatusBadge } from "@/features/orders/components/order-status-badge";
import { formatDate } from "@/lib/dates";
import type { ApiError } from "@/types/api";
import type { OrderListItem } from "@/types/order";

const columns: Column<OrderListItem>[] = [
  {
    header: "Order",
    cell: (order) => (
      <Link href={`/account/orders/${order.id}`} className="font-medium text-primary underline">
        {order.order_number}
      </Link>
    ),
  },
  { header: "Date", cell: (order) => formatDate(order.created_at) },
  { header: "Status", cell: (order) => <OrderStatusBadge status={order.status} /> },
  {
    header: "Total",
    cell: (order) => (
      <Price amount={order.total} currency={order.currency} className="font-medium" />
    ),
    className: "text-right",
  },
];

export function OrdersList() {
  const [page, setPage] = useState(1);
  const { data, error, isFetching, refetch } = useGetOrdersQuery({ page, page_size: 10 });

  if (error) return <ErrorState error={error as ApiError} onRetry={() => void refetch()} />;
  if (!data) return <Skeleton className="h-64" />;
  if (data.total === 0) {
    return (
      <EmptyState
        title="You have no orders yet"
        description="When you place an order, you can follow it here."
        action={
          <Link href="/products" className={buttonStyles()}>
            Start shopping
          </Link>
        }
      />
    );
  }

  return (
    <div className={isFetching ? "opacity-60 transition-opacity" : "transition-opacity"}>
      <ResponsiveTable
        columns={columns}
        rows={data.items}
        rowKey={(order) => order.id}
        caption="Your orders"
      />
      <Pagination
        page={data.page}
        pageSize={data.page_size}
        total={data.total}
        onPageChange={setPage}
      />
    </div>
  );
}
