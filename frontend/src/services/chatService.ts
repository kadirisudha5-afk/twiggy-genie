import { getStoredToken } from "./apiClient";
import type {
  ChatMessageItem,
  ToolCallTraceEntry,
} from "../types/api";

export interface StreamCallbacks {
  onSession?: (sessionId: string) => void;
  onToolCall?: (toolName: ToolCallTraceEntry["toolName"], args: Record<string, unknown>) => void;
  onToolResult?: (trace: ToolCallTraceEntry) => void;
  onToken?: (textChunk: string) => void;
  onState?: (payload: Partial<ChatMessageItem>) => void;
  onDone?: (meta: { session_id: string; message_id: string; provider: string }) => void;
}

const MUTATING_TOOLS = new Set(["add_to_cart", "place_order", "cancel_order"]);

export async function streamGenieChat(
  message: string,
  sessionId: string | null,
  callbacks: StreamCallbacks
): Promise<{ cartOrOrderMutated: boolean }> {
  const token = getStoredToken();
  const baseUrl = import.meta.env.DEV
    ? ""
    : import.meta.env.VITE_API_BASE_URL || "http://127.0.0.1:8000";

  const response = await fetch(`${baseUrl}/api/v1/chat/stream`, {
    method: "POST",
    headers: {
      "Content-Type": "application/json",
      ...(token ? { Authorization: `Bearer ${token}` } : {}),
    },
    body: JSON.stringify({ message, session_id: sessionId }),
  });

  if (!response.ok || !response.body) {
    let detail = `Chat request failed (${response.status})`;
    try {
      const errJson = await response.json();
      if (errJson?.detail) detail = errJson.detail;
    } catch {
      // ignore parse failure
    }
    throw new Error(detail);
  }

  const reader = response.body.getReader();
  const decoder = new TextDecoder();
  let buffer = "";
  let cartOrOrderMutated = false;

  const processBlock = (block: string) => {
    const lines = block.split(/\r?\n/);
    let eventName = "message";
    const dataLines: string[] = [];
    for (const line of lines) {
      if (line.startsWith("event:")) {
        eventName = line.slice(6).trim();
      } else if (line.startsWith("data:")) {
        dataLines.push(line.slice(5).trim());
      }
    }
    if (dataLines.length === 0) return;
    const rawData = dataLines.join("\n");
    let parsed: Record<string, unknown>;
    try {
      parsed = JSON.parse(rawData);
    } catch {
      return;
    }

    if (eventName === "session" && typeof parsed.session_id === "string") {
      callbacks.onSession?.(parsed.session_id);
    } else if (eventName === "tool_call") {
      const toolName = parsed.toolName as ToolCallTraceEntry["toolName"];
      callbacks.onToolCall?.(toolName, (parsed.args as Record<string, unknown>) || {});
    } else if (eventName === "tool_result") {
      const trace = parsed as unknown as ToolCallTraceEntry;
      if (trace.status === "success" && MUTATING_TOOLS.has(trace.toolName)) {
        cartOrOrderMutated = true;
      }
      callbacks.onToolResult?.(trace);
    } else if (eventName === "token" && typeof parsed.text === "string") {
      callbacks.onToken?.(parsed.text);
    } else if (eventName === "state") {
      callbacks.onState?.(parsed as Partial<ChatMessageItem>);
    } else if (eventName === "done") {
      callbacks.onDone?.(parsed as { session_id: string; message_id: string; provider: string });
    }
  };

  while (true) {
    const { done, value } = await reader.read();
    if (done) break;
    buffer += decoder.decode(value, { stream: true });
    const parts = buffer.split(/\r?\n\r?\n/);
    buffer = parts.pop() || "";
    for (const part of parts) {
      if (part.trim()) processBlock(part);
    }
  }
  if (buffer.trim()) {
    processBlock(buffer);
  }

  return { cartOrOrderMutated };
}
