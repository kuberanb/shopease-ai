import { combineReducers, configureStore } from "@reduxjs/toolkit";
import { authReducer } from "@/features/auth/slice";
import { sessionMiddleware } from "@/features/auth/session-listener";
import { supportChatReducer } from "@/features/support-chat/slice";
import { api } from "@/store/api";

/**
 * Combined once, when this file loads, and not inside makeStore(). Redux makes a random action
 * name every time it combines reducers, and Next.js (Cache Components) refuses randomness
 * while a page is being prerendered. Loading the file is fine, rendering is not.
 */
const rootReducer = combineReducers({
  [api.reducerPath]: api.reducer,
  auth: authReducer,
  supportChat: supportChatReducer,
});

/**
 * Creates a new store. Never export a ready-made store: on the server it would be shared
 * between all customers. StoreProvider calls this once per page load.
 */
export function makeStore() {
  return configureStore({
    reducer: rootReducer,
    middleware: (getDefaultMiddleware) =>
      getDefaultMiddleware({
        // An image upload keeps its File in the arguments, and a chat question its function.
        // They are not serializable, which is fine.
        serializableCheck: {
          ignoredActionPaths: ["meta.arg.originalArgs.file", "meta.arg.originalArgs.onEvent"],
          ignoredPaths: [/^api\.mutations\..+\.originalArgs\.(file|onEvent)$/],
        },
      }).concat(sessionMiddleware, api.middleware),
    // The DevTools would show the access token, so they are off in production.
    devTools: process.env.NODE_ENV !== "production",
  });
}

export type AppStore = ReturnType<typeof makeStore>;
export type RootState = ReturnType<typeof rootReducer>;
export type AppDispatch = AppStore["dispatch"];
