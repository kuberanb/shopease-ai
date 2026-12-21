"use client";

import { LogOut } from "lucide-react";
import { Button } from "@/components/ui/button";
import { useLogout } from "@/features/auth/hooks/use-logout";
import { useSession } from "@/features/auth/hooks/use-session";

export function AdminLogout() {
  const session = useSession();
  const { logout, isLoggingOut } = useLogout();
  if (session.status !== "loggedIn") return null;
  return (
    <Button variant="ghost" size="sm" loading={isLoggingOut} onClick={() => void logout()}>
      <LogOut className="size-4" aria-hidden="true" />
      <span className="hidden sm:inline">Log out</span>
      <span className="sr-only sm:hidden">Log out</span>
    </Button>
  );
}
