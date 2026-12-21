/**
 * Two-letter country codes (ISO 3166). The API accepts any two letters. This list holds the
 * common ones, and the names come from the browser (Intl.DisplayNames), so no names are typed here.
 */
export const COUNTRY_CODES = [
  "IN",
  "US",
  "GB",
  "CA",
  "AU",
  "NZ",
  "IE",
  "SG",
  "AE",
  "SA",
  "QA",
  "KW",
  "OM",
  "BH",
  "DE",
  "FR",
  "ES",
  "IT",
  "NL",
  "BE",
  "CH",
  "AT",
  "SE",
  "NO",
  "DK",
  "FI",
  "PT",
  "PL",
  "JP",
  "KR",
  "CN",
  "HK",
  "MY",
  "TH",
  "ID",
  "PH",
  "VN",
  "LK",
  "NP",
  "BD",
  "PK",
  "ZA",
  "NG",
  "KE",
  "EG",
  "BR",
  "MX",
  "AR",
  "CL",
] as const;

let names: Intl.DisplayNames | null = null;

/** "IN" becomes "India". Falls back to the code if the browser does not know it. */
export function countryName(code: string): string {
  names ??= new Intl.DisplayNames(["en"], { type: "region" });
  try {
    return names.of(code) ?? code;
  } catch {
    return code;
  }
}

export function countryOptions(): { code: string; name: string }[] {
  return COUNTRY_CODES.map((code) => ({ code, name: countryName(code) })).sort((a, b) =>
    a.name.localeCompare(b.name),
  );
}
