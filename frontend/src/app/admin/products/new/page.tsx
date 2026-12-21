import type { Metadata } from "next";
import { PageHeader } from "@/components/ui/page-header";
import { ProductForm } from "@/features/admin/products/components/product-form";

export const metadata: Metadata = { title: "New product", robots: { index: false } };

export default function NewProductPage() {
  return (
    <>
      <PageHeader title="New product" description="Add images after saving." />
      <ProductForm />
    </>
  );
}
