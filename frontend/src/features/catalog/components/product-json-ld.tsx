import { config } from "@/lib/config";
import type { Product } from "@/types/catalog";

/**
 * Product data for search engines (schema.org). This is the ONE place that inserts HTML.
 * It is safe because the text is JSON, and every "<" is replaced, so the product data
 * can never close the script tag and add something of its own.
 */
export function ProductJsonLd({ product }: { product: Product }) {
  const data = {
    "@context": "https://schema.org",
    "@type": "Product",
    name: product.name,
    description: product.description.slice(0, 500),
    image: product.images.map((image) => image.url),
    offers: {
      "@type": "Offer",
      price: product.price,
      priceCurrency: config.currency,
      availability: product.in_stock
        ? "https://schema.org/InStock"
        : "https://schema.org/OutOfStock",
      url: `${config.siteUrl}/products/${product.slug}`,
    },
  };
  const json = JSON.stringify(data).replace(/</g, "\\u003c");
  return <script type="application/ld+json" dangerouslySetInnerHTML={{ __html: json }} />;
}
