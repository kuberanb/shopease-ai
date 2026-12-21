import { formatMoney } from "@/lib/money";

/** An amount from the API, shown as money. The amount is text: never turn it into a number. */
export function Price({
  amount,
  currency,
  className,
}: {
  amount: string;
  currency?: string;
  className?: string;
}) {
  return <span className={className}>{formatMoney(amount, currency)}</span>;
}
