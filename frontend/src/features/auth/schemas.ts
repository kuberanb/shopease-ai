import { z } from "zod";
import { email, name, newPassword, optionalPhone } from "@/lib/validation";

export const loginSchema = z.object({
  email,
  // Only "not empty". A stricter rule here would lock out people with an older, shorter password.
  password: z.string().min(1, "Enter your password").max(128),
});

export const registerSchema = z.object({
  full_name: name("your name"),
  email,
  phone: optionalPhone,
  password: newPassword,
});

export type LoginValues = z.infer<typeof loginSchema>;
export type RegisterValues = z.infer<typeof registerSchema>;
