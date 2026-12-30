import { config } from "@/lib/config";
import type { OnStreamEvent } from "@/lib/api-client";
import { api } from "@/store/api";

type SupportRequest = {
  conversationId: string;
  body: { question: string } | { run_id: string; decision: "approve" | "reject" };
  /** The answer arrives here, event by event. The events are listed in the AI service's README. */
  onEvent: OnStreamEvent;
};

export const supportChatApi = api.injectEndpoints({
  endpoints: (build) => ({
    askSupport: build.mutation<null, SupportRequest>({
      query: ({ conversationId, body, onEvent }) => ({
        baseUrl: config.aiApiBase,
        plain: true,
        url: `/ask/${conversationId}${"decision" in body ? "/approval" : ""}`,
        method: "POST",
        body,
        onEvent,
      }),
      // An approved cancellation changes the order, and its stock goes back to the shop.
      invalidatesTags: (_result, _error, { body }) =>
        "decision" in body ? ["Order", "Product"] : [],
    }),
  }),
});

export const { useAskSupportMutation } = supportChatApi;
