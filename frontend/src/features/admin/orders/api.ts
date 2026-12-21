import { api } from "@/store/api";
import type { ListParams, Page } from "@/types/api";
import type { AdminOrder, AdminOrderListItem, OrderStatus } from "@/types/order";

export type AdminOrderFilters = ListParams & {
  status?: OrderStatus;
  order_number?: string;
  /** ISO time with a Z. Included. */
  date_from?: string;
  /** ISO time with a Z. NOT included. */
  date_to?: string;
};

export const adminOrdersApi = api.injectEndpoints({
  endpoints: (build) => ({
    getAdminOrders: build.query<Page<AdminOrderListItem>, AdminOrderFilters>({
      query: (filters) => ({ url: "/admin/orders", params: { ...filters } }),
      providesTags: ["Order"],
    }),
    getAdminOrder: build.query<AdminOrder, string>({
      query: (id) => ({ url: `/admin/orders/${id}` }),
      providesTags: ["Order"],
    }),
    updateOrderStatus: build.mutation<
      AdminOrder,
      { id: string; status: Exclude<OrderStatus, "pending">; note?: string }
    >({
      query: ({ id, status, note }) => ({
        url: `/admin/orders/${id}/status`,
        method: "PATCH",
        body: note ? { status, note } : { status },
      }),
      // A cancelled order puts its items back in stock.
      invalidatesTags: ["Order", "Product"],
    }),
  }),
});

export const { useGetAdminOrdersQuery, useGetAdminOrderQuery, useUpdateOrderStatusMutation } =
  adminOrdersApi;
