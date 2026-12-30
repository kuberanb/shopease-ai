import { createSlice } from "@reduxjs/toolkit";

const initialState = { open: false };

/** Is the chat window open? Logging out closes it (see session-listener.ts). */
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
    chatReset: () => initialState,
  },
});

export const { chatOpened, chatClosed, chatReset } = supportChatSlice.actions;
export const supportChatReducer = supportChatSlice.reducer;
