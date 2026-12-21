// A dummy origin. A value that leaves it, such as "//evil.com", is not a path on our site.
const BASE = "http://shopease.invalid";

// After logging in, going back to these would only show the same form again.
const AUTH_PATHS = ["/login", "/register"];

/**
 * Makes sure the `next` address after a login is a path on this website.
 * Otherwise a link such as /login?next=https://evil.com would send customers to another site
 * right after they typed their password. Anything unsafe becomes the fallback.
 */
export function safePath(value: string | null | undefined, fallback = "/"): string {
  if (!value || !value.startsWith("/")) return fallback;
  // Browsers treat a backslash like a slash, so "/\evil.com" would leave the site too.
  if (value.startsWith("//") || value.includes("\\")) return fallback;
  // A line break or other control character can be used to confuse a redirect.
  if (/[\u0000-\u001f\u007f]/.test(value)) return fallback;

  let url: URL;
  try {
    url = new URL(value, BASE);
  } catch {
    return fallback;
  }
  if (url.origin !== BASE) return fallback;
  if (AUTH_PATHS.some((path) => url.pathname === path || url.pathname.startsWith(`${path}/`))) {
    return fallback;
  }
  return `${url.pathname}${url.search}${url.hash}`;
}
