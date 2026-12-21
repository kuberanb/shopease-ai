"use client";

import dynamic from "next/dynamic";
import { useSession } from "@/features/auth/hooks/use-session";

// `ssr: false` and a dynamic import: the chat code is a separate file that is only
// downloaded when this component actually renders it, which is only for customers.
const ChatWidget = dynamic(() => import("@/features/support-chat/components/chat-widget"), {
  ssr: false,
});

/**
 * THE ONE PLACE that decides who sees the support chat: a logged-in customer (role "user").
 * Guests, admins, and everybody while the login is still being checked see nothing,
 * and their browsers never download the chat code.
 */
export function SupportChat() {
  const session = useSession();
  if (session.status !== "loggedIn" || !session.isCustomer) return null;
  return <ChatWidget />;
}
