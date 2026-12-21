import { api } from "@/store/api";
import type { Page } from "@/types/api";
import type {
  AdminProduct,
  AdminProductListItem,
  ProductFilters,
  ProductImage,
} from "@/types/catalog";

export type AdminProductFilters = ProductFilters & { is_active?: boolean };

export type ProductInput = {
  category_id: string;
  name: string;
  slug: string;
  sku: string;
  description: string;
  price: string;
  is_active: boolean;
};

export const adminProductsApi = api.injectEndpoints({
  endpoints: (build) => ({
    getAdminProducts: build.query<Page<AdminProductListItem>, AdminProductFilters>({
      query: (filters) => ({ url: "/admin/products", params: { ...filters } }),
      providesTags: ["Product"],
    }),
    getAdminProduct: build.query<AdminProduct, string>({
      query: (id) => ({ url: `/admin/products/${id}` }),
      providesTags: ["Product"],
    }),
    createProduct: build.mutation<AdminProduct, ProductInput & { stock: number }>({
      query: (body) => ({ url: "/admin/products", method: "POST", body }),
      invalidatesTags: ["Product"],
    }),
    updateProduct: build.mutation<AdminProduct, { id: string; patch: Partial<ProductInput> }>({
      query: ({ id, patch }) => ({ url: `/admin/products/${id}`, method: "PATCH", body: patch }),
      invalidatesTags: ["Product"],
    }),
    /** `change` is how many to add (or take away with a minus), never a new total. */
    changeStock: build.mutation<AdminProduct, { id: string; change: number }>({
      query: ({ id, change }) => ({
        url: `/admin/products/${id}/stock`,
        method: "POST",
        body: { change },
      }),
      invalidatesTags: ["Product"],
    }),

    uploadImage: build.mutation<ProductImage, { productId: string; file: File; altText: string }>({
      query: ({ productId, file, altText }) => {
        const formData = new FormData();
        formData.append("file", file);
        if (altText) formData.append("alt_text", altText);
        return { url: `/admin/products/${productId}/images`, method: "POST", formData };
      },
      invalidatesTags: ["Product"],
    }),
    reorderImages: build.mutation<AdminProduct, { productId: string; imageIds: string[] }>({
      query: ({ productId, imageIds }) => ({
        url: `/admin/products/${productId}/images/order`,
        method: "PUT",
        body: { image_ids: imageIds },
      }),
      invalidatesTags: ["Product"],
    }),
    updateImage: build.mutation<
      ProductImage,
      { productId: string; imageId: string; altText: string }
    >({
      query: ({ productId, imageId, altText }) => ({
        url: `/admin/products/${productId}/images/${imageId}`,
        method: "PATCH",
        body: { alt_text: altText },
      }),
      invalidatesTags: ["Product"],
    }),
    deleteImage: build.mutation<null, { productId: string; imageId: string }>({
      query: ({ productId, imageId }) => ({
        url: `/admin/products/${productId}/images/${imageId}`,
        method: "DELETE",
      }),
      invalidatesTags: ["Product"],
    }),
  }),
});

export const {
  useGetAdminProductsQuery,
  useGetAdminProductQuery,
  useCreateProductMutation,
  useUpdateProductMutation,
  useChangeStockMutation,
  useUploadImageMutation,
  useReorderImagesMutation,
  useUpdateImageMutation,
  useDeleteImageMutation,
} = adminProductsApi;
