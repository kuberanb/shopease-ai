"use client";

import Link from "next/link";
import { usePathname } from "next/navigation";
import { cn } from "@/lib/cn";

export type SectionLink = { label: string; href: string; exact?: boolean };

/**
 * The side menu of the account and of the admin area. On a phone it becomes a row of tabs
 * that scrolls sideways. It uses usePathname(), so place it inside <Suspense>.
 */
export function SectionNav({ links, label }: { links: SectionLink[]; label: string }) {
  const pathname = usePathname();
  return (
    <nav aria-label={label} className="flex gap-1 overflow-x-auto lg:flex-col lg:overflow-visible">
      {links.map((link) => {
        const active = link.exact ? pathname === link.href : pathname.startsWith(link.href);
        return (
          <Link
            key={link.href}
            href={link.href}
            aria-current={active ? "page" : undefined}
            className={cn(
              "flex min-h-11 shrink-0 items-center rounded-control px-3 text-sm font-medium",
              active
                ? "bg-primary-soft text-primary-hover"
                : "text-foreground-muted hover:bg-muted hover:text-foreground",
            )}
          >
            {link.label}
          </Link>
        );
      })}
    </nav>
  );
}
