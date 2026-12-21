const LOCK_NAME = "shopease-auth";

/**
 * Login, refresh and logout take turns, also between browser tabs (Web Locks API).
 *
 * Why: the API ends the whole login if an old refresh token is used again after 10 seconds.
 * Two tabs refreshing at the same moment, or a refresh running while another tab logs out,
 * could otherwise end the login by mistake or bring a finished login back.
 *
 * The lock is not reentrant: code that runs inside it must never call `refreshSession()`,
 * `login` or `logout`, or it waits for itself forever.
 * Browsers without the Web Locks API simply run the task at once.
 */
export function withAuthLock<T>(task: () => Promise<T>): Promise<T> {
  if (typeof navigator === "undefined" || !("locks" in navigator)) return task();
  return navigator.locks.request(LOCK_NAME, task);
}
