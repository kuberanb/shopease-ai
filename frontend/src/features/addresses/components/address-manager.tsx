"use client";

import { Plus } from "lucide-react";
import { useState } from "react";
import { toast } from "sonner";
import { Badge } from "@/components/ui/badge";
import { Button } from "@/components/ui/button";
import { ConfirmDialog } from "@/components/ui/confirm-dialog";
import { Dialog } from "@/components/ui/dialog";
import { EmptyState } from "@/components/ui/empty-state";
import { ErrorState } from "@/components/ui/error-state";
import { Skeleton } from "@/components/ui/skeleton";
import {
  useCreateAddressMutation,
  useDeleteAddressMutation,
  useGetAddressesQuery,
  useUpdateAddressMutation,
} from "@/features/addresses/api";
import { AddressForm } from "@/features/addresses/components/address-form";
import { AddressText } from "@/features/addresses/components/address-text";
import { toAddressInput, toAddressValues } from "@/features/addresses/mappers";
import type { AddressValues } from "@/features/addresses/schemas";
import type { ApiError } from "@/types/api";
import type { Address } from "@/types/address";

/** The address book of the account page: list, add, change, delete. */
export function AddressManager() {
  const { data, error, refetch } = useGetAddressesQuery();
  const [createAddress] = useCreateAddressMutation();
  const [updateAddress] = useUpdateAddressMutation();
  const [deleteAddress, { isLoading: deleting }] = useDeleteAddressMutation();
  const [editing, setEditing] = useState<Address | "new" | null>(null);
  const [removing, setRemoving] = useState<Address | null>(null);

  if (error) return <ErrorState error={error as ApiError} onRetry={() => void refetch()} />;
  if (!data) return <Skeleton className="h-40" />;

  async function save(values: AddressValues) {
    const input = toAddressInput(values);
    // Throws the ApiError on failure. The form shows it. The dialog stays open.
    if (editing === "new") await createAddress(input).unwrap();
    else if (editing) await updateAddress({ id: editing.id, patch: input }).unwrap();
    toast.success(editing === "new" ? "Address added" : "Address saved");
    setEditing(null);
  }

  async function confirmDelete() {
    if (!removing) return;
    try {
      await deleteAddress(removing.id).unwrap();
      toast.success("Address deleted");
      setRemoving(null);
    } catch (caught) {
      toast.error("Could not delete the address", { description: (caught as ApiError).message });
    }
  }

  return (
    <div className="space-y-4">
      <div className="flex justify-end">
        <Button onClick={() => setEditing("new")}>
          <Plus className="size-4" aria-hidden="true" />
          Add address
        </Button>
      </div>

      {data.items.length === 0 ? (
        <EmptyState title="No addresses yet" description="Add one to speed up checkout." />
      ) : (
        <ul className="grid gap-3 sm:grid-cols-2">
          {data.items.map((address) => (
            <li
              key={address.id}
              className="flex flex-col gap-3 rounded-card border border-border bg-surface p-4 shadow-card"
            >
              {address.is_default ? <Badge tone="primary">Default</Badge> : null}
              <AddressText address={address} />
              <div className="mt-auto flex gap-2">
                <Button variant="secondary" size="sm" onClick={() => setEditing(address)}>
                  Change
                </Button>
                <Button variant="ghost" size="sm" onClick={() => setRemoving(address)}>
                  Delete
                </Button>
              </div>
            </li>
          ))}
        </ul>
      )}

      <Dialog
        open={editing !== null}
        onOpenChange={(open) => !open && setEditing(null)}
        title={editing === "new" ? "Add an address" : "Change address"}
      >
        {editing !== null ? (
          <AddressForm
            initial={editing === "new" ? undefined : toAddressValues(editing)}
            submitLabel="Save address"
            onSubmit={save}
            onCancel={() => setEditing(null)}
          />
        ) : null}
      </Dialog>

      <ConfirmDialog
        open={removing !== null}
        onOpenChange={(open) => !open && setRemoving(null)}
        title="Delete this address?"
        description="Orders you already placed keep their own copy of the address."
        confirmLabel="Delete"
        danger
        loading={deleting}
        onConfirm={() => void confirmDelete()}
      />
    </div>
  );
}
