import type { Metadata } from "next";
import { Suspense } from "react";
import { GuestOnly } from "@/features/auth/components/guest-only";
import { LoginForm } from "@/features/auth/components/login-form";

export const metadata: Metadata = { title: "Log in", robots: { index: false } };

export default function LoginPage() {
  return (
    <>
      <h1 className="mb-6 text-2xl font-bold">Log in</h1>
      {/* The forms read the address (?next=...), which needs a Suspense boundary. */}
      <Suspense fallback={null}>
        <GuestOnly>
          <LoginForm />
        </GuestOnly>
      </Suspense>
    </>
  );
}
