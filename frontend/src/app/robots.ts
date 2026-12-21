import type { MetadataRoute } from "next";
import { config } from "@/lib/config";

/** Keeps search engines out of private pages. This is not protection: the API is. */
export default function robots(): MetadataRoute.Robots {
  return {
    rules: {
      userAgent: "*",
      allow: "/",
      disallow: ["/admin", "/account", "/cart", "/checkout", "/login", "/register"],
    },
    sitemap: `${config.siteUrl}/sitemap.xml`,
  };
}
