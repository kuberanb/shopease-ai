import { clsx, type ClassValue } from "clsx";
import { extendTailwindMerge } from "tailwind-merge";

// Teach tailwind-merge our two radius names, so "rounded-card" replaces "rounded-control".
const twMerge = extendTailwindMerge({
  extend: { classGroups: { rounded: [{ rounded: ["control", "card"] }] } },
});

/** Joins class names, and lets a later Tailwind class replace an earlier one. */
export function cn(...inputs: ClassValue[]): string {
  return twMerge(clsx(inputs));
}
