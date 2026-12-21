import { z } from "zod";
import { name, phone, postalCode } from "@/lib/validation";

export const addressSchema = z.object({
  full_name: name("the name of the person who receives the parcel"),
  phone,
  line1: name("the first address line"),
  line2: z.string().trim().max(200, "Use at most 200 characters"),
  city: name("the city"),
  state: name("the state"),
  postal_code: postalCode,
  country: z.string().regex(/^[A-Za-z]{2}$/, "Choose a country"),
  is_default: z.boolean(),
});

export type AddressValues = z.infer<typeof addressSchema>;

export const EMPTY_ADDRESS: AddressValues = {
  full_name: "",
  phone: "",
  line1: "",
  line2: "",
  city: "",
  state: "",
  postal_code: "",
  country: "IN",
  is_default: false,
};
