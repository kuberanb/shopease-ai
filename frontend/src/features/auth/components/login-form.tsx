"use client";

import { zodResolver } from "@hookform/resolvers/zod";
import Link from "next/link";
import { useSearchParams } from "next/navigation";
import { useState } from "react";
import { useForm } from "react-hook-form";
import { Alert } from "@/components/ui/alert";
import { Button } from "@/components/ui/button";
import { TextField } from "@/components/ui/field";
import { PasswordField } from "@/components/ui/password-field";
import { useLoginMutation } from "@/features/auth/api";
import { loginSchema, type LoginValues } from "@/features/auth/schemas";
import { applyApiErrors, waitMessage } from "@/lib/forms";
import type { ApiError } from "@/types/api";

export function LoginForm() {
  const next = useSearchParams().get("next");
  const [login, { isLoading }] = useLoginMutation();
  const [formError, setFormError] = useState<string | null>(null);
  const {
    register,
    handleSubmit,
    setError,
    formState: { errors },
  } = useForm<LoginValues>({ resolver: zodResolver(loginSchema) });

  async function onSubmit(values: LoginValues) {
    setFormError(null);
    try {
      // On success, GuestOnly notices the login and redirects. Nothing else to do here.
      await login(values).unwrap();
    } catch (caught) {
      const error = caught as ApiError;
      // A wrong email and a wrong password give the same message, on purpose.
      setFormError(
        error.status === 429
          ? waitMessage(error)
          : applyApiErrors(error, setError, ["email", "password"]),
      );
    }
  }

  const registerHref = next ? `/register?next=${encodeURIComponent(next)}` : "/register";

  return (
    <form onSubmit={handleSubmit(onSubmit)} method="post" noValidate className="space-y-4">
      {formError ? <Alert tone="danger">{formError}</Alert> : null}
      <TextField
        label="Email"
        type="email"
        autoComplete="email"
        inputMode="email"
        error={errors.email?.message}
        {...register("email")}
      />
      <PasswordField
        label="Password"
        autoComplete="current-password"
        error={errors.password?.message}
        {...register("password")}
      />
      <Button type="submit" className="w-full" loading={isLoading}>
        Log in
      </Button>
      <p className="text-center text-sm text-foreground-muted">
        New to ShopEase?{" "}
        <Link href={registerHref} className="font-medium text-primary underline">
          Create an account
        </Link>
      </p>
    </form>
  );
}
