import { countryName } from "@/features/addresses/countries";
import type { AddressFields } from "@/types/address";

/** An address as lines of text. Used for saved addresses and for the address of an order. */
export function AddressText({ address }: { address: AddressFields }) {
  return (
    <address className="space-y-0.5 text-sm not-italic">
      <p className="font-medium">{address.full_name}</p>
      <p>{address.line1}</p>
      {address.line2 ? <p>{address.line2}</p> : null}
      <p>
        {address.city}, {address.state} {address.postal_code}
      </p>
      <p>{countryName(address.country)}</p>
      <p className="text-foreground-muted">{address.phone}</p>
    </address>
  );
}
