"use client";

import { usePathname, useRouter, useSearchParams } from "next/navigation";
import { useCallback } from "react";

export type ParamPatch = Record<string, string | null>;

/**
 * Filters, sorting and page numbers live in the address (?search=...&page=2), not in state.
 * So a page can be shared or bookmarked, and the back button works.
 *
 * `update` changes some parameters and keeps the rest. A value of null or "" removes it.
 * Any change except `page` itself starts again on page 1.
 * The component that uses this must be inside <Suspense>, because it reads the address.
 */
export function useUrlParams() {
  const router = useRouter();
  const pathname = usePathname();
  const params = useSearchParams();

  const update = useCallback(
    (patch: ParamPatch) => {
      const next = new URLSearchParams(params.toString());
      for (const [key, value] of Object.entries(patch)) {
        if (value === null || value === "") next.delete(key);
        else next.set(key, value);
      }
      if (!("page" in patch)) next.delete("page");
      const query = next.toString();
      router.push(query ? `${pathname}?${query}` : pathname, { scroll: false });
    },
    [params, pathname, router],
  );

  return { params, update, pathname };
}

/** `?page=3` as a number. Anything that is not a sensible page number is page 1. */
export function readPage(params: { get(name: string): string | null }): number {
  const page = Number.parseInt(params.get("page") ?? "", 10);
  return Number.isInteger(page) && page >= 1 && page <= 100_000 ? page : 1;
}
