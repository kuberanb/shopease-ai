import { createSlice, type PayloadAction } from "@reduxjs/toolkit";

/**
 * `checking`       the page was just opened and the login is being restored
 * `guest`          nobody is logged in
 * `authenticated`  an access token is held. The user is loaded next, see useSession().
 */
export type AuthStatus = "checking" | "guest" | "authenticated";

export type AuthState = {
  status: AuthStatus;
  /** Only in memory. Never saved in the browser, so a script on the page cannot steal it later. */
  accessToken: string | null;
  /** When the access token expires, in milliseconds since 1970. */
  expiresAt: number | null;
  /**
   * Goes up whenever a login starts or ends. A request that started under an older number
   * belongs to another login, so it is never repeated with a new token.
   */
  epoch: number;
};

type TokenPayload = { accessToken: string; expiresAt: number };

const initialState: AuthState = {
  status: "checking", // the server and the first browser render must agree
  accessToken: null,
  expiresAt: null,
  epoch: 0,
};

// Date.now() is not allowed inside a reducer, so the actions work out the time beforehand.
const tokenPayload = (accessToken: string, expiresInSeconds: number) => ({
  payload: { accessToken, expiresAt: Date.now() + expiresInSeconds * 1000 },
});

function holdToken(state: AuthState, { accessToken, expiresAt }: TokenPayload): void {
  state.status = "authenticated";
  state.accessToken = accessToken;
  state.expiresAt = expiresAt;
}

function dropToken(state: AuthState): void {
  state.accessToken = null;
  state.expiresAt = null;
}

const authSlice = createSlice({
  name: "auth",
  initialState,
  reducers: {
    /** A new login (from the login form). */
    loggedIn: {
      reducer(state, action: PayloadAction<TokenPayload>) {
        holdToken(state, action.payload);
        state.epoch += 1;
      },
      prepare: tokenPayload,
    },
    /** A new access token for the same login. */
    tokenRefreshed: {
      reducer(state, action: PayloadAction<TokenPayload>) {
        holdToken(state, action.payload);
      },
      prepare: tokenPayload,
    },
    /** There is no login to restore. */
    becameGuest(state) {
      state.status = "guest";
      dropToken(state);
    },
    /** Another tab logged in, so this tab restores the login from the cookie. */
    checkingStarted(state) {
      state.status = "checking";
      dropToken(state);
    },
    /**
     * The login is over: logout, a refused refresh, or another tab logged out.
     * `broadcast` tells the other tabs. A tab that learned it from another tab sends nothing.
     * The listener in session-listener.ts does the clean-up.
     */
    sessionEnded: {
      // The payload is read by the middleware, not here.
      reducer(state, _action: PayloadAction<{ broadcast: boolean }>) {
        state.status = "guest";
        dropToken(state);
        state.epoch += 1;
      },
      prepare: (options?: { broadcast?: boolean }) => ({
        payload: { broadcast: options?.broadcast ?? true },
      }),
    },
  },
});

export const { loggedIn, tokenRefreshed, becameGuest, checkingStarted, sessionEnded } =
  authSlice.actions;
export const authReducer = authSlice.reducer;
