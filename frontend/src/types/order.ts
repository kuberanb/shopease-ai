import type { AddressFields } from "@/types/address";
import type { Money } from "@/types/catalog";

export type OrderStatus = "pending" | "confirmed" | "shipped" | "delivered" | "cancelled";
export type PaymentStatus = "pending" | "paid" | "cancelled";

export type OrderListItem = {
  id: string;
  order_number: string;
  status: OrderStatus;
  payment_status: PaymentStatus;
  total: Money;
  currency: string;
  created_at: string;
};

export type AdminOrderListItem = OrderListItem & {
  user_id: string;
};

export type OrderItem = {
  product_id: string;
  product_name: string;
  sku: string;
  unit_price: Money;
  quantity: number;
  line_total: Money;
};

export type StatusChange = {
  from_status: OrderStatus | null;
  to_status: OrderStatus;
  created_at: string;
};

/** Only admins see who made a change, and the note. */
export type AdminStatusChange = StatusChange & {
  changed_by: string;
  note: string | null;
};

export type Order = OrderListItem & {
  subtotal: Money;
  shipping_fee: Money;
  payment_method: "cod";
  paid_at: string | null;
  shipping_address: AddressFields;
  items: OrderItem[];
  history: StatusChange[];
};

export type AdminOrder = Omit<Order, "history"> & {
  user_id: string;
  history: AdminStatusChange[];
};

/** The `data` of a 409 when checkout is refused. */
export type UnavailableItems = {
  items: { product_id: string; name: string; requested: number; available: number }[];
};
