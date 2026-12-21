import { createSlice, type PayloadAction } from "@reduxjs/toolkit";

export type ChatMessage = {
  id: string;
  from: "customer" | "support";
  text: string;
};

type SupportChatState = {
  open: boolean;
  messages: ChatMessage[];
};

const initialState: SupportChatState = { open: false, messages: [] };

/**
 * Only what the chat window shows. Messages are never saved in the browser,
 * and logging out empties them (see session-listener.ts).
 */
const supportChatSlice = createSlice({
  name: "supportChat",
  initialState,
  reducers: {
    chatOpened(state) {
      state.open = true;
    },
    chatClosed(state) {
      state.open = false;
    },
    messageAdded(state, action: PayloadAction<ChatMessage>) {
      state.messages.push(action.payload);
    },
    chatReset: () => initialState,
  },
});

export const { chatOpened, chatClosed, messageAdded, chatReset } = supportChatSlice.actions;
export const supportChatReducer = supportChatSlice.reducer;
