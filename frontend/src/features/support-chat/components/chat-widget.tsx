"use client";

import { MessageCircle, X } from "lucide-react";
import dynamic from "next/dynamic";
import { Dialog as DialogPrimitive } from "radix-ui";
import { useRef, useState, type CSSProperties, type PointerEvent } from "react";
import { Skeleton } from "@/components/ui/skeleton";
import { useSupportChat } from "@/features/support-chat/hooks/use-support-chat";
import { chatClosed, chatOpened } from "@/features/support-chat/slice";
import { useAppDispatch, useAppSelector } from "@/store/hooks";

// The window itself is only downloaded when somebody opens it.
const ChatPanel = dynamic(
  () => import("@/features/support-chat/components/chat-panel").then((module) => module.ChatPanel),
  { loading: () => <Skeleton className="m-4 h-40" /> },
);

/**
 * The round button at the bottom right, and the chat window it opens.
 * On phones the window fills the screen. On larger screens the customer can drag it by its title,
 * to see the page behind it. Radix handles the keyboard: focus moves into the
 * window, Escape closes it, and focus goes back to the button.
 * Do not render this directly. SupportChat decides who may see it.
 */
export default function ChatWidget() {
  const dispatch = useAppDispatch();
  const open = useAppSelector((state) => state.supportChat.open);
  const chat = useSupportChat(); // here and not in the panel, so closing the window keeps the chat
  const box = useRef<HTMLDivElement>(null);
  const grabbedAt = useRef({ x: 0, y: 0 }); // from the pointer to the right and bottom edge of the box
  const [position, setPosition] = useState({ right: 16, bottom: 16 });

  function startDrag(event: PointerEvent) {
    const edges = box.current?.getBoundingClientRect();
    if (!edges) return;
    grabbedAt.current = { x: edges.right - event.clientX, y: edges.bottom - event.clientY };
    event.currentTarget.setPointerCapture(event.pointerId);
  }

  function drag(event: PointerEvent) {
    if (!event.currentTarget.hasPointerCapture(event.pointerId)) return;
    const page = document.documentElement;
    setPosition({
      right: page.clientWidth - event.clientX - grabbedAt.current.x,
      bottom: page.clientHeight - event.clientY - grabbedAt.current.y,
    });
  }

  return (
    <DialogPrimitive.Root
      open={open}
      onOpenChange={(next) => dispatch(next ? chatOpened() : chatClosed())}
      modal={false} // the page stays usable behind it
    >
      <DialogPrimitive.Trigger
        aria-label="Open support chat"
        className="fixed right-4 bottom-4 z-40 inline-flex size-14 items-center justify-center rounded-full bg-primary text-primary-foreground shadow-popover hover:bg-primary-hover data-[state=open]:hidden"
      >
        <MessageCircle className="size-6" aria-hidden="true" />
      </DialogPrimitive.Trigger>

      <DialogPrimitive.Portal>
        <DialogPrimitive.Content
          ref={box}
          // The clamp() in the classes keeps the box on the screen, also when the window gets smaller.
          style={
            {
              "--chat-right": `${position.right}px`,
              "--chat-bottom": `${position.bottom}px`,
            } as CSSProperties
          }
          onInteractOutside={(event) => event.preventDefault()} // clicking the page must not close it
          className="fixed inset-0 z-50 flex flex-col bg-surface shadow-popover sm:inset-auto sm:right-[clamp(1rem,var(--chat-right),calc(100%-25rem))] sm:bottom-[clamp(1rem,var(--chat-bottom),calc(100%-33rem))] sm:h-[32rem] sm:max-h-[calc(100%-2rem)] sm:w-96 sm:rounded-card sm:border sm:border-border"
        >
          <div className="flex items-center justify-between border-b border-border bg-primary pr-4 text-primary-foreground sm:rounded-t-card">
            <DialogPrimitive.Title
              onPointerDown={startDrag}
              onPointerMove={drag}
              className="flex-1 touch-none py-4.5 pl-4 font-semibold select-none sm:cursor-move"
            >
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
            Ask our AI assistant about orders, products and store policies.
          </DialogPrimitive.Description>
          <ChatPanel {...chat} />
        </DialogPrimitive.Content>
      </DialogPrimitive.Portal>
    </DialogPrimitive.Root>
  );
}
