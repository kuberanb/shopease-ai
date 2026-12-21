import type { FieldPath, FieldValues, UseFormSetError } from "react-hook-form";
import type { ApiError } from "@/types/api";

/**
 * Puts the messages of a 422 under their fields.
 * Returns the message for the top of the form, or null if every problem found its field.
 * A field that the form does not have (such as `body`) goes to the top.
 */
export function applyApiErrors<T extends FieldValues>(
  error: ApiError,
  setError: UseFormSetError<T>,
  knownFields: readonly FieldPath<T>[],
): string | null {
  let unplaced = Object.keys(error.fields).length === 0;
  for (const [field, message] of Object.entries(error.fields)) {
    const known = knownFields.find((name) => name === field);
    if (known) setError(known, { type: "server", message });
    else unplaced = true;
  }
  if (error.status === 422 && !unplaced) return null;
  return error.message;
}

/** Text for a 429: how long to wait. */
export function waitMessage(error: ApiError): string {
  if (error.status !== 429 || !error.retryAfter) return error.message;
  const minutes = Math.ceil(error.retryAfter / 60);
  const wait = error.retryAfter < 60 ? `${error.retryAfter} seconds` : `${minutes} minutes`;
  return `Too many attempts. Please try again in ${wait}.`;
}
