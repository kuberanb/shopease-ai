/**
 * Tells the other tabs of this browser that someone logged in or out,
 * so a logout in one tab shows in all of them at once.
 * The message holds no data at all: a tab that receives it asks the API itself.
 */
export type AuthMessage = "login" | "logout";

const CHANNEL_NAME = "shopease-auth";
let channel: BroadcastChannel | null = null;

function getChannel(): BroadcastChannel | null {
  if (typeof BroadcastChannel === "undefined") return null;
  channel ??= new BroadcastChannel(CHANNEL_NAME);
  return channel;
}

export function broadcastAuth(message: AuthMessage): void {
  getChannel()?.postMessage(message);
}

/** Returns a function that stops listening. A tab never receives its own messages. */
export function subscribeAuth(handler: (message: AuthMessage) => void): () => void {
  const current = getChannel();
  if (!current) return () => undefined;
  const listener = (event: MessageEvent<unknown>) => {
    if (event.data === "login" || event.data === "logout") handler(event.data);
  };
  current.addEventListener("message", listener);
  return () => current.removeEventListener("message", listener);
}
