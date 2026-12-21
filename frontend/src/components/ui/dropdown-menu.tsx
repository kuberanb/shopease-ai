"use client";

import { DropdownMenu as MenuPrimitive } from "radix-ui";
import type { ComponentProps, ReactNode } from "react";
import { cn } from "@/lib/cn";

/** A menu that opens from a button, made with Radix (keyboard and screen reader support). */
export const DropdownMenu = MenuPrimitive.Root;
export const DropdownMenuTrigger = MenuPrimitive.Trigger;

export function DropdownMenuContent({
  children,
  className,
}: {
  children: ReactNode;
  className?: string;
}) {
  return (
    <MenuPrimitive.Portal>
      <MenuPrimitive.Content
        align="end"
        sideOffset={8}
        className={cn(
          "z-50 min-w-56 rounded-card border border-border bg-surface p-1 shadow-popover",
          className,
        )}
      >
        {children}
      </MenuPrimitive.Content>
    </MenuPrimitive.Portal>
  );
}

const itemClass =
  "flex min-h-11 w-full cursor-pointer items-center gap-2 rounded-control px-3 text-sm outline-none " +
  "data-[highlighted]:bg-muted";

/** A menu entry that is a link. `children` is usually a Next.js <Link>. */
export function DropdownMenuLinkItem({ children }: { children: ReactNode }) {
  return (
    <MenuPrimitive.Item asChild className={itemClass}>
      {children}
    </MenuPrimitive.Item>
  );
}

export function DropdownMenuItem({
  className,
  ...props
}: ComponentProps<typeof MenuPrimitive.Item>) {
  return <MenuPrimitive.Item className={cn(itemClass, className)} {...props} />;
}

export function DropdownMenuLabel({ children }: { children: ReactNode }) {
  return (
    <MenuPrimitive.Label className="px-3 py-2 text-xs text-foreground-muted">
      {children}
    </MenuPrimitive.Label>
  );
}

export function DropdownMenuSeparator() {
  return <MenuPrimitive.Separator className="my-1 h-px bg-border" />;
}
