import { z } from "zod";
import { name, newPassword, optionalPhone } from "@/lib/validation";

export const profileSchema = z.object({
  full_name: name("your name"),
  phone: optionalPhone,
});
export type ProfileValues = z.infer<typeof profileSchema>;

export const passwordSchema = z
  .object({
    current_password: z.string().min(1, "Enter your current password").max(128),
    new_password: newPassword,
    confirm: z.string(),
  })
  .refine((values) => values.new_password === values.confirm, {
    path: ["confirm"],
    message: "The two passwords are not the same",
  });
export type PasswordValues = z.infer<typeof passwordSchema>;
