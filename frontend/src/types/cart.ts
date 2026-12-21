import type { Money } from "@/types/catalog";

export type CartItem = {
  product_id: string;
  name: string;
  slug: string;
  price: Money;
  quantity: number;
  line_total: Money;
  /** False if checkout would refuse this item. */
  available: boolean;
  image_url: string | null;
  image_alt_text: string | null;
};

export type Cart = {
  items: CartItem[];
  currency: string;
  subtotal: Money;
  shipping_fee: Money;
  total: Money;
};
