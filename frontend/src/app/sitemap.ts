import type { MetadataRoute } from "next";
import { connection } from "next/server";
import { getCategories, getProductPage } from "@/lib/catalog";
import { config } from "@/lib/config";

/** The home page, the categories and the first products. A down API gives a shorter list. */
export default async function sitemap(): Promise<MetadataRoute.Sitemap> {
  await connection(); // built when asked, not while building the website
  const entries: MetadataRoute.Sitemap = [
    { url: config.siteUrl },
    { url: `${config.siteUrl}/products` },
  ];
  try {
    const [categories, products] = await Promise.all([
      getCategories(),
      getProductPage({ page_size: 100 }),
    ]);
    entries.push(
      ...categories.map((category) => ({ url: `${config.siteUrl}/categories/${category.slug}` })),
      ...products.items.map((product) => ({ url: `${config.siteUrl}/products/${product.slug}` })),
    );
  } catch {
    // The catalog is not available now. The basic entries are still correct.
  }
  return entries;
}
