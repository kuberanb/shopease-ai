import type { Metadata } from "next";
import { DocumentsManager } from "@/features/admin/documents/components/documents-manager";

export const metadata: Metadata = { title: "Documents", robots: { index: false } };

export default function AdminDocumentsPage() {
  return <DocumentsManager />;
}
