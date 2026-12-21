"use client";

import { useRouter } from "next/navigation";
import { toast } from "sonner";
import { useLogoutAllMutation, useLogoutMutation } from "@/features/auth/api";
import type { ApiError } from "@/types/api";

/**
 * Logout and "log out on all devices". On success the login is already ended and everything
 * of the user is cleaned up (see session-listener.ts). On failure the user stays logged in
 * and is told, with a way to try again.
 */
export function useLogout() {
  const router = useRouter();
  const [logoutRequest, { isLoading: loggingOut }] = useLogoutMutation();
  const [logoutAllRequest, { isLoading: loggingOutAll }] = useLogoutAllMutation();

  async function logout(): Promise<void> {
    try {
      await logoutRequest().unwrap();
      router.replace("/");
    } catch (error) {
      toast.error("Could not log out", {
        description: (error as ApiError).message,
        action: { label: "Try again", onClick: () => void logout() },
      });
    }
  }

  async function logoutEverywhere(): Promise<void> {
    try {
      await logoutAllRequest().unwrap();
      router.replace("/login");
    } catch (error) {
      toast.error("Could not log out on all devices", {
        description: (error as ApiError).message,
      });
    }
  }

  return { logout, logoutEverywhere, isLoggingOut: loggingOut || loggingOutAll };
}
