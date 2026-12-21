import { config } from "@/lib/config";

// A fixed locale, so the server and the browser write the same text and React does not complain.
const LOCALE = "en-IN";
const DECIMAL = /^-?\d+(\.\d+)?$/;

const formatters = new Map<string, Intl.NumberFormat>();

/**
 * Shows an amount from the API, such as "499.90".
 *
 * The amount is passed on as text. Intl.NumberFormat reads such text exactly, so
 * "9999999999.99" stays correct. parseFloat would round it.
 * The website never adds up prices: totals come from the API.
 */
export function formatMoney(amount: string, currency: string = config.currency): string {
  if (!DECIMAL.test(amount)) return amount;
  const formatter =
    formatters.get(currency) ?? new Intl.NumberFormat(LOCALE, { style: "currency", currency });
  formatters.set(currency, formatter);
  return formatter.format(amount as `${number}`);
}
