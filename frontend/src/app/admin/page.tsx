import type { Metadata } from "next";
import { PageHeader } from "@/components/ui/page-header";
import { Dashboard } from "@/features/admin/dashboard/dashboard";

export const metadata: Metadata = { title: "Admin dashboard", robots: { index: false } };

export default function AdminDashboardPage() {
  return (
    <>
      <PageHeader title="Dashboard" description="How the shop is doing right now." />
      <Dashboard />
    </>
  );
}
