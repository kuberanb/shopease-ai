import type { DocType, RagDocument } from "@/features/admin/documents/types";
import { config } from "@/lib/config";
import { api } from "@/store/api";

/** These endpoints belong to the AI service, not to the store API. */
const aiService = { baseUrl: config.aiApiBase, plain: true };

export const adminDocumentsApi = api.injectEndpoints({
  endpoints: (build) => ({
    /** The newest 100, the most the service returns at once. It sends no total for page buttons. */
    getDocuments: build.query<{ items: RagDocument[] }, void>({
      query: () => ({ ...aiService, url: "/documents", params: { limit: 100 } }),
      providesTags: ["Document"],
    }),
    uploadDocument: build.mutation<unknown, { file: File; docType: DocType | "" }>({
      query: ({ file, docType }) => {
        const formData = new FormData();
        formData.append("file", file);
        if (docType) formData.append("doc_type", docType);
        return { ...aiService, url: "/documents/upload", method: "POST", formData };
      },
      invalidatesTags: ["Document"],
    }),
    deleteDocument: build.mutation<null, string>({
      query: (id) => ({ ...aiService, url: `/documents/${id}`, method: "DELETE" }),
      invalidatesTags: ["Document"],
    }),
  }),
});

export const { useGetDocumentsQuery, useUploadDocumentMutation, useDeleteDocumentMutation } =
  adminDocumentsApi;
