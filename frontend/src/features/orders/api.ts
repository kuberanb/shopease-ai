import { api } from "@/store/api";
import type { ListParams, Page } from "@/types/api";
import type { Order, OrderListItem } from "@/types/order";

export const ordersApi = api.injectEndpoints({
  endpoints: (build) => ({
    getOrders: build.query<Page<OrderListItem>, ListParams>({
      query: (params) => ({ url: "/orders", params: { ...params } }),
      providesTags: ["Order"],
    }),
    getOrder: build.query<Order, string>({
      query: (id) => ({ url: `/orders/${id}` }),
      providesTags: ["Order"],
    }),
    /**
     * `key` is the Idempotency-Key. Sending the same key again returns the order that was
     * already placed, so a retry after a lost answer can never create a second order.
     */
    placeOrder: build.mutation<Order, { addressId: string; key: string }>({
      query: ({ addressId, key }) => ({
        url: "/orders",
        method: "POST",
        body: { address_id: addressId },
        headers: { "Idempotency-Key": key },
      }),
      // Stock went down and the cart was emptied.
      invalidatesTags: ["Cart", "Order", "Product"],
    }),
    cancelOrder: build.mutation<Order, string>({
      query: (id) => ({ url: `/orders/${id}/cancel`, method: "POST" }),
      // The stock goes back to the shop.
      invalidatesTags: ["Order", "Product"],
    }),
  }),
});

export const {
  useGetOrdersQuery,
  useGetOrderQuery,
  usePlaceOrderMutation,
  useCancelOrderMutation,
} = ordersApi;
