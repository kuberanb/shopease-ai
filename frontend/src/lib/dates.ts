const LOCALE = "en-IN";

const dateFormat = new Intl.DateTimeFormat(LOCALE, { dateStyle: "medium" });
const dateTimeFormat = new Intl.DateTimeFormat(LOCALE, { dateStyle: "medium", timeStyle: "short" });

/**
 * Dates from the API are UTC. These show them in the time zone of the browser.
 * Only call them in client components that render after the login is known: a page
 * made on the server would use the server's time zone, and React would complain.
 */
export function formatDate(iso: string): string {
  return dateFormat.format(new Date(iso));
}

export function formatDateTime(iso: string): string {
  return dateTimeFormat.format(new Date(iso));
}

/**
 * The start of a day chosen in a date field ("2026-12-01"), as the ISO time with a Z that
 * the API needs. The day starts in the time zone of the browser. Check the format before.
 */
export function startOfDayIso(day: string, addDays = 0): string {
  const [year, month, date] = day.split("-").map(Number) as [number, number, number];
  return new Date(year, month - 1, date + addDays).toISOString();
}

/** `date_to` of the API is not included, so the last day chosen means the start of the next one. */
export function endOfDayIso(day: string): string {
  return startOfDayIso(day, 1);
}
