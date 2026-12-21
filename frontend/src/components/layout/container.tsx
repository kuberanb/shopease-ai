import type { ReactNode } from "react";
import { cn } from "@/lib/cn";

/** Keeps content at a readable width and gives it the same side space on every page. */
export function Container({ children, className }: { children: ReactNode; className?: string }) {
  return (
    <div className={cn("mx-auto w-full max-w-7xl px-4 sm:px-6 lg:px-8", className)}>{children}</div>
  );
}
