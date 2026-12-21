import { z } from "zod";
import { money, name, sku, slug } from "@/lib/validation";

export const productSchema = z.object({
  category_id: z.string().min(1, "Choose a category"),
  name: name("a product name"),
  slug,
  sku,
  description: z.string().trim().max(10_000, "Use at most 10,000 characters"),
  price: money,
  is_active: z.boolean(),
});
export type ProductValues = z.infer<typeof productSchema>;

/** Only when creating. After that, stock is changed by adding or taking away, never overwritten. */
export const newProductSchema = productSchema.extend({
  stock: z.coerce
    .number({ error: "Enter a number" })
    .int("Use a whole number")
    .min(0, "Stock cannot be below 0")
    .max(1_000_000, "Use at most 1,000,000"),
});
export type NewProductValues = z.input<typeof newProductSchema>;

export const stockChangeSchema = z.object({
  change: z.coerce
    .number({ error: "Enter a number" })
    .int("Use a whole number")
    .min(-1_000_000)
    .max(1_000_000)
    .refine((value) => value !== 0, "Enter more or less than 0"),
});
export type StockChangeValues = z.input<typeof stockChangeSchema>;
