import { Loader2 } from "lucide-react";

/** Covers the whole screen while something important finishes, such as placing an order. */
export function LoadingOverlay({ title, description }: { title: string; description?: string }) {
  return (
    <div
      role="status"
      className="fixed inset-0 z-50 flex flex-col items-center justify-center gap-3 bg-background p-6 text-center"
    >
      <Loader2 className="size-10 animate-spin text-primary" aria-hidden="true" />
      <p className="text-lg font-semibold">{title}</p>
      {description ? <p className="text-sm text-foreground-muted">{description}</p> : null}
    </div>
  );
}
