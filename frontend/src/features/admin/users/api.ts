import { api } from "@/store/api";
import type { ListParams, Page } from "@/types/api";
import type { AdminUser, Role } from "@/types/user";

export type AdminUserFilters = ListParams & {
  /** The API finds only an exact email. */
  email?: string;
  role?: Role;
  is_active?: boolean;
};

export const adminUsersApi = api.injectEndpoints({
  endpoints: (build) => ({
    getAdminUsers: build.query<Page<AdminUser>, AdminUserFilters>({
      query: (filters) => ({ url: "/admin/users", params: { ...filters } }),
      providesTags: ["User"],
    }),
    getAdminUser: build.query<AdminUser, string>({
      query: (id) => ({ url: `/admin/users/${id}` }),
      providesTags: ["User"],
    }),
    updateAdminUser: build.mutation<
      AdminUser,
      { id: string; patch: { role?: Role; is_active?: boolean } }
    >({
      query: ({ id, patch }) => ({ url: `/admin/users/${id}`, method: "PATCH", body: patch }),
      invalidatesTags: ["User"],
    }),
  }),
});

export const { useGetAdminUsersQuery, useGetAdminUserQuery, useUpdateAdminUserMutation } =
  adminUsersApi;
