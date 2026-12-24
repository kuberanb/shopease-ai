import { z } from "zod";

/**
 * The only file that reads process.env (next.config.ts is the one exception).
 * NEXT_PUBLIC_ values end up in the browser, so a secret never belongs here.
 *
 * Each value is written out in full, because Next.js replaces
 * `process.env.NEXT_PUBLIC_X` while building and cannot do that for `process.env[name]`.
 */
const schema = z.object({
  apiUrl: z.url({ error: "NEXT_PUBLIC_API_URL must be an address such as http://localhost:8000" }),
  aiApiUrl: z.url({
    error: "NEXT_PUBLIC_AI_API_URL must be an address such as http://localhost:8001",
  }),
  siteUrl: z.url({
    error: "NEXT_PUBLIC_SITE_URL must be an address such as http://localhost:3000",
  }),
  currency: z
    .string()
    .regex(/^[A-Z]{3}$/, { error: "NEXT_PUBLIC_CURRENCY must be a code such as INR" }),
});

const parsed = schema.safeParse({
  apiUrl: process.env.NEXT_PUBLIC_API_URL,
  aiApiUrl: process.env.NEXT_PUBLIC_AI_API_URL,
  siteUrl: process.env.NEXT_PUBLIC_SITE_URL,
  currency: process.env.NEXT_PUBLIC_CURRENCY,
});

if (!parsed.success) {
  // Only the messages, never the values. Stop at start-up, not in the middle of a page.
  const problems = parsed.error.issues.map((issue) => issue.message).join("; ");
  throw new Error(`Invalid settings: ${problems}. See the README of the frontend.`);
}

const trimSlash = (value: string): string => value.replace(/\/+$/, "");

export const config = {
  /** The API address for the browser, such as http://localhost:8000/api/v1 */
  apiBase: `${trimSlash(parsed.data.apiUrl)}/api/v1`,
  /** The address of the AI service (services/ai-service), also called by the browser. */
  aiApiBase: `${trimSlash(parsed.data.aiApiUrl)}/api/v1`,
  siteUrl: trimSlash(parsed.data.siteUrl),
  /** Must be the same as CURRENCY of the API. Carts and orders bring their own currency. */
  currency: parsed.data.currency,
};

/**
 * The API address for the Next.js server. Server code only: the browser never has this value.
 * On Windows "localhost" is slow, so the server uses 127.0.0.1 by default.
 */
export function internalApiBase(): string {
  const internal = process.env.API_INTERNAL_URL;
  return internal ? `${trimSlash(internal)}/api/v1` : config.apiBase;
}
