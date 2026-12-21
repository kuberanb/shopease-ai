import { api } from "@/store/api";
import type { Cart } from "@/types/cart";

export const cartApi = api.injectEndpoints({
  endpoints: (build) => ({
    getCart: build.query<Cart, void>({
      query: () => ({ url: "/cart" }),
      providesTags: ["Cart"],
    }),

    /** Sets (does not add to) the quantity. The API answers with the whole cart. */
    setCartQuantity: build.mutation<Cart, { productId: string; quantity: number }>({
      query: ({ productId, quantity }) => ({
        url: `/cart/items/${productId}`,
        method: "PUT",
        body: { quantity },
      }),
      async onQueryStarted({ productId, quantity }, { dispatch, queryFulfilled }) {
        // Optimistic: show the new quantity at once. Only the number, never a price or a total.
        const preview = dispatch(
          cartApi.util.updateQueryData("getCart", undefined, (cart) => {
            const item = cart.items.find((line) => line.product_id === productId);
            if (item) item.quantity = quantity;
          }),
        );
        try {
          const { data } = await queryFulfilled;
          // The real cart, with the totals calculated by the API.
          dispatch(cartApi.util.updateQueryData("getCart", undefined, () => data));
        } catch {
          preview.undo();
        }
      },
    }),

    // These two answer with null, not with a cart, so the cart is loaded again.
    removeCartItem: build.mutation<null, string>({
      query: (productId) => ({ url: `/cart/items/${productId}`, method: "DELETE" }),
      invalidatesTags: ["Cart"],
    }),
    emptyCart: build.mutation<null, void>({
      query: () => ({ url: "/cart", method: "DELETE" }),
      invalidatesTags: ["Cart"],
    }),
  }),
});

export const {
  useGetCartQuery,
  useSetCartQuantityMutation,
  useRemoveCartItemMutation,
  useEmptyCartMutation,
} = cartApi;
