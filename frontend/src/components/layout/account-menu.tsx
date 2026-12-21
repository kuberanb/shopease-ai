"use client";

import { ChevronDown, Loader2, LogOut, User as UserIcon } from "lucide-react";
import Link from "next/link";
import { buttonStyles } from "@/components/ui/button";
import {
  DropdownMenu,
  DropdownMenuContent,
  DropdownMenuItem,
  DropdownMenuLabel,
  DropdownMenuLinkItem,
  DropdownMenuSeparator,
  DropdownMenuTrigger,
} from "@/components/ui/dropdown-menu";
import { Skeleton } from "@/components/ui/skeleton";
import { useLogout } from "@/features/auth/hooks/use-logout";
import { useSession } from "@/features/auth/hooks/use-session";
import { accountLinks } from "@/features/auth/nav-links";

/** What the header shows for each role: see accountLinks() for the links. */
export function AccountMenu() {
  const session = useSession();
  const { logout, isLoggingOut } = useLogout();

  if (session.status === "checking") return <Skeleton className="h-11 w-24 md:h-10" />;

  if (session.status !== "loggedIn") {
    return (
      <div className="hidden items-center gap-2 sm:flex">
        <Link href="/login" className={buttonStyles({ variant: "ghost", size: "sm" })}>
          Log in
        </Link>
        <Link href="/register" className={buttonStyles({ size: "sm" })}>
          Sign up
        </Link>
      </div>
    );
  }

  return (
    <DropdownMenu>
      <DropdownMenuTrigger
        className={buttonStyles({ variant: "ghost", size: "sm", className: "max-w-48" })}
        aria-label="Account menu"
      >
        {isLoggingOut ? (
          <Loader2 className="size-5 shrink-0 animate-spin" aria-hidden="true" />
        ) : (
          <UserIcon className="size-5 shrink-0" aria-hidden="true" />
        )}
        <span className="hidden truncate lg:inline">{session.user.full_name}</span>
        <ChevronDown className="size-4 shrink-0" aria-hidden="true" />
      </DropdownMenuTrigger>
      <DropdownMenuContent>
        <DropdownMenuLabel>{session.user.email}</DropdownMenuLabel>
        {accountLinks(session.user.role).map((link) => (
          <DropdownMenuLinkItem key={link.href}>
            <Link href={link.href}>{link.label}</Link>
          </DropdownMenuLinkItem>
        ))}
        <DropdownMenuSeparator />
        <DropdownMenuItem onSelect={() => void logout()}>
          <LogOut className="size-4" aria-hidden="true" />
          {isLoggingOut ? "Logging out…" : "Log out"}
        </DropdownMenuItem>
      </DropdownMenuContent>
    </DropdownMenu>
  );
}
