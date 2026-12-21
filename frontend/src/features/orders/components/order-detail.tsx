"use client";

import Link from "next/link";
import { useSearchParams } from "next/navigation";
import { useState } from "react";
import { toast } from "sonner";
import { Alert } from "@/components/ui/alert";
import { Button } from "@/components/ui/button";
import { ConfirmDialog } from "@/components/ui/confirm-dialog";
import { ErrorState } from "@/components/ui/error-state";
import { PageHeader } from "@/components/ui/page-header";
import { Skeleton } from "@/components/ui/skeleton";
import { useCancelOrderMutation, useGetOrderQuery } from "@/features/orders/api";
import { OrderBody } from "@/features/orders/components/order-body";
import { OrderStatusBadge } from "@/features/orders/components/order-status-badge";
import { formatDateTime } from "@/lib/dates";
import type { ApiError } from "@/types/api";

/** A customer can cancel while the order is not shipped yet. */
const CANCELLABLE = ["pending", "confirmed"];

export function OrderDetail({ id }: { id: string }) {
  const justPlaced = useSearchParams().get("placed") === "1";
  const { data: order, error, refetch } = useGetOrderQuery(id);
  const [cancelOrder, { isLoading: cancelling }] = useCancelOrderMutation();
  const [confirming, setConfirming] = useState(false);

  if (error) {
    const apiError = error as ApiError;
    return apiError.status === 404 ? (
      <Alert tone="warning" title="Order not found">
        This order does not exist, or it belongs to another account.{" "}
        <Link href="/account/orders" className="underline">
          Back to my orders
        </Link>
      </Alert>
    ) : (
      <ErrorState error={apiError} onRetry={() => void refetch()} />
    );
  }
  if (!order) return <Skeleton className="h-96" />;

  async function onCancel() {
    try {
      await cancelOrder(id).unwrap();
      toast.success("Order cancelled");
      setConfirming(false);
    } catch (caught) {
      toast.error("Could not cancel the order", { description: (caught as ApiError).message });
      setConfirming(false);
    }
  }

  return (
    <>
      {justPlaced ? (
        <Alert tone="success" title="Thank you! Your order is placed." className="mb-6">
          You pay with cash when it arrives. We will keep this page up to date.
        </Alert>
      ) : null}
      <PageHeader
        title={`Order ${order.order_number}`}
        description={`Placed on ${formatDateTime(order.created_at)}`}
        actions={
          <>
            <OrderStatusBadge status={order.status} />
            {CANCELLABLE.includes(order.status) ? (
              <Button variant="danger" size="sm" onClick={() => setConfirming(true)}>
                Cancel order
              </Button>
            ) : null}
          </>
        }
      />
      <OrderBody order={order} />
      <ConfirmDialog
        open={confirming}
        onOpenChange={setConfirming}
        title="Cancel this order?"
        description="The items go back to the shop. You cannot undo this."
        confirmLabel="Cancel order"
        danger
        loading={cancelling}
        onConfirm={() => void onCancel()}
      />
    </>
  );
}
