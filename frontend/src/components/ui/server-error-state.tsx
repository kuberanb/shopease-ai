"use client";

import { useRouter } from "next/navigation";
import { useTransition } from "react";
import { ErrorState } from "@/components/ui/error-state";

/**
 * The error state for data that the Next.js server loads (home, categories, products).
 * "Try again" asks the server to draw the page again. A failed request is never cached,
 * so this really calls the API again.
 */
export function ServerErrorState() {
  const router = useRouter();
  const [isRetrying, startTransition] = useTransition();
  return (
    <ErrorState isRetrying={isRetrying} onRetry={() => startTransition(() => router.refresh())} />
  );
}
