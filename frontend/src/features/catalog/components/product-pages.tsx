"use client";

import { Pagination } from "@/components/ui/pagination";
import { useUrlParams } from "@/lib/use-url-params";

/**
 * The page buttons of a product list. The page number is in the address (?page=2).
 * Page 1 has no `page` in the address, so going back to it shows the cached list from the
 * server again (see ProductBrowser).
 */
export function ProductPages({
  page,
  pageSize,
  total,
}: {
  page: number;
  pageSize: number;
  total: number;
}) {
  const { update } = useUrlParams();
  return (
    <Pagination
      page={page}
      pageSize={pageSize}
      total={total}
      onPageChange={(next) => {
        update({ page: next === 1 ? null : String(next) });
        // The buttons are below the list. Without this, the new page would open at its end.
        window.scrollTo({ top: 0 });
      }}
    />
  );
}
