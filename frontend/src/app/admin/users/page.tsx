import type { Metadata } from "next";
import { Suspense } from "react";
import { Skeleton } from "@/components/ui/skeleton";
import { AdminUsersList } from "@/features/admin/users/components/admin-users-list";

export const metadata: Metadata = { title: "Users", robots: { index: false } };

export default function AdminUsersPage() {
  return (
    <Suspense fallback={<Skeleton className="h-64" />}>
      <AdminUsersList />
    </Suspense>
  );
}
