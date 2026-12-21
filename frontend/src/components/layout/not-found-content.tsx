import Link from "next/link";
import { buttonStyles } from "@/components/ui/button";

/** The "page not found" text. Used by not-found.tsx and by the admin guard for customers. */
export function NotFoundContent() {
  return (
    <div className="mx-auto max-w-md py-16 text-center">
      <p className="text-sm font-medium text-primary">404</p>
      <h1 className="mt-2 text-2xl font-bold">Page not found</h1>
      <p className="mt-2 text-foreground-muted">
        The page you are looking for does not exist or has moved.
      </p>
      <Link href="/" className={buttonStyles({ className: "mt-6" })}>
        Back to the shop
      </Link>
    </div>
  );
}
