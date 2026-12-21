import { callApi, toApiError } from "@/lib/api-client";
import { loggedIn, sessionEnded } from "@/features/auth/slice";
import { api } from "@/store/api";
import { withAuthLock } from "@/store/auth-lock";
import type { AccessTokenResponse } from "@/store/refresh";
import type { User } from "@/types/user";

export type LoginBody = { email: string; password: string };
export type RegisterBody = { email: string; password: string; full_name: string; phone?: string };

export const authApi = api.injectEndpoints({
  endpoints: (build) => ({
    /** The logged-in user. This is where the role comes from, never from the token. */
    getMe: build.query<User, void>({
      query: () => ({ url: "/users/me" }),
      providesTags: ["Me"],
    }),

    register: build.mutation<User, RegisterBody>({
      query: (body) => ({ url: "/auth/register", method: "POST", body, public: true }),
    }),

    /**
     * Login does not use the base query. It has no token yet, a 401 means "wrong password"
     * (not "refresh"), and it must take the auth lock like refresh and logout do.
     */
    login: build.mutation<null, LoginBody>({
      queryFn: async (body, { dispatch }) => {
        try {
          const data = await withAuthLock(() =>
            callApi<AccessTokenResponse>("/auth/login", {
              method: "POST",
              body,
              credentials: "include", // lets the browser save the refresh cookie
            }),
          );
          dispatch(loggedIn(data.access_token, data.expires_in));
          return { data: null };
        } catch (caught) {
          return { error: toApiError(caught) };
        }
      },
    }),

    /**
     * Ends the login on the server, and only then here. If the request fails, the cookie is
     * still valid, so pretending to be logged out would be wrong on a shared computer.
     */
    logout: build.mutation<null, void>({
      queryFn: async (_arg, { dispatch }) => {
        try {
          await withAuthLock(() =>
            callApi<null>("/auth/logout", { method: "POST", credentials: "include" }),
          );
          dispatch(sessionEnded());
          return { data: null };
        } catch (caught) {
          return { error: toApiError(caught) };
        }
      },
    }),

    logoutAll: build.mutation<null, void>({
      // credentials "include": the API clears the refresh cookie in its answer.
      query: () => ({ url: "/auth/logout-all", method: "POST", credentials: "include" }),
      async onQueryStarted(_arg, { dispatch, queryFulfilled }) {
        try {
          await queryFulfilled;
          dispatch(sessionEnded());
        } catch {
          // The caller shows the error. The login stays, because the server did not end it.
        }
      },
    }),

    updateProfile: build.mutation<User, { full_name?: string; phone?: string | null }>({
      query: (body) => ({ url: "/users/me", method: "PATCH", body }),
      invalidatesTags: ["Me"],
    }),

    changePassword: build.mutation<null, { current_password: string; new_password: string }>({
      query: (body) => ({ url: "/users/me/password", method: "POST", body }),
    }),
  }),
});

export const {
  useGetMeQuery,
  useRegisterMutation,
  useLoginMutation,
  useLogoutMutation,
  useLogoutAllMutation,
  useUpdateProfileMutation,
  useChangePasswordMutation,
} = authApi;
