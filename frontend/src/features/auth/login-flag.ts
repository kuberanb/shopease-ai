import { readStorage, removeStorage, writeStorage } from "@/lib/browser-storage";
import { LOGIN_FLAG_KEY } from "@/lib/session-data";

/**
 * A flag, not a login. It only tells a reload whether it is worth asking the API for a new
 * access token. Without it, every guest would send one useless request on every page load.
 * It holds no personal data and gives no access: the real login is the HttpOnly cookie.
 */
export const hasLoginFlag = (): boolean => readStorage("local", LOGIN_FLAG_KEY) === "1";
export const setLoginFlag = (): void => writeStorage("local", LOGIN_FLAG_KEY, "1");
export const clearLoginFlag = (): void => removeStorage("local", LOGIN_FLAG_KEY);
