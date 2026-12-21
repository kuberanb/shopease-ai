import type { Metadata } from "next";
import { PageHeader } from "@/components/ui/page-header";
import { AccountSecurity } from "@/features/profile/components/account-profile";

export const metadata: Metadata = { title: "Security", robots: { index: false } };

export default function SecurityPage() {
  return (
    <>
      <PageHeader title="Security" description="Your password and your logins." />
      <AccountSecurity />
    </>
  );
}
