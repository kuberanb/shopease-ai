import type { Metadata } from "next";
import { Suspense } from "react";
import { GuestOnly } from "@/features/auth/components/guest-only";
import { RegisterForm } from "@/features/auth/components/register-form";

export const metadata: Metadata = { title: "Create an account", robots: { index: false } };

export default function RegisterPage() {
  return (
    <>
      <h1 className="mb-6 text-2xl font-bold">Create an account</h1>
      <Suspense fallback={null}>
        <GuestOnly>
          <RegisterForm />
        </GuestOnly>
      </Suspense>
    </>
  );
}
