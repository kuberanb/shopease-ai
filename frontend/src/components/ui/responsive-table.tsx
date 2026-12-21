import type { ReactNode } from "react";
import { cn } from "@/lib/cn";

export type Column<T> = {
  header: string;
  cell: (row: T) => ReactNode;
  className?: string;
};

/**
 * A table on larger screens. On a phone every row becomes a card, with the column name
 * in front of each value, so nothing needs to scroll sideways.
 */
export function ResponsiveTable<T>({
  columns,
  rows,
  rowKey,
  caption,
}: {
  columns: Column<T>[];
  rows: T[];
  rowKey: (row: T) => string;
  caption: string;
}) {
  return (
    <>
      <div className="hidden overflow-x-auto rounded-card border border-border bg-surface md:block">
        <table className="w-full text-left text-sm">
          <caption className="sr-only">{caption}</caption>
          <thead className="border-b border-border bg-muted text-foreground-muted">
            <tr>
              {columns.map((column) => (
                <th key={column.header} scope="col" className="px-4 py-3 font-medium">
                  {column.header}
                </th>
              ))}
            </tr>
          </thead>
          <tbody className="divide-y divide-border">
            {rows.map((row) => (
              <tr key={rowKey(row)}>
                {columns.map((column) => (
                  <td
                    key={column.header}
                    className={cn("px-4 py-3 align-middle", column.className)}
                  >
                    {column.cell(row)}
                  </td>
                ))}
              </tr>
            ))}
          </tbody>
        </table>
      </div>

      <ul className="space-y-3 md:hidden" aria-label={caption}>
        {rows.map((row) => (
          <li
            key={rowKey(row)}
            className="space-y-2 rounded-card border border-border bg-surface p-4"
          >
            {columns.map((column) => (
              <div key={column.header} className="flex items-start justify-between gap-4 text-sm">
                <span className="text-foreground-muted">{column.header}</span>
                <span className={cn("min-w-0 text-right", column.className)}>
                  {column.cell(row)}
                </span>
              </div>
            ))}
          </li>
        ))}
      </ul>
    </>
  );
}
