import type { Metadata } from "next";
import { PageHeader } from "@/components/ui/page-header";
import { AddressManager } from "@/features/addresses/components/address-manager";

export const metadata: Metadata = { title: "My addresses", robots: { index: false } };

export default function AddressesPage() {
  return (
    <>
      <PageHeader title="My addresses" description="Where we deliver your orders." />
      <AddressManager />
    </>
  );
}
