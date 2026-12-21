"use client";

import { MessageCircle, X } from "lucide-react";
import dynamic from "next/dynamic";
import { Dialog as DialogPrimitive } from "radix-ui";
import { Skeleton } from "@/components/ui/skeleton";
import { chatClosed, chatOpened } from "@/features/support-chat/slice";
import { useAppDispatch, useAppSelector } from "@/store/hooks";

// The window itself is only downloaded when somebody opens it.
const ChatPanel = dynamic(
  () => import("@/features/support-chat/components/chat-panel").then((module) => module.ChatPanel),
  { loading: () => <Skeleton className="m-4 h-40" /> },
);

/**
 * The round button at the bottom right, and the chat window it opens.
 * On phones the window fills the screen. Radix handles the keyboard: focus moves into the
 * window, Escape closes it, and focus goes back to the button.
 * Do not render this directly. SupportChat decides who may see it.
 */
export default function ChatWidget() {
  const dispatch = useAppDispatch();
  const open = useAppSelector((state) => state.supportChat.open);
  const messages = useAppSelector((state) => state.supportChat.messages);

  return (
    <DialogPrimitive.Root
      open={open}
      onOpenChange={(next) => dispatch(next ? chatOpened() : chatClosed())}
      modal={false} // the page stays usable behind it
    >
      <DialogPrimitive.Trigger
        aria-label="Open support chat"
        className="fixed right-4 bottom-4 z-40 inline-flex size-14 items-center justify-center rounded-full bg-primary text-primary-foreground shadow-popover hover:bg-primary-hover"
      >
        <MessageCircle className="size-6" aria-hidden="true" />
      </DialogPrimitive.Trigger>

      <DialogPrimitive.Portal>
        <DialogPrimitive.Content
          onInteractOutside={(event) => event.preventDefault()} // clicking the page must not close it
          className="fixed inset-0 z-50 flex flex-col bg-surface shadow-popover sm:inset-auto sm:right-4 sm:bottom-4 sm:h-[32rem] sm:w-96 sm:rounded-card sm:border sm:border-border"
        >
          <div className="flex items-center justify-between border-b border-border bg-primary px-4 py-2 text-primary-foreground sm:rounded-t-card">
            <DialogPrimitive.Title className="font-semibold">
              ShopEase support
            </DialogPrimitive.Title>
            <DialogPrimitive.Close
              aria-label="Close chat"
              className="inline-flex size-11 items-center justify-center rounded-control hover:bg-primary-hover"
            >
              <X className="size-5" aria-hidden="true" />
            </DialogPrimitive.Close>
          </div>
          <DialogPrimitive.Description className="sr-only">
            Customer support chat. Chat is coming soon.
          </DialogPrimitive.Description>
          <ChatPanel messages={messages} />
        </DialogPrimitive.Content>
      </DialogPrimitive.Portal>
    </DialogPrimitive.Root>
  );
}
