import { createApi, type BaseQueryFn } from "@reduxjs/toolkit/query/react";
import { baseQuery, type RequestArgs } from "@/store/base-query";
import type { ApiError } from "@/types/api";

/**
 * What a cached answer is about. A change (a mutation) names the tags it makes outdated,
 * and every query that provides one of them loads again.
 *
 * Me        GET /users/me                  after a profile change, and after a 403
 * Cart      the cart                       after every cart change and checkout
 * Address   the address book               after every change (the default may move)
 * Order     orders, for customers and admins
 * Product   products, for customers and admins
 * Category  categories, for customers and admins
 * User      the user list of admins
 * Document  the documents of the AI service
 */
export const TAG_TYPES = [
  "Me",
  "Cart",
  "Address",
  "Order",
  "Product",
  "Category",
  "User",
  "Document",
] as const;

/** A 403 may mean the role was removed, so the profile is loaded again to find out. */
const baseQueryWithRoleCheck: BaseQueryFn<RequestArgs, unknown, ApiError> = async (
  args,
  queryApi,
  extraOptions,
) => {
  const result = await baseQuery(args, queryApi, extraOptions);
  if (result.error?.status === 403) queryApi.dispatch(api.util.invalidateTags(["Me"]));
  return result;
};

/**
 * The one base API. Every feature adds its endpoints with `api.injectEndpoints`
 * in its own api.ts. Never call createApi a second time.
 */
export const api = createApi({
  reducerPath: "api",
  baseQuery: baseQueryWithRoleCheck,
  tagTypes: TAG_TYPES,
  endpoints: () => ({}),
});
