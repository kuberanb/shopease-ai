"use client";

import { useRouter } from "next/navigation";
import { useEffect, type ReactNode } from "react";
import { ErrorState } from "@/components/ui/error-state";
import { PageSkeleton } from "@/components/ui/skeleton";
import { NotFoundContent } from "@/components/layout/not-found-content";
import { useSession } from "@/features/auth/hooks/use-session";

/**
 * Guards are only for convenience: they save people from pages they cannot use.
 * THE API IS THE REAL PROTECTION. It checks the login and the role on every request,
 * so a guard that is bypassed shows an empty page at most, never somebody else's data.
 */

/** Sends a guest to the login page, and brings them back afterwards. */
function useLoginRedirect(isGuest: boolean): void {
  const router = useRouter();
  useEffect(() => {
    if (!isGuest) return;
    // Read from the browser here: usePathname() would stop the page from being prerendered.
    const next = `${window.location.pathname}${window.location.search}`;
    router.replace(`/login?next=${encodeURIComponent(next)}`);
  }, [isGuest, router]);
}

/** For pages of customers: cart, checkout and the account. Admins may use them too. */
export function RequireUser({
  children,
  fallback = <PageSkeleton />,
}: {
  children: ReactNode;
  fallback?: ReactNode;
}) {
  const session = useSession();
  useLoginRedirect(session.status === "guest");

  if (session.status === "loggedIn") return children;
  if (session.status === "unavailable") {
    return <ErrorState error={session.error} onRetry={session.retry} />;
  }
  // "checking" must never redirect: a reload would otherwise send everybody to the login page.
  return fallback;
}

/** For the whole /admin area. A customer sees "not found", as if the page did not exist. */
export function RequireAdmin({ children }: { children: ReactNode }) {
  const session = useSession();
  useLoginRedirect(session.status === "guest");

  if (session.status === "loggedIn") {
    return session.isAdmin ? children : <NotFoundContent />;
  }
  if (session.status === "unavailable") {
    return <ErrorState error={session.error} onRetry={session.retry} />;
  }
  return <PageSkeleton />;
}
