import Link from "next/link";
import { connection } from "next/server";
import { getCategories } from "@/lib/catalog";
import type { Category } from "@/types/catalog";

/**
 * The categories, as links. A server component with cached data (see lib/catalog.ts).
 * If the API is down, the header simply has no category links. The shop still works.
 */
async function loadCategories(): Promise<Category[]> {
  // Without this, the build would call the API. The cache then works at request time.
  await connection();
  try {
    return await getCategories();
  } catch {
    return [];
  }
}

export async function CategoryLinks({ variant }: { variant: "desktop" | "mobile" }) {
  const categories = await loadCategories();
  if (categories.length === 0) return null;

  if (variant === "mobile") {
    return (
      <ul className="space-y-1">
        {categories.map((category) => (
          <li key={category.id}>
            <Link
              href={`/categories/${category.slug}`}
              className="flex min-h-11 items-center rounded-control px-3 hover:bg-muted"
            >
              {category.name}
            </Link>
          </li>
        ))}
      </ul>
    );
  }

  return (
    <ul className="flex gap-1 overflow-x-auto py-1 text-sm">
      {categories.map((category) => (
        <li key={category.id} className="shrink-0">
          <Link
            href={`/categories/${category.slug}`}
            className="inline-flex min-h-10 items-center rounded-control px-3 text-foreground-muted hover:bg-muted hover:text-foreground"
          >
            {category.name}
          </Link>
        </li>
      ))}
    </ul>
  );
}
