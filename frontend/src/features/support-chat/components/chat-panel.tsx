"use client";

import { Send } from "lucide-react";
import { useState, type FormEvent } from "react";
import { Button } from "@/components/ui/button";
import type { ChatMessage } from "@/features/support-chat/hooks/use-support-chat";
import { cn } from "@/lib/cn";

/**
 * The chat window. It only SHOWS messages and passes what the customer types to `onSend`.
 * It knows nothing about where answers come from, see `useSupportChat`.
 * `onApprove` and `onReject` exist only while an action waits for the customer's yes or no.
 */
export function ChatPanel({
  messages,
  isSending,
  onSend,
  onApprove,
  onReject,
}: {
  messages: ChatMessage[];
  isSending: boolean;
  onSend: (text: string) => void;
  onApprove?: () => void;
  onReject?: () => void;
}) {
  const [text, setText] = useState("");

  function submit(event: FormEvent) {
    event.preventDefault();
    const trimmed = text.trim();
    if (isSending || !trimmed) return;
    onSend(trimmed);
    setText("");
  }

  return (
    <div className="flex min-h-0 flex-1 flex-col">
      {/* A reversed column stays scrolled to its end, so the newest text is always visible. */}
      <div className="flex min-h-0 flex-1 flex-col-reverse overflow-y-auto p-4">
        <div
          className="mb-auto space-y-3"
          role="log"
          aria-label="Chat messages"
          aria-busy={isSending} // read the answer aloud once, when it is complete
        >
          <p className="rounded-card bg-muted p-3 text-sm">
            Hi! I am the AI assistant of ShopEase. Ask me about your orders, products, delivery or
            returns.
          </p>
          {messages.map((message, index) => (
            <p
              key={index}
              className={cn(
                "w-fit max-w-[85%] rounded-card p-3 text-sm wrap-anywhere whitespace-pre-wrap",
                message.from === "customer"
                  ? "ml-auto bg-primary text-primary-foreground"
                  : "bg-muted text-foreground",
              )}
            >
              {message.text}
            </p>
          ))}
        </div>
      </div>

      {onApprove ? (
        <div className="flex gap-2 px-4 pb-3">
          <Button size="sm" onClick={onApprove}>
            Approve
          </Button>
          <Button size="sm" variant="secondary" onClick={onReject}>
            Reject
          </Button>
        </div>
      ) : null}

      <form onSubmit={submit} className="flex gap-2 border-t border-border p-3">
        <input
          aria-label="Your message"
          className="h-11 min-w-0 flex-1 rounded-control border border-border-strong bg-surface px-3 text-base md:text-sm"
          placeholder="Type your message"
          value={text}
          maxLength={1000}
          onChange={(event) => setText(event.target.value)}
        />
        <Button type="submit" size="icon" aria-label="Send message" disabled={isSending}>
          <Send className="size-5" aria-hidden="true" />
        </Button>
      </form>
    </div>
  );
}
