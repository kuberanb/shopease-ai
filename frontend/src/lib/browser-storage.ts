/**
 * localStorage and sessionStorage can be blocked (private mode, strict settings) and
 * then throw an error. These helpers never throw: a missing value is just "nothing saved".
 * Never store a token, a password or personal data here.
 */
type Area = "local" | "session";

/** Null when storage is blocked or full, and on the server, where `window` does not exist. */
function tryStorage<T>(kind: Area, action: (storage: Storage) => T): T | null {
  try {
    return action(kind === "local" ? window.localStorage : window.sessionStorage);
  } catch {
    return null;
  }
}

export function readStorage(kind: Area, key: string): string | null {
  return tryStorage(kind, (storage) => storage.getItem(key));
}

export function writeStorage(kind: Area, key: string, value: string): void {
  tryStorage(kind, (storage) => storage.setItem(key, value));
}

export function removeStorage(kind: Area, key: string): void {
  tryStorage(kind, (storage) => storage.removeItem(key));
}
