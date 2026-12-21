import Link from "next/link";
import { Container } from "@/components/layout/container";

export function Footer() {
  return (
    <footer className="mt-16 border-t border-border bg-surface">
      <Container className="flex flex-col gap-6 py-8 sm:flex-row sm:items-center sm:justify-between">
        <div>
          <p className="font-bold text-primary">ShopEase</p>
          <p className="mt-1 text-sm text-foreground-muted">
            Everyday things, delivered to your door.
          </p>
        </div>
        <nav aria-label="Footer" className="flex flex-wrap gap-x-6 gap-y-2 text-sm">
          <Link href="/products" className="py-2 text-foreground-muted hover:text-foreground">
            All products
          </Link>
          <Link href="/account/orders" className="py-2 text-foreground-muted hover:text-foreground">
            My orders
          </Link>
          <Link href="/account" className="py-2 text-foreground-muted hover:text-foreground">
            My account
          </Link>
        </nav>
      </Container>
    </footer>
  );
}
