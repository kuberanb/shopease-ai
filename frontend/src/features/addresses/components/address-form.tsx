"use client";

import { zodResolver } from "@hookform/resolvers/zod";
import { useState } from "react";
import { useForm } from "react-hook-form";
import { Alert } from "@/components/ui/alert";
import { Button } from "@/components/ui/button";
import { CheckboxField, SelectField, TextField } from "@/components/ui/field";
import { countryOptions } from "@/features/addresses/countries";
import { addressSchema, EMPTY_ADDRESS, type AddressValues } from "@/features/addresses/schemas";
import { applyApiErrors } from "@/lib/forms";
import type { ApiError } from "@/types/api";

const FIELDS = [
  "full_name",
  "phone",
  "line1",
  "line2",
  "city",
  "state",
  "postal_code",
  "country",
  "is_default",
] as const;

const countries = countryOptions();

/**
 * One form for adding and for changing an address.
 * `onSubmit` sends it to the API and throws the ApiError if that fails, and this form
 * puts the messages under the right fields.
 */
export function AddressForm({
  initial = EMPTY_ADDRESS,
  submitLabel,
  onSubmit,
  onCancel,
}: {
  initial?: AddressValues;
  submitLabel: string;
  onSubmit: (values: AddressValues) => Promise<void>;
  onCancel?: () => void;
}) {
  const [formError, setFormError] = useState<string | null>(null);
  const {
    register,
    handleSubmit,
    setError,
    formState: { errors, isSubmitting },
  } = useForm<AddressValues>({ resolver: zodResolver(addressSchema), defaultValues: initial });

  async function submit(values: AddressValues) {
    setFormError(null);
    try {
      await onSubmit(values);
    } catch (caught) {
      setFormError(applyApiErrors(caught as ApiError, setError, FIELDS));
    }
  }

  return (
    <form onSubmit={handleSubmit(submit)} method="post" noValidate className="space-y-3">
      {formError ? <Alert tone="danger">{formError}</Alert> : null}
      <TextField
        label="Full name"
        autoComplete="name"
        error={errors.full_name?.message}
        {...register("full_name")}
      />
      <TextField
        label="Phone"
        type="tel"
        autoComplete="tel"
        error={errors.phone?.message}
        {...register("phone")}
      />
      <TextField
        label="Address line 1"
        autoComplete="address-line1"
        error={errors.line1?.message}
        {...register("line1")}
      />
      <TextField
        label="Address line 2 (optional)"
        autoComplete="address-line2"
        error={errors.line2?.message}
        {...register("line2")}
      />
      <div className="grid gap-3 sm:grid-cols-2">
        <TextField
          label="City"
          autoComplete="address-level2"
          error={errors.city?.message}
          {...register("city")}
        />
        <TextField
          label="State"
          autoComplete="address-level1"
          error={errors.state?.message}
          {...register("state")}
        />
        <TextField
          label="Postal code"
          autoComplete="postal-code"
          error={errors.postal_code?.message}
          {...register("postal_code")}
        />
        <SelectField
          label="Country"
          autoComplete="country"
          error={errors.country?.message}
          {...register("country")}
        >
          {countries.map((country) => (
            <option key={country.code} value={country.code}>
              {country.name}
            </option>
          ))}
        </SelectField>
      </div>
      <CheckboxField label="Use as my default address" {...register("is_default")} />
      <div className="flex flex-col-reverse gap-2 pt-2 sm:flex-row sm:justify-end">
        {onCancel ? (
          <Button variant="secondary" onClick={onCancel} disabled={isSubmitting}>
            Cancel
          </Button>
        ) : null}
        <Button type="submit" loading={isSubmitting}>
          {submitLabel}
        </Button>
      </div>
    </form>
  );
}
