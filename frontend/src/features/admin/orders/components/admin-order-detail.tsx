"use client";

import Link from "next/link";
import { useState } from "react";
import { toast } from "sonner";
import { Alert } from "@/components/ui/alert";
import { Button } from "@/components/ui/button";
import { ConfirmDialog } from "@/components/ui/confirm-dialog";
import { ErrorState } from "@/components/ui/error-state";
import { TextAreaField } from "@/components/ui/field";
import { Card, PageHeader } from "@/components/ui/page-header";
import { Skeleton } from "@/components/ui/skeleton";
import { useGetAdminOrderQuery, useUpdateOrderStatusMutation } from "@/features/admin/orders/api";
import { useGetAdminUserQuery } from "@/features/admin/users/api";
import { OrderBody } from "@/features/orders/components/order-body";
import { OrderStatusBadge, statusLabel } from "@/features/orders/components/order-status-badge";
import { formatDateTime } from "@/lib/dates";
import type { ApiError } from "@/types/api";
import type { OrderStatus } from "@/types/order";

type NextStatus = Exclude<OrderStatus, "pending">;

/** The same moves as the API allows. The API refuses any other with a 409. */
const TRANSITIONS: Record<OrderStatus, NextStatus[]> = {
  pending: ["confirmed", "cancelled"],
  confirmed: ["shipped", "cancelled"],
  shipped: ["delivered", "cancelled"],
  delivered: [],
  cancelled: [],
};

export function AdminOrderDetail({ id }: { id: string }) {
  const { data: order, error, refetch } = useGetAdminOrderQuery(id);
  // The customer is loaded only here, not for every row of the list.
  const { data: customer } = useGetAdminUserQuery(order?.user_id ?? "", { skip: !order });

  if (error) {
    const apiError = error as ApiError;
    return apiError.status === 404 || apiError.status === 422 ? (
      <Alert tone="warning" title="Order not found">
        <Link href="/admin/orders" className="underline">
          Back to the orders
        </Link>
      </Alert>
    ) : (
      <ErrorState error={apiError} onRetry={() => void refetch()} />
    );
  }
  if (!order) return <Skeleton className="h-96" />;

  return (
    <>
      <PageHeader
        title={`Order ${order.order_number}`}
        description={`Placed ${formatDateTime(order.created_at)}`}
        actions={<OrderStatusBadge status={order.status} />}
      />
      <div className="space-y-6">
        <Card className="space-y-1 text-sm">
          <h2 className="font-semibold">Customer</h2>
          {customer ? (
            <>
              <p>{customer.full_name}</p>
              <p className="text-foreground-muted">{customer.email}</p>
            </>
          ) : (
            <p className="text-foreground-muted">Loading the customer…</p>
          )}
        </Card>
        <StatusUpdate orderId={order.id} status={order.status} />
        <OrderBody order={order} />
      </div>
    </>
  );
}

function StatusUpdate({ orderId, status }: { orderId: string; status: OrderStatus }) {
  const [updateStatus, { isLoading }] = useUpdateOrderStatusMutation();
  const [note, setNote] = useState("");
  const [cancelling, setCancelling] = useState(false);
  const options = TRANSITIONS[status];

  async function change(next: NextStatus) {
    try {
      await updateStatus({ id: orderId, status: next, note: note.trim() || undefined }).unwrap();
      toast.success(`Order is now ${statusLabel(next).toLowerCase()}`);
      setNote("");
    } catch (caught) {
      toast.error("Could not change the status", { description: (caught as ApiError).message });
    }
    setCancelling(false);
  }

  if (options.length === 0) {
    return (
      <Alert tone="info">
        This order is {statusLabel(status).toLowerCase()}. It cannot change any more.
      </Alert>
    );
  }

  return (
    <Card className="space-y-3">
      <h2 className="font-semibold">Change the status</h2>
      <TextAreaField
        label="Note (optional)"
        hint="Only admins see it."
        maxLength={500}
        value={note}
        onChange={(event) => setNote(event.target.value)}
      />
      <div className="flex flex-wrap gap-2">
        {options.map((next) =>
          next === "cancelled" ? (
            <Button
              key={next}
              variant="danger"
              disabled={isLoading}
              onClick={() => setCancelling(true)}
            >
              Cancel the order
            </Button>
          ) : (
            <Button key={next} loading={isLoading} onClick={() => void change(next)}>
              Mark as {statusLabel(next).toLowerCase()}
            </Button>
          ),
        )}
      </div>
      <ConfirmDialog
        open={cancelling}
        onOpenChange={setCancelling}
        title="Cancel this order?"
        description="The items go back into stock. This cannot be undone."
        confirmLabel="Cancel the order"
        danger
        loading={isLoading}
        onConfirm={() => void change("cancelled")}
      />
    </Card>
  );
}
