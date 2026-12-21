import { Badge, type BadgeTone } from "@/components/ui/badge";
import type { OrderStatus } from "@/types/order";

/**
 * THE ONLY PLACE with the colors of order statuses. The text is always shown too,
 * so the status is never told by color alone.
 */
const STATUS: Record<OrderStatus, { label: string; tone: BadgeTone }> = {
  pending: { label: "Pending", tone: "neutral" },
  confirmed: { label: "Confirmed", tone: "primary" },
  shipped: { label: "Shipped", tone: "warning" },
  delivered: { label: "Delivered", tone: "success" },
  cancelled: { label: "Cancelled", tone: "danger" },
};

export const statusLabel = (status: OrderStatus): string => STATUS[status].label;

export function OrderStatusBadge({ status }: { status: OrderStatus }) {
  return <Badge tone={STATUS[status].tone}>{STATUS[status].label}</Badge>;
}
