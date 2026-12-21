"use client";

import { zodResolver } from "@hookform/resolvers/zod";
import { useState } from "react";
import { useForm } from "react-hook-form";
import { toast } from "sonner";
import { Alert } from "@/components/ui/alert";
import { Button } from "@/components/ui/button";
import { TextField } from "@/components/ui/field";
import { Card } from "@/components/ui/page-header";
import { useUpdateProfileMutation } from "@/features/auth/api";
import { profileSchema, type ProfileValues } from "@/features/profile/schemas";
import { applyApiErrors } from "@/lib/forms";
import type { ApiError } from "@/types/api";
import type { User } from "@/types/user";

export function ProfileForm({ user }: { user: User }) {
  const [updateProfile] = useUpdateProfileMutation();
  const [formError, setFormError] = useState<string | null>(null);
  const {
    register,
    handleSubmit,
    setError,
    formState: { errors, isSubmitting, isDirty },
  } = useForm<ProfileValues>({
    resolver: zodResolver(profileSchema),
    defaultValues: { full_name: user.full_name, phone: user.phone ?? "" },
  });

  async function onSubmit(values: ProfileValues) {
    setFormError(null);
    // PATCH: a field that is left out stays as it is, and null removes it. Send only changes.
    const patch: { full_name?: string; phone?: string | null } = {};
    if (values.full_name !== user.full_name) patch.full_name = values.full_name;
    if (values.phone !== (user.phone ?? ""))
      patch.phone = values.phone === "" ? null : values.phone;
    try {
      await updateProfile(patch).unwrap();
      toast.success("Profile saved");
    } catch (caught) {
      setFormError(applyApiErrors(caught as ApiError, setError, ["full_name", "phone"]));
    }
  }

  return (
    <Card>
      <form
        onSubmit={handleSubmit(onSubmit)}
        method="post"
        noValidate
        className="max-w-md space-y-4"
      >
        {formError ? <Alert tone="danger">{formError}</Alert> : null}
        <TextField
          label="Email"
          value={user.email}
          readOnly
          disabled
          hint="Your email cannot be changed."
        />
        <TextField
          label="Full name"
          autoComplete="name"
          error={errors.full_name?.message}
          {...register("full_name")}
        />
        <TextField
          label="Phone (optional)"
          type="tel"
          autoComplete="tel"
          error={errors.phone?.message}
          {...register("phone")}
        />
        <Button type="submit" loading={isSubmitting} disabled={!isDirty}>
          Save changes
        </Button>
      </form>
    </Card>
  );
}
