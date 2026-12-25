import { create } from "zustand";
import type { ChatMessageItem } from "../types/api";

interface ChatState {
  sessionId: string | null;
  messages: ChatMessageItem[];
  isSending: boolean;
  setSessionId: (sessionId: string | null) => void;
  addMessage: (msg: ChatMessageItem) => void;
  updateMessage: (id: string, updater: (prev: ChatMessageItem) => Partial<ChatMessageItem>) => void;
  setSending: (sending: boolean) => void;
  clearMessages: () => void;
}

const WELCOME_MESSAGE: ChatMessageItem = {
  id: "welcome-msg",
  role: "assistant",
  timestamp: new Date().toISOString(),
  content:
    "Hi! I'm **Twiggy Genie** — *Your Food. Your Genie. One Conversation Away.*\n\n" +
    "I connect directly to the **Twiggy MCP Server** (`/mcp`) over authenticated Streamable HTTP with all 8 tools. " +
    "Ask me in natural language (e.g. *\"Order something spicy under ₹300 that arrives in 30 minutes, no peanuts, I'm vegetarian\"*), " +
    "modify quantities across turns (*\"make it two\"*), preview your order, confirm, and track delivery live.",
};

export const useChatStore = create<ChatState>((set) => ({
  sessionId: null,
  messages: [WELCOME_MESSAGE],
  isSending: false,

  setSessionId: (sessionId) => set({ sessionId }),

  addMessage: (msg) =>
    set((state) => ({ messages: [...state.messages, msg] })),

  updateMessage: (id, updater) =>
    set((state) => ({
      messages: state.messages.map((m) =>
        m.id === id ? { ...m, ...updater(m) } : m
      ),
    })),

  setSending: (sending) => set({ isSending: sending }),

  clearMessages: () =>
    set({
      sessionId: null,
      messages: [{ ...WELCOME_MESSAGE, timestamp: new Date().toISOString() }],
    }),
}));
