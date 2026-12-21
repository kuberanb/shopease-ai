/** The fields of a delivery address. Each order keeps its own copy of them. */
export type AddressFields = {
  full_name: string;
  phone: string;
  line1: string;
  line2: string | null;
  city: string;
  state: string;
  postal_code: string;
  /** A two-letter country code, such as IN. */
  country: string;
};

export type Address = AddressFields & {
  id: string;
  is_default: boolean;
  created_at: string;
  updated_at: string;
};
