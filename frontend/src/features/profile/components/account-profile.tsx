"use client";

import { Skeleton } from "@/components/ui/skeleton";
import { useSession } from "@/features/auth/hooks/use-session";
import { ProfileForm } from "@/features/profile/components/profile-form";
import { SecuritySettings } from "@/features/profile/components/security-settings";

/** The profile form, once the user is known. The route guard has already checked the login. */
export function AccountProfile() {
  const session = useSession();
  if (session.status !== "loggedIn") return <Skeleton className="h-64" />;
  // `key` gives the form fresh starting values if another user logs in without a reload.
  return <ProfileForm key={session.user.id} user={session.user} />;
}

export function AccountSecurity() {
  const session = useSession();
  if (session.status !== "loggedIn") return <Skeleton className="h-64" />;
  return <SecuritySettings />;
}
