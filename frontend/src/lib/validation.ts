import { z } from "zod";

/**
 * Field rules shared by several forms. They repeat the API's rules to give faster feedback;
 * the API always decides (see "Form rules" in CLAUDE.md).
 */

const PHONE_PATTERN = /^\+?[0-9][0-9 ()-]{5,18}[0-9]$/;
const PHONE_MESSAGE = "Enter a valid phone number, such as +91 98765 43210";

export const name = (label: string) =>
  z.string().trim().min(1, `Enter ${label}`).max(200, `Use at most 200 characters`);

export const email = z.string().trim().pipe(z.email("Enter a valid email address"));

export const phone = z.string().trim().regex(PHONE_PATTERN, PHONE_MESSAGE);

/** Empty means "no phone". The form sends `null` or leaves the field out. */
export const optionalPhone = z
  .string()
  .trim()
  .refine((value) => value === "" || PHONE_PATTERN.test(value), PHONE_MESSAGE);

export const postalCode = z
  .string()
  .trim()
  .regex(/^[A-Za-z0-9][A-Za-z0-9 -]{1,11}$/, "Enter a valid postal code");

export const slug = z
  .string()
  .max(200, "Use at most 200 characters")
  .regex(/^[a-z0-9]+(-[a-z0-9]+)*$/, "Use lower-case letters and digits, joined by single dashes");

export const sku = z
  .string()
  .max(64, "Use at most 64 characters")
  .regex(/^[A-Za-z0-9._-]+$/, "Use letters, digits, dots, dashes and underscores");

/** Money as text, such as "499.90". At most two decimals. */
export const money = z
  .string()
  .trim()
  .regex(/^\d{1,10}(\.\d{1,2})?$/, "Enter an amount such as 499.90");

/** A new password. The API can also refuse a customer's very common password. */
export const newPassword = z
  .string()
  .min(8, "Use at least 8 characters")
  .max(128, "Use at most 128 characters");

/** Turns a lower-case name into a slug suggestion: "Blue Shirt!" becomes "blue-shirt". */
export function slugify(text: string): string {
  return text
    .toLowerCase()
    .normalize("NFKD")
    .replace(/[^a-z0-9]+/g, "-")
    .replace(/^-+|-+$/g, "")
    .slice(0, 200);
}
