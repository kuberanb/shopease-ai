import { api } from "@/store/api";
import type { Page } from "@/types/api";
import type { Category, ProductFilters, ProductListItem } from "@/types/catalog";

/** The browser's way to read the catalog: search, filters and further pages. */
export const catalogApi = api.injectEndpoints({
  endpoints: (build) => ({
    getCategories: build.query<Page<Category>, void>({
      query: () => ({ url: "/categories", params: { page_size: 100 } }),
      providesTags: ["Category"],
    }),
    getProducts: build.query<Page<ProductListItem>, ProductFilters>({
      query: (filters) => ({ url: "/products", params: { ...filters } }),
      providesTags: ["Product"],
    }),
  }),
});

export const { useGetCategoriesQuery, useGetProductsQuery } = catalogApi;
