import { connection } from "next/server";
import { ServerErrorState } from "@/components/ui/server-error-state";
import { ProductGrid } from "@/features/catalog/components/product-card";
import { ProductPages } from "@/features/catalog/components/product-pages";
import { PAGE_SIZE } from "@/features/catalog/filters";
import { getProductPage } from "@/lib/catalog";

/**
 * The first page of a list without filters, drawn on the server and cached. With filters, or
 * from page 2 on, ProductBrowser loads the list in the browser instead.
 */
export async function FirstPage({ category }: { category?: string }) {
  await connection(); // read at request time, so the build does not need the API
  let page;
  try {
    page = await getProductPage({ category, page_size: PAGE_SIZE });
  } catch {
    return <ServerErrorState />;
  }
  if (page.items.length === 0) return <p className="text-foreground-muted">No products yet.</p>;
  return (
    <>
      <p className="mb-3 text-sm text-foreground-muted">{page.total} products</p>
      <ProductGrid products={page.items} />
      <ProductPages page={page.page} pageSize={page.page_size} total={page.total} />
    </>
  );
}
