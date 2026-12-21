"use client";

import { Toaster as Sonner } from "sonner";

/** Short messages such as "Added to cart". Colors come from the theme. */
export function Toaster() {
  return (
    <Sonner
      position="top-center"
      toastOptions={{
        classNames: {
          toast:
            "!rounded-control !border !border-border !bg-surface !text-foreground !shadow-popover",
          description: "!text-foreground-muted",
        },
      }}
    />
  );
}
