"use client";

import Link from "next/link";
import { Skeleton } from "@/components/ui/skeleton";
import { useGetAdminCategoriesQuery } from "@/features/admin/categories/api";
import { useGetAdminOrdersQuery } from "@/features/admin/orders/api";
import { useGetAdminProductsQuery } from "@/features/admin/products/api";
import { useGetAdminUsersQuery } from "@/features/admin/users/api";

/**
 * Counts only. The API has no statistics endpoint, so there is no revenue here. Every number is
 * the `total` of a list that is asked for with a page size of 1, which keeps the answers tiny.
 */
export function Dashboard() {
  const pending = useGetAdminOrdersQuery({ status: "pending", page_size: 1 });
  const orders = useGetAdminOrdersQuery({ page_size: 1 });
  const products = useGetAdminProductsQuery({ page_size: 1 });
  const outOfStock = useGetAdminProductsQuery({ in_stock: false, is_active: true, page_size: 1 });
  const categories = useGetAdminCategoriesQuery();
  const users = useGetAdminUsersQuery({ page_size: 1 });

  const cards = [
    {
      label: "Orders waiting for you",
      value: pending.data?.total,
      href: "/admin/orders?status=pending",
      loading: pending.isLoading,
    },
    {
      label: "All orders",
      value: orders.data?.total,
      href: "/admin/orders",
      loading: orders.isLoading,
    },
    {
      label: "Products",
      value: products.data?.total,
      href: "/admin/products",
      loading: products.isLoading,
    },
    {
      label: "Active products out of stock",
      value: outOfStock.data?.total,
      href: "/admin/products?in_stock=false",
      loading: outOfStock.isLoading,
    },
    {
      label: "Categories",
      value: categories.data?.total,
      href: "/admin/categories",
      loading: categories.isLoading,
    },
    { label: "Users", value: users.data?.total, href: "/admin/users", loading: users.isLoading },
  ];

  return (
    <ul className="grid gap-4 sm:grid-cols-2 xl:grid-cols-3">
      {cards.map((card) => (
        <li key={card.label}>
          <Link
            href={card.href}
            className="block rounded-card border border-border bg-surface p-5 shadow-card hover:border-primary"
          >
            <p className="text-sm text-foreground-muted">{card.label}</p>
            {card.loading ? (
              <Skeleton className="mt-2 h-9 w-16" />
            ) : (
              <p className="mt-1 text-3xl font-bold">{card.value ?? "–"}</p>
            )}
          </Link>
        </li>
      ))}
    </ul>
  );
}
