/** Money is always text, such as "499.90". Never turn it into a number. */
export type Money = string;

export type Category = {
  id: string;
  name: string;
  slug: string;
};

export type AdminCategory = Category & {
  is_active: boolean;
  created_at: string;
  updated_at: string;
};

export type ProductImage = {
  id: string;
  url: string;
  alt_text: string;
  position: number;
  width: number;
  height: number;
};

/** A product in a list. It has only the main image. */
export type ProductListItem = {
  id: string;
  name: string;
  slug: string;
  price: Money;
  in_stock: boolean;
  category_name: string;
  category_slug: string;
  image_url: string | null;
  image_alt_text: string | null;
};

/** A product page, with all images. */
export type Product = {
  id: string;
  name: string;
  slug: string;
  description: string;
  price: Money;
  in_stock: boolean;
  category_name: string;
  category_slug: string;
  images: ProductImage[];
};

export type AdminProductListItem = ProductListItem & {
  sku: string;
  stock: number;
  is_active: boolean;
  created_at: string;
  updated_at: string;
};

export type AdminProduct = Product & {
  category_id: string;
  sku: string;
  stock: number;
  is_active: boolean;
  created_at: string;
  updated_at: string;
};

export type ProductSort = "newest" | "price_low" | "price_high" | "name";

/** The filters of a product list. Anything left out is not sent to the API. */
export type ProductFilters = {
  search?: string;
  category?: string;
  min_price?: string;
  max_price?: string;
  in_stock?: boolean;
  sort?: ProductSort;
  page?: number;
  page_size?: number;
};
