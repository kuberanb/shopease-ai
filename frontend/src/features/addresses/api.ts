import { api } from "@/store/api";
import type { Page } from "@/types/api";
import type { Address, AddressFields } from "@/types/address";

export type AddressInput = AddressFields & { is_default?: boolean };
export type AddressPatch = Partial<AddressFields> & { is_default?: boolean };

export const addressesApi = api.injectEndpoints({
  endpoints: (build) => ({
    getAddresses: build.query<Page<Address>, void>({
      query: () => ({ url: "/addresses", params: { page_size: 100 } }),
      providesTags: ["Address"],
    }),
    createAddress: build.mutation<Address, AddressInput>({
      query: (body) => ({ url: "/addresses", method: "POST", body }),
      invalidatesTags: ["Address"],
    }),
    updateAddress: build.mutation<Address, { id: string; patch: AddressPatch }>({
      query: ({ id, patch }) => ({ url: `/addresses/${id}`, method: "PATCH", body: patch }),
      // Setting a default moves it from another address, so the whole list is loaded again.
      invalidatesTags: ["Address"],
    }),
    deleteAddress: build.mutation<null, string>({
      query: (id) => ({ url: `/addresses/${id}`, method: "DELETE" }),
      invalidatesTags: ["Address"],
    }),
  }),
});

export const {
  useGetAddressesQuery,
  useCreateAddressMutation,
  useUpdateAddressMutation,
  useDeleteAddressMutation,
} = addressesApi;
