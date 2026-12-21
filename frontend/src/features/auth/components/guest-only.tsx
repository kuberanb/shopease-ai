"use client";

import { useRouter, useSearchParams } from "next/navigation";
import { useEffect, type ReactNode } from "react";
import { PageSkeleton } from "@/components/ui/skeleton";
import { useSession } from "@/features/auth/hooks/use-session";
import { safePath } from "@/lib/safe-path";

/**
 * For the login and register pages. Once somebody is logged in (also right after they
 * submitted the form), it sends them on: to `next`, or home, or to /admin for an admin.
 * This is the one place that decides where to go after a login.
 */
export function GuestOnly({ children }: { children: ReactNode }) {
  const session = useSession();
  const router = useRouter();
  const nextParam = useSearchParams().get("next");
  const target = session.status === "loggedIn" ? session.user.role : null;

  useEffect(() => {
    if (target === null) return;
    const next = safePath(nextParam, "");
    router.replace(next || (target === "admin" ? "/admin" : "/"));
  }, [target, nextParam, router]);

  if (session.status === "loggedIn") return <PageSkeleton />;
  return children; // while "checking", the form is shown, so the page paints at once
}
