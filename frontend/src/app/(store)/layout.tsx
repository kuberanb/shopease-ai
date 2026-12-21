import type { ReactNode } from "react";
import { Container } from "@/components/layout/container";
import { Footer } from "@/components/layout/footer";
import { Header } from "@/components/layout/header";
import { PendingCartHandler } from "@/features/cart/components/pending-cart-handler";
import { SupportChat } from "@/features/support-chat/components/support-chat";

/** The shop: header, footer, and the support chat for customers. */
export default function StoreLayout({ children }: { children: ReactNode }) {
  return (
    <div className="flex min-h-dvh flex-col">
      <a
        href="#main"
        className="sr-only focus:not-sr-only focus:absolute focus:z-50 focus:m-2 focus:rounded-control focus:bg-surface focus:p-3"
      >
        Skip to content
      </a>
      <Header />
      <main id="main" className="flex-1 py-6 md:py-8">
        <Container>{children}</Container>
      </main>
      <Footer />
      <PendingCartHandler />
      <SupportChat />
    </div>
  );
}
