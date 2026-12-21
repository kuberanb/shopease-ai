"use client";

import { zodResolver } from "@hookform/resolvers/zod";
import { useState } from "react";
import { useForm } from "react-hook-form";
import { toast } from "sonner";
import { Alert } from "@/components/ui/alert";
import { Button } from "@/components/ui/button";
import { ConfirmDialog } from "@/components/ui/confirm-dialog";
import { Card } from "@/components/ui/page-header";
import { PasswordField } from "@/components/ui/password-field";
import { useChangePasswordMutation } from "@/features/auth/api";
import { useLogout } from "@/features/auth/hooks/use-logout";
import { passwordSchema, type PasswordValues } from "@/features/profile/schemas";
import { applyApiErrors, waitMessage } from "@/lib/forms";
import type { ApiError } from "@/types/api";

export function SecuritySettings() {
  return (
    <div className="space-y-6">
      <ChangePasswordForm />
      <LogoutEverywhere />
    </div>
  );
}

function ChangePasswordForm() {
  const [changePassword] = useChangePasswordMutation();
  const [formError, setFormError] = useState<string | null>(null);
  const {
    register,
    handleSubmit,
    setError,
    reset,
    formState: { errors, isSubmitting },
  } = useForm<PasswordValues>({ resolver: zodResolver(passwordSchema) });

  async function onSubmit(values: PasswordValues) {
    setFormError(null);
    try {
      await changePassword({
        current_password: values.current_password,
        new_password: values.new_password,
      }).unwrap();
      // This device stays logged in. The API ended the other devices.
      toast.success("Password changed", { description: "Your other devices were logged out." });
      reset();
    } catch (caught) {
      const error = caught as ApiError;
      setFormError(
        error.status === 429
          ? waitMessage(error)
          : applyApiErrors(error, setError, ["current_password", "new_password"]),
      );
    }
  }

  return (
    <Card>
      <h2 className="mb-4 text-lg font-semibold">Change password</h2>
      <form
        onSubmit={handleSubmit(onSubmit)}
        method="post"
        noValidate
        className="max-w-md space-y-4"
      >
        {formError ? <Alert tone="danger">{formError}</Alert> : null}
        <PasswordField
          label="Current password"
          autoComplete="current-password"
          error={errors.current_password?.message}
          {...register("current_password")}
        />
        <PasswordField
          label="New password"
          autoComplete="new-password"
          hint="Other devices will be logged out."
          error={errors.new_password?.message}
          {...register("new_password")}
        />
        <PasswordField
          label="New password again"
          autoComplete="new-password"
          error={errors.confirm?.message}
          {...register("confirm")}
        />
        <Button type="submit" loading={isSubmitting}>
          Change password
        </Button>
      </form>
    </Card>
  );
}

function LogoutEverywhere() {
  const { logoutEverywhere, isLoggingOut } = useLogout();
  const [confirming, setConfirming] = useState(false);

  return (
    <Card className="space-y-3">
      <h2 className="text-lg font-semibold">Log out on all devices</h2>
      <p className="text-sm text-foreground-muted">
        Lost a phone or used a shared computer? This ends every login of your account, including
        this one.
      </p>
      <Button variant="secondary" onClick={() => setConfirming(true)}>
        Log out everywhere
      </Button>
      <ConfirmDialog
        open={confirming}
        onOpenChange={setConfirming}
        title="Log out on all devices?"
        description="You will need to log in again everywhere, also here."
        confirmLabel="Log out everywhere"
        danger
        loading={isLoggingOut}
        onConfirm={() => void logoutEverywhere()}
      />
    </Card>
  );
}
