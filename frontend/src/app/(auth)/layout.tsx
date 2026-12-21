import type { ReactNode } from "react";
import { Logo } from "@/components/layout/header";

/** Login and register: a small centered card, without the shop's header. */
export default function AuthLayout({ children }: { children: ReactNode }) {
  return (
    <main className="flex min-h-dvh flex-col items-center justify-center px-4 py-10">
      <Logo className="mb-6 text-2xl" />
      <div className="w-full max-w-md rounded-card border border-border bg-surface p-6 shadow-card sm:p-8">
        {children}
      </div>
    </main>
  );
}
