import { api } from "@/store/api";
import type { Page } from "@/types/api";
import type { AdminCategory } from "@/types/catalog";

export type CategoryInput = { name: string; slug: string; is_active: boolean };

export const adminCategoriesApi = api.injectEndpoints({
  endpoints: (build) => ({
    getAdminCategories: build.query<Page<AdminCategory>, void>({
      query: () => ({ url: "/admin/categories", params: { page_size: 100 } }),
      providesTags: ["Category"],
    }),
    createCategory: build.mutation<AdminCategory, CategoryInput>({
      query: (body) => ({ url: "/admin/categories", method: "POST", body }),
      invalidatesTags: ["Category"],
    }),
    updateCategory: build.mutation<AdminCategory, { id: string; patch: Partial<CategoryInput> }>({
      query: ({ id, patch }) => ({ url: `/admin/categories/${id}`, method: "PATCH", body: patch }),
      // A hidden category also hides its products from the shop.
      invalidatesTags: ["Category", "Product"],
    }),
  }),
});

export const { useGetAdminCategoriesQuery, useCreateCategoryMutation, useUpdateCategoryMutation } =
  adminCategoriesApi;
