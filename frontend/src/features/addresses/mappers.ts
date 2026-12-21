import type { AddressInput } from "@/features/addresses/api";
import type { AddressValues } from "@/features/addresses/schemas";
import type { Address } from "@/types/address";

/** Turns the form values into what the API wants: an empty "line 2" becomes null (removed). */
export function toAddressInput(values: AddressValues): AddressInput {
  return { ...values, line2: values.line2 === "" ? null : values.line2 };
}

/** The other way: a saved address becomes the starting values of the form. */
export function toAddressValues(address: Address): AddressValues {
  return {
    full_name: address.full_name,
    phone: address.phone,
    line1: address.line1,
    line2: address.line2 ?? "",
    city: address.city,
    state: address.state,
    postal_code: address.postal_code,
    country: address.country,
    is_default: address.is_default,
  };
}
