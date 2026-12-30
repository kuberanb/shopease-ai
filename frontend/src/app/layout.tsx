import type { Metadata, Viewport } from "next";
import { Inter } from "next/font/google";
import type { ReactNode } from "react";
import { TopProgress } from "@/components/layout/top-progress";
import { Toaster } from "@/components/ui/toaster";
import { AuthBootstrap } from "@/features/auth/components/auth-bootstrap";
import { config } from "@/lib/config";
import { StoreProvider } from "@/store/provider";
import "./globals.css";

const inter = Inter({ subsets: ["latin"], variable: "--font-inter", display: "swap" });

export const metadata: Metadata = {
  metadataBase: new URL(config.siteUrl),
  title: { default: "ShopEase", template: "%s | ShopEase" },
  description: "Everyday things, delivered to your door.",
  // Shared links. Next.js adds the title and description of each page.
  openGraph: { siteName: "ShopEase", type: "website" },
};

export const viewport: Viewport = {
  width: "device-width",
  initialScale: 1,
};

/**
 * The frame of every page: the font, the Redux store, the login keeper, and the messages.
 * The header and footer are in the group layouts, because the login and admin pages differ.
 */
export default function RootLayout({ children }: { children: ReactNode }) {
  return (
    <html lang="en" className={inter.variable}>
      <body>
        <StoreProvider>
          <AuthBootstrap />
          <TopProgress />
          {children}
          <Toaster />
        </StoreProvider>
      </body>
    </html>
  );
}
