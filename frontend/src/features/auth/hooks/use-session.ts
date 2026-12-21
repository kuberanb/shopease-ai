"use client";

import { useGetMeQuery } from "@/features/auth/api";
import { useAppSelector } from "@/store/hooks";
import type { ApiError } from "@/types/api";
import type { User } from "@/types/user";

/**
 * Who is using the website right now. The one place to ask.
 *
 * checking     the login is being restored (page load). Show a skeleton, never a login page.
 * guest        nobody is logged in
 * loggedIn     a token is held and the user is loaded, so the role is known
 * unavailable  logged in, but the profile could not be loaded (server or network problem)
 */
export type Session =
  | { status: "checking" }
  | { status: "guest" }
  | { status: "unavailable"; error: ApiError | null; retry: () => void }
  | { status: "loggedIn"; user: User; isAdmin: boolean; isCustomer: boolean };

export function useSession(): Session {
  const authStatus = useAppSelector((state) => state.auth.status);
  const me = useGetMeQuery(undefined, { skip: authStatus !== "authenticated" });

  if (authStatus === "guest") return { status: "guest" };
  if (authStatus === "checking") return { status: "checking" };

  if (me.data) {
    return {
      status: "loggedIn",
      user: me.data,
      isAdmin: me.data.role === "admin",
      isCustomer: me.data.role === "user",
    };
  }
  if (me.isError) {
    return {
      status: "unavailable",
      error: (me.error as ApiError | undefined) ?? null,
      retry: () => void me.refetch(),
    };
  }
  return { status: "checking" };
}
