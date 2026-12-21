"use client";

import { zodResolver } from "@hookform/resolvers/zod";
import { Pencil, Plus } from "lucide-react";
import { useState } from "react";
import { useForm } from "react-hook-form";
import { toast } from "sonner";
import { z } from "zod";
import { Alert } from "@/components/ui/alert";
import { Badge } from "@/components/ui/badge";
import { Button } from "@/components/ui/button";
import { Dialog } from "@/components/ui/dialog";
import { EmptyState } from "@/components/ui/empty-state";
import { ErrorState } from "@/components/ui/error-state";
import { CheckboxField, TextField } from "@/components/ui/field";
import { PageHeader } from "@/components/ui/page-header";
import { ResponsiveTable, type Column } from "@/components/ui/responsive-table";
import { Skeleton } from "@/components/ui/skeleton";
import {
  useCreateCategoryMutation,
  useGetAdminCategoriesQuery,
  useUpdateCategoryMutation,
  type CategoryInput,
} from "@/features/admin/categories/api";
import { applyApiErrors } from "@/lib/forms";
import { name, slug, slugify } from "@/lib/validation";
import type { ApiError } from "@/types/api";
import type { AdminCategory } from "@/types/catalog";

const schema = z.object({ name: name("a category name"), slug, is_active: z.boolean() });
type Values = z.infer<typeof schema>;

/** The list of categories, and one dialog for both creating and changing. */
export function CategoriesManager() {
  const { data, error, refetch } = useGetAdminCategoriesQuery();
  const [updateCategory] = useUpdateCategoryMutation();
  // `null` = closed, "new" = creating, a category = changing it.
  const [editing, setEditing] = useState<AdminCategory | "new" | null>(null);
  const [togglingId, setTogglingId] = useState<string | null>(null);

  async function toggle(category: AdminCategory) {
    setTogglingId(category.id);
    try {
      await updateCategory({ id: category.id, patch: { is_active: !category.is_active } }).unwrap();
      toast.success(category.is_active ? "Category hidden" : "Category shown");
    } catch (caught) {
      toast.error("Could not change the category", { description: (caught as ApiError).message });
    }
    setTogglingId(null);
  }

  const columns: Column<AdminCategory>[] = [
    { header: "Name", cell: (category) => <span className="font-medium">{category.name}</span> },
    { header: "Slug", cell: (category) => category.slug },
    {
      header: "Status",
      cell: (category) =>
        category.is_active ? (
          <Badge tone="success">Active</Badge>
        ) : (
          <Badge tone="neutral">Hidden</Badge>
        ),
    },
    {
      header: "Actions",
      className: "text-right",
      cell: (category) => (
        <div className="flex justify-end gap-2">
          <Button variant="secondary" size="sm" onClick={() => setEditing(category)}>
            <Pencil className="size-4" aria-hidden="true" />
            Edit
          </Button>
          <Button
            variant="ghost"
            size="sm"
            loading={togglingId === category.id}
            onClick={() => void toggle(category)}
          >
            {category.is_active ? "Hide" : "Show"}
          </Button>
        </div>
      ),
    },
  ];

  return (
    <>
      <PageHeader
        title="Categories"
        description="A hidden category and its products disappear from the shop."
        actions={
          <Button onClick={() => setEditing("new")}>
            <Plus className="size-4" aria-hidden="true" />
            New category
          </Button>
        }
      />
      {error ? (
        <ErrorState error={error as ApiError} onRetry={() => void refetch()} />
      ) : !data ? (
        <Skeleton className="h-48" />
      ) : data.items.length === 0 ? (
        <EmptyState
          title="No categories yet"
          description="Add the first one, then add products to it."
        />
      ) : (
        <ResponsiveTable
          columns={columns}
          rows={data.items}
          rowKey={(category) => category.id}
          caption="Categories"
        />
      )}

      {/* `key` gives the form fresh values each time the dialog is opened for another category. */}
      <Dialog
        open={editing !== null}
        onOpenChange={(open) => !open && setEditing(null)}
        title={editing === "new" ? "New category" : "Change category"}
      >
        {editing !== null ? (
          <CategoryForm
            key={editing === "new" ? "new" : editing.id}
            category={editing === "new" ? undefined : editing}
            onDone={() => setEditing(null)}
          />
        ) : null}
      </Dialog>
    </>
  );
}

function CategoryForm({ category, onDone }: { category?: AdminCategory; onDone: () => void }) {
  const [createCategory] = useCreateCategoryMutation();
  const [updateCategory] = useUpdateCategoryMutation();
  const [formError, setFormError] = useState<string | null>(null);
  const [slugTouched, setSlugTouched] = useState(Boolean(category));
  const {
    register,
    handleSubmit,
    setError,
    setValue,
    formState: { errors, isSubmitting, dirtyFields },
  } = useForm<Values>({
    resolver: zodResolver(schema),
    defaultValues: {
      name: category?.name ?? "",
      slug: category?.slug ?? "",
      is_active: category?.is_active ?? true,
    },
  });
  const nameField = register("name");
  const slugField = register("slug");

  async function onSubmit(values: Values) {
    setFormError(null);
    try {
      if (category) {
        const patch: Partial<CategoryInput> = {};
        if (dirtyFields.name) patch.name = values.name;
        if (dirtyFields.slug) patch.slug = values.slug;
        if (dirtyFields.is_active) patch.is_active = values.is_active;
        if (Object.keys(patch).length > 0)
          await updateCategory({ id: category.id, patch }).unwrap();
        toast.success("Category saved");
      } else {
        await createCategory(values).unwrap();
        toast.success("Category added");
      }
      onDone();
    } catch (caught) {
      setFormError(applyApiErrors(caught as ApiError, setError, ["name", "slug", "is_active"]));
    }
  }

  return (
    <form onSubmit={handleSubmit(onSubmit)} method="post" noValidate className="space-y-4">
      {formError ? <Alert tone="danger">{formError}</Alert> : null}
      <TextField
        label="Name"
        error={errors.name?.message}
        {...nameField}
        onChange={(event) => {
          void nameField.onChange(event);
          if (!slugTouched) setValue("slug", slugify(event.target.value));
        }}
      />
      <TextField
        label="Slug"
        hint="The name in the web address."
        error={errors.slug?.message}
        {...slugField}
        onChange={(event) => {
          setSlugTouched(true);
          void slugField.onChange(event);
        }}
      />
      <CheckboxField label="Show in the shop" {...register("is_active")} />
      <div className="flex justify-end gap-2">
        <Button variant="secondary" onClick={onDone}>
          Cancel
        </Button>
        <Button type="submit" loading={isSubmitting}>
          Save
        </Button>
      </div>
    </form>
  );
}
