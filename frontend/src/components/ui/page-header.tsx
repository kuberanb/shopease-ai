import { cn } from "@/lib/cn";
import type { ReactNode } from "react";

/** The title of a page. Every page has exactly one <h1>, and this is it. */
export function PageHeader({
  title,
  description,
  actions,
}: {
  title: string;
  description?: string;
  actions?: ReactNode;
}) {
  return (
    <div className="mb-6 flex flex-wrap items-start justify-between gap-3">
      <div className="min-w-0">
        <h1 className="text-2xl font-bold tracking-tight">{title}</h1>
        {description ? <p className="mt-1 text-foreground-muted">{description}</p> : null}
      </div>
      {actions ? <div className="flex flex-wrap gap-2">{actions}</div> : null}
    </div>
  );
}

/** A white box. Use it for forms, summaries and groups of facts. */
export function Card({ children, className }: { children: ReactNode; className?: string }) {
  return (
    <div
      className={cn(
        "rounded-card border border-border bg-surface p-4 shadow-card sm:p-6",
        className,
      )}
    >
      {children}
    </div>
  );
}
