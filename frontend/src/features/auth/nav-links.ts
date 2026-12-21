import type { Role } from "@/types/user";

export type NavLink = { label: string; href: string };

/**
 * The account links of each role. The account menu and the phone menu both use this,
 * so the two can never disagree about what a role may see.
 *
 *   guest     (no links: "Log in" and "Sign up" are shown instead)
 *   user      My account, Orders, Addresses
 *   admin     the same, plus the Admin dashboard (an admin may shop too)
 */
export function accountLinks(role: Role): NavLink[] {
  const links: NavLink[] = [
    { label: "My account", href: "/account" },
    { label: "My orders", href: "/account/orders" },
    { label: "Addresses", href: "/account/addresses" },
  ];
  if (role === "admin") links.push({ label: "Admin dashboard", href: "/admin" });
  return links;
}
