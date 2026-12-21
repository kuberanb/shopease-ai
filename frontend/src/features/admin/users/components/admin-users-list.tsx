"use client";

import { useState } from "react";
import { toast } from "sonner";
import { Badge } from "@/components/ui/badge";
import { Button } from "@/components/ui/button";
import { ConfirmDialog } from "@/components/ui/confirm-dialog";
import { EmptyState } from "@/components/ui/empty-state";
import { ErrorState } from "@/components/ui/error-state";
import { SelectField, TextField } from "@/components/ui/field";
import { PageHeader } from "@/components/ui/page-header";
import { Pagination } from "@/components/ui/pagination";
import { ResponsiveTable, type Column } from "@/components/ui/responsive-table";
import { Skeleton } from "@/components/ui/skeleton";
import {
  useUpdateAdminUserMutation,
  useGetAdminUsersQuery,
  type AdminUserFilters,
} from "@/features/admin/users/api";
import { useSession } from "@/features/auth/hooks/use-session";
import { formatDate } from "@/lib/dates";
import { readPage, useUrlParams } from "@/lib/use-url-params";
import type { ApiError } from "@/types/api";
import type { AdminUser } from "@/types/user";

const PAGE_SIZE = 20;

type Change = {
  user: AdminUser;
  patch: { role?: "user" | "admin"; is_active?: boolean };
  text: string;
  label: string;
};

function readFilters(params: { get(name: string): string | null }): AdminUserFilters {
  const filters: AdminUserFilters = { page: readPage(params), page_size: PAGE_SIZE };
  const email = params.get("email")?.trim().slice(0, 254);
  if (email) filters.email = email;
  const role = params.get("role");
  if (role === "user" || role === "admin") filters.role = role;
  const active = params.get("is_active");
  if (active === "true" || active === "false") filters.is_active = active === "true";
  return filters;
}

export function AdminUsersList() {
  const session = useSession();
  const ownId = session.status === "loggedIn" ? session.user.id : null;
  const { params, update } = useUrlParams();
  const filters = readFilters(params);
  const { data, error, isFetching, refetch } = useGetAdminUsersQuery(filters);
  const [updateUser, { isLoading }] = useUpdateAdminUserMutation();
  const [change, setChange] = useState<Change | null>(null);
  const [email, setEmail] = useState(params.get("email") ?? "");

  async function apply() {
    if (!change) return;
    try {
      await updateUser({ id: change.user.id, patch: change.patch }).unwrap();
      toast.success("User changed");
    } catch (caught) {
      toast.error("Could not change the user", { description: (caught as ApiError).message });
    }
    setChange(null);
  }

  const columns: Column<AdminUser>[] = [
    {
      header: "User",
      cell: (user) => (
        <div className="min-w-0 text-left">
          <p className="font-medium">{user.full_name}</p>
          <p className="break-all text-foreground-muted">{user.email}</p>
        </div>
      ),
    },
    {
      header: "Role",
      cell: (user) => (
        <Badge tone={user.role === "admin" ? "primary" : "neutral"}>
          {user.role === "admin" ? "Admin" : "Customer"}
        </Badge>
      ),
    },
    {
      header: "Status",
      cell: (user) =>
        user.is_active ? (
          <Badge tone="success">Active</Badge>
        ) : (
          <Badge tone="danger">Deactivated</Badge>
        ),
    },
    { header: "Joined", cell: (user) => formatDate(user.created_at) },
    {
      header: "Actions",
      className: "text-right",
      cell: (user) => {
        // Nobody can demote or deactivate themselves, so the buttons are not offered.
        if (user.id === ownId)
          return <span className="text-sm text-foreground-muted">This is you</span>;
        const makeAdmin = user.role === "user";
        return (
          <div className="flex flex-wrap justify-end gap-2">
            <Button
              variant="secondary"
              size="sm"
              onClick={() =>
                setChange({
                  user,
                  patch: { role: makeAdmin ? "admin" : "user" },
                  text: makeAdmin
                    ? `${user.email} will be able to manage the whole store.`
                    : `${user.email} will lose access to the admin area.`,
                  label: makeAdmin ? "Make admin" : "Make customer",
                })
              }
            >
              {makeAdmin ? "Make admin" : "Make customer"}
            </Button>
            <Button
              variant={user.is_active ? "danger" : "secondary"}
              size="sm"
              onClick={() =>
                setChange({
                  user,
                  patch: { is_active: !user.is_active },
                  text: user.is_active
                    ? `${user.email} will be logged out and cannot log in again.`
                    : `${user.email} will be able to log in again.`,
                  label: user.is_active ? "Deactivate" : "Activate",
                })
              }
            >
              {user.is_active ? "Deactivate" : "Activate"}
            </Button>
          </div>
        );
      },
    },
  ];

  return (
    <>
      <PageHeader title="Users" />
      <form
        className="mb-4 flex flex-wrap items-end gap-3"
        onSubmit={(event) => {
          event.preventDefault();
          update({ email: email.trim() });
        }}
      >
        <TextField
          label="Exact email"
          type="email"
          className="min-w-0 flex-1 basis-60"
          value={email}
          maxLength={254}
          onChange={(event) => setEmail(event.target.value)}
        />
        <Button type="submit" variant="secondary">
          Find
        </Button>
        <SelectField
          label="Role"
          className="w-full sm:w-40"
          value={filters.role ?? ""}
          onChange={(event) => update({ role: event.target.value })}
        >
          <option value="">All</option>
          <option value="user">Customer</option>
          <option value="admin">Admin</option>
        </SelectField>
        <SelectField
          label="Status"
          className="w-full sm:w-40"
          value={params.get("is_active") ?? ""}
          onChange={(event) => update({ is_active: event.target.value })}
        >
          <option value="">All</option>
          <option value="true">Active</option>
          <option value="false">Deactivated</option>
        </SelectField>
      </form>

      {error ? (
        <ErrorState error={error as ApiError} onRetry={() => void refetch()} />
      ) : !data ? (
        <Skeleton className="h-64" />
      ) : data.items.length === 0 ? (
        <EmptyState
          title="No users found"
          description="The email must be exact. Change the filters to see more."
        />
      ) : (
        <div className={isFetching ? "opacity-60 transition-opacity" : "transition-opacity"}>
          <p className="mb-2 text-sm text-foreground-muted">{data.total} users</p>
          <ResponsiveTable
            columns={columns}
            rows={data.items}
            rowKey={(user) => user.id}
            caption="Users"
          />
          <Pagination
            page={data.page}
            pageSize={data.page_size}
            total={data.total}
            onPageChange={(page) => update({ page: String(page) })}
          />
        </div>
      )}

      <ConfirmDialog
        open={change !== null}
        onOpenChange={(open) => !open && setChange(null)}
        title={change?.label ?? ""}
        description={change?.text ?? ""}
        confirmLabel={change?.label ?? "Confirm"}
        danger={change?.patch.is_active === false}
        loading={isLoading}
        onConfirm={() => void apply()}
      />
    </>
  );
}
