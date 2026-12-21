import Link from "next/link";
import { Suspense } from "react";
import { AccountMenu } from "@/components/layout/account-menu";
import { CartLink } from "@/components/layout/cart-link";
import { CategoryLinks } from "@/components/layout/category-links";
import { Container } from "@/components/layout/container";
import { MobileMenu } from "@/components/layout/mobile-menu";
import { SearchForm } from "@/components/layout/search-form";

export function Logo({ className }: { className?: string }) {
  return (
    <Link href="/" className={`text-xl font-bold tracking-tight text-primary ${className ?? ""}`}>
      ShopEase
    </Link>
  );
}

/**
 * The top of every store page. Phone: menu button, logo, cart, account, search below.
 * Desktop: logo, search, cart, account, and the category links in a second row.
 */
export function Header() {
  return (
    <header className="sticky top-0 z-40 border-b border-border bg-surface">
      <Container>
        <div className="flex h-16 items-center gap-2 sm:gap-4">
          <Suspense fallback={null}>
            <MobileMenu
              categories={
                <Suspense fallback={null}>
                  <CategoryLinks variant="mobile" />
                </Suspense>
              }
            />
          </Suspense>
          <Logo />
          <div className="mx-4 hidden max-w-xl flex-1 md:block">
            <SearchForm />
          </div>
          <div className="ml-auto flex items-center gap-1">
            <CartLink />
            <AccountMenu />
          </div>
        </div>
        <div className="pb-3 md:hidden">
          <SearchForm />
        </div>
        <nav aria-label="Categories" className="hidden border-t border-border lg:block">
          <Suspense fallback={<div className="h-12" />}>
            <CategoryLinks variant="desktop" />
          </Suspense>
        </nav>
      </Container>
    </header>
  );
}
