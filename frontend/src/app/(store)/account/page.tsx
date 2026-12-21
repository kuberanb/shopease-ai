import type { Metadata } from "next";
import { PageHeader } from "@/components/ui/page-header";
import { AccountProfile } from "@/features/profile/components/account-profile";

export const metadata: Metadata = { title: "My account", robots: { index: false } };

export default function AccountPage() {
  return (
    <>
      <PageHeader title="My account" description="Your name and phone number." />
      <AccountProfile />
    </>
  );
}
