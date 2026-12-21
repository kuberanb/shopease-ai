import type { ReactNode } from "react";
import { Suspense } from "react";
import { SectionNav, type SectionLink } from "@/components/layout/section-nav";
import { RequireUser } from "@/features/auth/components/route-guards";

const links: SectionLink[] = [
  { label: "Profile", href: "/account", exact: true },
  { label: "Orders", href: "/account/orders" },
  { label: "Addresses", href: "/account/addresses" },
  { label: "Security", href: "/account/security" },
];

/** Every page of the account needs a login. The guard is here, once. */
export default function AccountLayout({ children }: { children: ReactNode }) {
  return (
    <div className="gap-8 lg:grid lg:grid-cols-[14rem_1fr]">
      <div className="mb-6 lg:mb-0">
        <Suspense fallback={<div className="h-11" />}>
          <SectionNav links={links} label="Account" />
        </Suspense>
      </div>
      <div className="min-w-0">
        <RequireUser>{children}</RequireUser>
      </div>
    </div>
  );
}
