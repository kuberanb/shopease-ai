"use client";

import { zodResolver } from "@hookform/resolvers/zod";
import Link from "next/link";
import { useRouter, useSearchParams } from "next/navigation";
import { useState } from "react";
import { useForm } from "react-hook-form";
import { toast } from "sonner";
import { Alert } from "@/components/ui/alert";
import { Button } from "@/components/ui/button";
import { TextField } from "@/components/ui/field";
import { PasswordField } from "@/components/ui/password-field";
import { useLoginMutation, useRegisterMutation } from "@/features/auth/api";
import { registerSchema, type RegisterValues } from "@/features/auth/schemas";
import { applyApiErrors, waitMessage } from "@/lib/forms";
import type { ApiError } from "@/types/api";

export function RegisterForm() {
  const router = useRouter();
  const next = useSearchParams().get("next");
  const [registerUser, { isLoading: registering }] = useRegisterMutation();
  const [login, { isLoading: loggingIn }] = useLoginMutation();
  const [formError, setFormError] = useState<string | null>(null);
  const {
    register,
    handleSubmit,
    setError,
    formState: { errors },
  } = useForm<RegisterValues>({ resolver: zodResolver(registerSchema) });

  async function onSubmit(values: RegisterValues) {
    setFormError(null);
    try {
      // A `role` is never sent. The API makes everybody who registers a customer.
      await registerUser({
        full_name: values.full_name,
        email: values.email,
        password: values.password,
        ...(values.phone ? { phone: values.phone } : {}),
      }).unwrap();
    } catch (caught) {
      const error = caught as ApiError;
      // A used email (409) has no field of its own in the response, so it goes under the email.
      if (error.status === 409) setError("email", { type: "server", message: error.message });
      else {
        setFormError(
          error.status === 429
            ? waitMessage(error)
            : applyApiErrors(error, setError, ["full_name", "email", "phone", "password"]),
        );
      }
      return;
    }

    try {
      await login({ email: values.email, password: values.password }).unwrap(); // GuestOnly redirects
    } catch {
      toast.success("Account created. Please log in.");
      router.replace(next ? `/login?next=${encodeURIComponent(next)}` : "/login");
    }
  }

  const loginHref = next ? `/login?next=${encodeURIComponent(next)}` : "/login";

  return (
    <form onSubmit={handleSubmit(onSubmit)} method="post" noValidate className="space-y-4">
      {formError ? <Alert tone="danger">{formError}</Alert> : null}
      <TextField
        label="Full name"
        autoComplete="name"
        error={errors.full_name?.message}
        {...register("full_name")}
      />
      <TextField
        label="Email"
        type="email"
        autoComplete="email"
        inputMode="email"
        error={errors.email?.message}
        {...register("email")}
      />
      <TextField
        label="Phone (optional)"
        type="tel"
        autoComplete="tel"
        error={errors.phone?.message}
        {...register("phone")}
      />
      <PasswordField
        label="Password"
        autoComplete="new-password"
        hint="At least 8 characters. A long sentence is a good password."
        error={errors.password?.message}
        {...register("password")}
      />
      <Button type="submit" className="w-full" loading={registering || loggingIn}>
        Create account
      </Button>
      <p className="text-center text-sm text-foreground-muted">
        Already have an account?{" "}
        <Link href={loginHref} className="font-medium text-primary underline">
          Log in
        </Link>
      </p>
    </form>
  );
}
