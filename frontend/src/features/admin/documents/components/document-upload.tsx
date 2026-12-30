"use client";

import { Upload } from "lucide-react";
import { useRef, useState } from "react";
import { toast } from "sonner";
import { Alert } from "@/components/ui/alert";
import { Button } from "@/components/ui/button";
import { SelectField } from "@/components/ui/field";
import { Card } from "@/components/ui/page-header";
import { useUploadDocumentMutation } from "@/features/admin/documents/api";
import { DOC_TYPE_LABELS } from "@/features/admin/documents/labels";
import type { DocType } from "@/features/admin/documents/types";
import type { ApiError } from "@/types/api";

// The same limits as the AI service, which checks them again.
const MAX_BYTES = 20 * 1024 * 1024;
const EXTENSIONS = [".pdf", ".docx", ".txt", ".csv"];

export function DocumentUpload() {
  const [upload, { isLoading }] = useUploadDocumentMutation();
  const [docType, setDocType] = useState<DocType | "">("");
  const [problem, setProblem] = useState<string | null>(null);
  const fileInput = useRef<HTMLInputElement>(null);

  async function onUpload() {
    const file = fileInput.current?.files?.[0];
    if (!file) return setProblem("Choose a file first.");
    // By extension, because browsers disagree about the type of a CSV file.
    if (!EXTENSIONS.some((extension) => file.name.toLowerCase().endsWith(extension)))
      return setProblem("Choose a PDF, DOCX, TXT or CSV file.");
    if (file.size > MAX_BYTES) return setProblem("The file is larger than 20 MB.");
    setProblem(null);
    try {
      await upload({ file, docType }).unwrap();
      toast.success("Document uploaded. It is ready in a moment.");
      setDocType("");
      if (fileInput.current) fileInput.current.value = "";
    } catch (caught) {
      setProblem((caught as ApiError).message);
    }
  }

  return (
    <Card className="mb-6 space-y-4">
      {problem ? <Alert tone="danger">{problem}</Alert> : null}
      <div className="space-y-1.5">
        <label htmlFor="document-file" className="block text-sm font-medium">
          New document (PDF, DOCX, TXT or CSV, up to 20 MB)
        </label>
        <input
          ref={fileInput}
          id="document-file"
          type="file"
          accept={EXTENSIONS.join(",")}
          className="block w-full text-sm file:mr-3 file:min-h-11 file:rounded-control file:border-0 file:bg-muted file:px-4 file:font-medium"
        />
      </div>
      <SelectField
        label="Policy type"
        className="sm:w-60"
        value={docType}
        onChange={(event) => setDocType(event.target.value as DocType | "")}
      >
        <option value="">None</option>
        {Object.entries(DOC_TYPE_LABELS).map(([value, label]) => (
          <option key={value} value={value}>
            {label}
          </option>
        ))}
      </SelectField>
      <Button loading={isLoading} onClick={() => void onUpload()}>
        <Upload className="size-4" aria-hidden="true" />
        Upload document
      </Button>
    </Card>
  );
}
