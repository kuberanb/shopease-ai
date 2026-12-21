"use client";

import { useEffect, useState } from "react";
import { useAppSelector } from "@/store/hooks";

/** Waits this long before showing the bar, so quick answers do not make it flash. */
const DELAY_MS = 300;

/**
 * A thin bar at the top of the page while the browser waits for the API (any request that
 * RTK Query has started and not finished). It is the one sign of "something is loading" that
 * every page shares. It is hidden from screen readers: each page has its own loading text.
 */
export function TopProgress() {
  const busy = useAppSelector(
    (state) =>
      Object.values(state.api.queries).some((query) => query?.status === "pending") ||
      Object.values(state.api.mutations).some((mutation) => mutation?.status === "pending"),
  );
  const [visible, setVisible] = useState(false);

  useEffect(() => {
    if (!busy) {
      const hide = setTimeout(() => setVisible(false), 0);
      return () => clearTimeout(hide);
    }
    const show = setTimeout(() => setVisible(true), DELAY_MS);
    return () => clearTimeout(show);
  }, [busy]);

  if (!visible) return null;
  return (
    <div
      aria-hidden="true"
      className="pointer-events-none fixed inset-x-0 top-0 z-[60] h-1 overflow-hidden bg-primary-soft"
    >
      <div className="h-full w-1/3 animate-progress rounded-full bg-primary" />
    </div>
  );
}
