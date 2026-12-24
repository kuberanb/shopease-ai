import type { DocType } from "@/features/admin/documents/types";

export const DOC_TYPE_LABELS: Record<DocType, string> = {
  return_refund: "Returns and refunds",
  cancellation: "Cancellation",
  cod: "Cash on delivery",
  shipping: "Shipping",
  faq: "FAQ",
};
