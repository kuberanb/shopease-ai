"use client";

import { Container } from "@/components/layout/container";
import { Alert } from "@/components/ui/alert";
import { Button } from "@/components/ui/button";

/** Shown when something crashes while a page is drawn. The details never reach the visitor. */
export default function ErrorPage({
  error,
  reset,
}: {
  error: Error & { digest?: string };
  reset: () => void;
}) {
  return (
    <Container className="py-16">
      <div className="mx-auto max-w-md space-y-4 text-center">
        <h1 className="text-2xl font-bold">Something went wrong</h1>
        <Alert tone="danger">
          We could not show this page. Please try again in a moment.
          {error.digest ? (
            <span className="mt-1 block text-xs">Reference: {error.digest}</span>
          ) : null}
        </Alert>
        <Button onClick={reset}>Try again</Button>
      </div>
    </Container>
  );
}
