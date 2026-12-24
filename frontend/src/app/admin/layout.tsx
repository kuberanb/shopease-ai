import Link from "next/link";
import type { ReactNode } from "react";
import { Suspense } from "react";
import { Logo } from "@/components/layout/header";
import { SectionNav, type SectionLink } from "@/components/layout/section-nav";
import { buttonStyles } from "@/components/ui/button";
import { RequireAdmin } from "@/features/auth/components/route-guards";
import { AdminLogout } from "@/features/admin/components/admin-logout";

const links: SectionLink[] = [
  { label: "Dashboard", href: "/admin", exact: true },
  { label: "Products", href: "/admin/products" },
  { label: "Categories", href: "/admin/categories" },
  { label: "Orders", href: "/admin/orders" },
  { label: "Users", href: "/admin/users" },
  { label: "Documents", href: "/admin/documents" },
];

/**
 * The admin area. The ONE guard of all its pages is here, so a new admin page can never be
 * left open by mistake. (The API checks the role again on every request.)
 * It has no shop header and no support chat.
 */
export default function AdminLayout({ children }: { children: ReactNode }) {
  return (
    <div className="min-h-dvh">
      <header className="border-b border-border bg-surface">
        <div className="mx-auto flex h-16 max-w-7xl items-center gap-3 px-4 sm:px-6 lg:px-8">
          <Logo />
          <span className="rounded-control bg-primary-soft px-2 py-0.5 text-xs font-medium text-primary-hover">
            Admin
          </span>
          <div className="ml-auto flex items-center gap-1">
            <Link href="/" className={buttonStyles({ variant: "ghost", size: "sm" })}>
              View store
            </Link>
            <AdminLogout />
          </div>
        </div>
      </header>
      <div className="mx-auto max-w-7xl gap-8 px-4 py-6 sm:px-6 lg:grid lg:grid-cols-[14rem_1fr] lg:px-8">
        <div className="mb-6 lg:mb-0">
          <Suspense fallback={<div className="h-11" />}>
            <SectionNav links={links} label="Admin" />
          </Suspense>
        </div>
        <main className="min-w-0">
          <RequireAdmin>{children}</RequireAdmin>
        </main>
      </div>
    </div>
  );
}
