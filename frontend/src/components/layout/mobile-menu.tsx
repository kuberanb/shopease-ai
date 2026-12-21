"use client";

import { LogOut, Menu } from "lucide-react";
import Link from "next/link";
import { useState, type ReactNode } from "react";
import { Button, buttonStyles } from "@/components/ui/button";
import { Drawer } from "@/components/ui/drawer";
import { useLogout } from "@/features/auth/hooks/use-logout";
import { useSession } from "@/features/auth/hooks/use-session";
import { accountLinks } from "@/features/auth/nav-links";

const linkClass = "flex min-h-11 items-center rounded-control px-3 hover:bg-muted";

/** The menu for phones and tablets. `categories` is a server-rendered list from the header. */
export function MobileMenu({ categories }: { categories: ReactNode }) {
  const [open, setOpen] = useState(false);
  const session = useSession();
  const { logout } = useLogout();
  const close = () => setOpen(false);

  return (
    <>
      <Button
        variant="ghost"
        size="icon"
        className="lg:hidden"
        aria-label="Open menu"
        onClick={() => setOpen(true)}
      >
        <Menu className="size-6" aria-hidden="true" />
      </Button>

      <Drawer open={open} onOpenChange={setOpen} title="Menu">
        <nav
          className="space-y-6"
          onClick={(event) => {
            // Close after following a link, but not when pressing something else.
            if ((event.target as HTMLElement).closest("a")) close();
          }}
        >
          <section aria-label="Categories">
            <h2 className="px-3 pb-1 text-xs font-medium text-foreground-muted uppercase">Shop</h2>
            <Link href="/products" className={linkClass}>
              All products
            </Link>
            {categories}
          </section>

          <section aria-label="Account">
            <h2 className="px-3 pb-1 text-xs font-medium text-foreground-muted uppercase">
              Account
            </h2>
            {session.status === "loggedIn" ? (
              <>
                {accountLinks(session.user.role).map((link) => (
                  <Link key={link.href} href={link.href} className={linkClass}>
                    {link.label}
                  </Link>
                ))}
                <button
                  type="button"
                  className={`${linkClass} w-full gap-2 text-left`}
                  onClick={() => {
                    close();
                    void logout();
                  }}
                >
                  <LogOut className="size-4" aria-hidden="true" />
                  Log out
                </button>
              </>
            ) : session.status === "checking" ? null : (
              <div className="flex gap-2 px-3 pt-1">
                <Link
                  href="/login"
                  className={buttonStyles({ variant: "secondary", className: "flex-1" })}
                >
                  Log in
                </Link>
                <Link href="/register" className={buttonStyles({ className: "flex-1" })}>
                  Sign up
                </Link>
              </div>
            )}
          </section>
        </nav>
      </Drawer>
    </>
  );
}
