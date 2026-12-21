import { AddressText } from "@/features/addresses/components/address-text";
import { OrderStatusBadge, statusLabel } from "@/features/orders/components/order-status-badge";
import { Price } from "@/components/ui/price";
import { Card } from "@/components/ui/page-header";
import { formatDateTime } from "@/lib/dates";
import type { AdminOrder, Order } from "@/types/order";

const PAYMENT_STATUS = { pending: "To be paid on delivery", paid: "Paid", cancelled: "Cancelled" };

/**
 * The details of one order: items, totals, address, payment and history.
 * Customers and admins both use it. Only an admin's order has `changed_by` and `note` in
 * its history, and they are shown only when they are there.
 */
export function OrderBody({ order }: { order: Order | AdminOrder }) {
  return (
    <div className="space-y-6">
      <div className="grid gap-4 md:grid-cols-2">
        <Card className="space-y-2">
          <h2 className="font-semibold">Delivery address</h2>
          <AddressText address={order.shipping_address} />
        </Card>
        <Card className="space-y-2">
          <h2 className="font-semibold">Payment</h2>
          <p className="text-sm">Cash on delivery</p>
          <p className="text-sm text-foreground-muted">
            {PAYMENT_STATUS[order.payment_status]}
            {order.paid_at ? ` on ${formatDateTime(order.paid_at)}` : ""}
          </p>
        </Card>
      </div>

      <Card className="space-y-4">
        <h2 className="font-semibold">Items</h2>
        <ul className="divide-y divide-border text-sm">
          {order.items.map((item) => (
            <li key={item.product_id} className="flex justify-between gap-3 py-3">
              <div className="min-w-0">
                <p className="font-medium">{item.product_name}</p>
                <p className="text-foreground-muted">
                  {item.sku} · <Price amount={item.unit_price} currency={order.currency} /> ×{" "}
                  {item.quantity}
                </p>
              </div>
              <Price
                amount={item.line_total}
                currency={order.currency}
                className="shrink-0 font-medium"
              />
            </li>
          ))}
        </ul>
        <dl className="space-y-1 border-t border-border pt-3 text-sm">
          <div className="flex justify-between">
            <dt className="text-foreground-muted">Subtotal</dt>
            <dd>
              <Price amount={order.subtotal} currency={order.currency} />
            </dd>
          </div>
          <div className="flex justify-between">
            <dt className="text-foreground-muted">Delivery</dt>
            <dd>
              <Price amount={order.shipping_fee} currency={order.currency} />
            </dd>
          </div>
          <div className="flex justify-between text-base font-semibold">
            <dt>Total</dt>
            <dd>
              <Price amount={order.total} currency={order.currency} />
            </dd>
          </div>
        </dl>
      </Card>

      <Card className="space-y-3">
        <h2 className="font-semibold">History</h2>
        <ol className="space-y-3 border-l-2 border-border pl-4">
          {order.history.map((change, index) => (
            <li key={`${change.created_at}-${index}`} className="text-sm">
              <div className="flex flex-wrap items-center gap-2">
                <OrderStatusBadge status={change.to_status} />
                <span className="text-foreground-muted">{formatDateTime(change.created_at)}</span>
              </div>
              {change.from_status ? (
                <p className="text-foreground-muted">
                  From {statusLabel(change.from_status).toLowerCase()}
                </p>
              ) : null}
              {"note" in change && change.note ? <p className="mt-1">Note: {change.note}</p> : null}
              {"changed_by" in change ? (
                <p className="text-xs text-foreground-muted">By user {change.changed_by}</p>
              ) : null}
            </li>
          ))}
        </ol>
      </Card>
    </div>
  );
}
