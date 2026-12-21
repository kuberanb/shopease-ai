import type { Metadata } from "next";
import { CategoriesManager } from "@/features/admin/categories/components/categories-manager";

export const metadata: Metadata = { title: "Categories", robots: { index: false } };

export default function AdminCategoriesPage() {
  return <CategoriesManager />;
}
