import { useState } from "react";
import { useAskSupportMutation } from "@/features/support-chat/api";
import type { ApiError } from "@/types/api";

export type ChatMessage = { from: "customer" | "support"; text: string };

type EventData = { text: string; answer: string; message: string; run_id: string };

/**
 * The conversation with the AI service. It lives only in this hook, so when the customer
 * logs out and the chat disappears, its messages are gone too.
 */
export function useSupportChat() {
  const [conversationId] = useState(() => crypto.randomUUID());
  const [messages, setMessages] = useState<ChatMessage[]>([]);
  const [runId, setRunId] = useState<string | null>(null); // the run that waits for a yes or no
  const [askSupport, { isLoading }] = useAskSupportMutation();

  async function send(text: string, body: Parameters<typeof askSupport>[0]["body"]) {
    const showAnswer = (answer: string) =>
      setMessages((all) => [...all.slice(0, -1), { from: "support", text: answer }]);

    setRunId(null);
    setMessages((all) => [
      ...all,
      { from: "customer", text },
      { from: "support", text: "One moment…" },
    ]);

    let answer = "";
    const result = await askSupport({
      conversationId,
      body,
      onEvent: (name, eventData) => {
        const data = eventData as EventData;
        if (name === "token") {
          answer += data.text;
          showAnswer(answer);
        } else if (name === "step") {
          answer = ""; // the text before a step was not the final answer
          showAnswer(`${data.text}…`);
        } else if (name === "done") {
          showAnswer(data.answer);
        } else {
          showAnswer(data.message); // approval_required, blocked or error
          if (name === "approval_required") setRunId(data.run_id);
        }
      },
    });
    if (result.error) showAnswer((result.error as ApiError).message);
  }

  return {
    messages,
    isSending: isLoading,
    onSend: (text: string) => void send(text, { question: text }),
    onApprove: runId
      ? () => void send("Approve", { run_id: runId, decision: "approve" })
      : undefined,
    onReject: runId ? () => void send("Reject", { run_id: runId, decision: "reject" }) : undefined,
  };
}
