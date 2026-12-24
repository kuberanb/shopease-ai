export type DocType = "return_refund" | "cancellation" | "cod" | "shipping" | "faq";

export type RagDocument = {
  id: string;
  filename: string;
  content_type: string;
  file_size: number;
  doc_type: DocType | null;
  status: "pending" | "processing" | "completed" | "failed";
  error_message: string | null;
  created_at: string;
  updated_at: string;
};
