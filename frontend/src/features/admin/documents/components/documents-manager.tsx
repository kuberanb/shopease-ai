"use client";

import { Trash2 } from "lucide-react";
import { useState } from "react";
import { toast } from "sonner";
import { Badge } from "@/components/ui/badge";
import { Button } from "@/components/ui/button";
import { ConfirmDialog } from "@/components/ui/confirm-dialog";
import { EmptyState } from "@/components/ui/empty-state";
import { ErrorState } from "@/components/ui/error-state";
import { PageHeader } from "@/components/ui/page-header";
import { ResponsiveTable, type Column } from "@/components/ui/responsive-table";
import { Skeleton } from "@/components/ui/skeleton";
import { useDeleteDocumentMutation, useGetDocumentsQuery } from "@/features/admin/documents/api";
import { DocumentUpload } from "@/features/admin/documents/components/document-upload";
import { DOC_TYPE_LABELS } from "@/features/admin/documents/labels";
import type { RagDocument } from "@/features/admin/documents/types";
import { formatDateTime } from "@/lib/dates";
import type { ApiError } from "@/types/api";

const STATUS = {
  pending: { label: "Waiting", tone: "neutral" },
  processing: { label: "Processing", tone: "warning" },
  completed: { label: "Ready", tone: "success" },
  failed: { label: "Failed", tone: "danger" },
} as const;

/** The policy documents that the AI assistant answers from. */
export function DocumentsManager() {
  // The AI service processes an upload in the background. Ask again until it is done.
  const [pollingInterval, setPollingInterval] = useState(0);
  const { data, error, refetch } = useGetDocumentsQuery(undefined, { pollingInterval });
  const busy = data?.items.some(({ status }) => status === "pending" || status === "processing");
  const nextInterval = busy ? 3000 : 0;
  if (nextInterval !== pollingInterval) setPollingInterval(nextInterval);

  const [removeDocument, { isLoading: removing }] = useDeleteDocumentMutation();
  const [deleting, setDeleting] = useState<RagDocument | null>(null);

  async function onDelete() {
    if (!deleting) return;
    try {
      await removeDocument(deleting.id).unwrap();
      toast.success("Document deleted");
    } catch (caught) {
      toast.error("Could not delete the document", { description: (caught as ApiError).message });
    }
    setDeleting(null);
  }

  const columns: Column<RagDocument>[] = [
    {
      header: "File",
      cell: (document) => <span className="font-medium break-all">{document.filename}</span>,
    },
    {
      header: "Policy type",
      cell: (document) => (document.doc_type ? DOC_TYPE_LABELS[document.doc_type] : "None"),
    },
    {
      header: "Status",
      cell: (document) => (
        <Badge tone={STATUS[document.status].tone}>{STATUS[document.status].label}</Badge>
      ),
    },
    { header: "Uploaded", cell: (document) => formatDateTime(document.created_at) },
    {
      header: "Actions",
      className: "text-right",
      cell: (document) => (
        <Button
          variant="ghost"
          size="icon"
          aria-label={`Delete ${document.filename}`}
          onClick={() => setDeleting(document)}
        >
          <Trash2 className="size-4" aria-hidden="true" />
        </Button>
      ),
    },
  ];

  return (
    <>
      <PageHeader
        title="Documents"
        description="The AI assistant answers customer questions from these documents."
      />
      <DocumentUpload />
      {error ? (
        <ErrorState error={error as ApiError} onRetry={() => void refetch()} />
      ) : !data ? (
        <Skeleton className="h-48" />
      ) : data.items.length === 0 ? (
        <EmptyState title="No documents yet" description="Upload the first one above." />
      ) : (
        <ResponsiveTable
          columns={columns}
          rows={data.items}
          rowKey={(document) => document.id}
          caption="Documents"
        />
      )}

      <ConfirmDialog
        open={deleting !== null}
        onOpenChange={(open) => !open && setDeleting(null)}
        title="Delete this document?"
        description={`The assistant can no longer use ${deleting?.filename ?? "it"} for its answers.`}
        confirmLabel="Delete document"
        danger
        loading={removing}
        onConfirm={() => void onDelete()}
      />
    </>
  );
}
