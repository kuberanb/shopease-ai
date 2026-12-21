import { Alert } from "@/components/ui/alert";
import { Button } from "@/components/ui/button";
import type { ApiError } from "@/types/api";

/** The error state of a list or page: the API's message and a "Try again" button. */
export function ErrorState({
  error,
  onRetry,
  isRetrying = false,
}: {
  error?: ApiError | null;
  onRetry?: () => void;
  isRetrying?: boolean;
}) {
  return (
    <div className="space-y-3">
      <Alert tone="danger" title="Something went wrong">
        {error?.message ?? "Please try again."}
        {error?.requestId ? (
          <span className="mt-1 block text-xs">Reference: {error.requestId}</span>
        ) : null}
      </Alert>
      {onRetry ? (
        <Button variant="secondary" onClick={onRetry} loading={isRetrying}>
          Try again
        </Button>
      ) : null}
    </div>
  );
}
