"use client";

import { Send } from "lucide-react";
import { useState, type FormEvent } from "react";
import { Alert } from "@/components/ui/alert";
import { Button } from "@/components/ui/button";
import type { ChatMessage } from "@/features/support-chat/slice";
import { cn } from "@/lib/cn";

/**
 * The chat window. It only SHOWS messages and passes what the customer types to `onSend`.
 * It knows nothing about where answers come from, so the later AI service needs a new hook
 * that supplies `messages` and `onSend`, and no change here.
 *
 * Version 1 has no `onSend`: the input is switched off and a notice says so. It never shows
 * invented answers, an "online" sign or a typing animation, so nobody thinks someone reads.
 */
export function ChatPanel({
  messages,
  isSending = false,
  onSend,
}: {
  messages: ChatMessage[];
  isSending?: boolean;
  onSend?: (text: string) => void;
}) {
  const [text, setText] = useState("");
  const enabled = onSend !== undefined;

  function submit(event: FormEvent) {
    event.preventDefault();
    const trimmed = text.trim();
    if (!enabled || !trimmed) return;
    onSend(trimmed);
    setText("");
  }

  return (
    <div className="flex min-h-0 flex-1 flex-col">
      <div className="flex-1 space-y-3 overflow-y-auto p-4" role="log" aria-label="Chat messages">
        <p className="rounded-card bg-muted p-3 text-sm">
          Hi! This is ShopEase support. Soon you will be able to ask about orders, delivery and
          payments here.
        </p>
        {messages.map((message) => (
          <p
            key={message.id}
            className={cn(
              "max-w-[85%] rounded-card p-3 text-sm",
              message.from === "customer"
                ? "ml-auto bg-primary text-primary-foreground"
                : "bg-muted text-foreground",
            )}
          >
            {message.text}
          </p>
        ))}
      </div>

      {enabled ? null : (
        <div className="px-4 pb-2">
          <Alert tone="info">
            Chat is coming soon. For now, you can find your orders in My orders.
          </Alert>
        </div>
      )}

      <form onSubmit={submit} className="flex gap-2 border-t border-border p-3">
        <input
          aria-label="Your message"
          className="h-11 min-w-0 flex-1 rounded-control border border-border-strong bg-surface px-3 text-base disabled:cursor-not-allowed disabled:bg-muted md:text-sm"
          placeholder={enabled ? "Type your message" : "Chat is coming soon"}
          value={text}
          maxLength={1000}
          disabled={!enabled || isSending}
          onChange={(event) => setText(event.target.value)}
        />
        <Button
          type="submit"
          size="icon"
          aria-label="Send message"
          disabled={!enabled || isSending}
        >
          <Send className="size-5" aria-hidden="true" />
        </Button>
      </form>
    </div>
  );
}
