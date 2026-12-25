import { useEffect, useRef } from "react";
import { useSearchParams } from "react-router-dom";
import { useQueryClient } from "@tanstack/react-query";
import { RotateCcw, Sparkles } from "lucide-react";
import { useChatStore } from "../../store/chatStore";
import { streamGenieChat } from "../../services/chatService";
import { CART_QUERY_KEY, ORDERS_QUERY_KEY } from "../../hooks/useCart";
import { MessageList } from "./MessageList";
import { ChatInput } from "./ChatInput";
import { SuggestedPrompts } from "./SuggestedPrompts";

export function ChatWindow() {
  const {
    sessionId,
    messages,
    isSending,
    setSessionId,
    addMessage,
    updateMessage,
    setSending,
    clearMessages,
  } = useChatStore();
  const queryClient = useQueryClient();
  const [searchParams, setSearchParams] = useSearchParams();
  const dispatchedPromptRef = useRef<string | null>(null);

  const handleSend = async (text: string) => {
    addMessage({
      id: `user_${Date.now()}`,
      role: "user",
      content: text,
      timestamp: new Date().toISOString(),
    });

    const assistantId = `assistant_${Date.now()}`;
    addMessage({
      id: assistantId,
      role: "assistant",
      content: "",
      streaming: true,
      toolTraces: [],
      timestamp: new Date().toISOString(),
    });

    setSending(true);
    try {
      const { cartOrOrderMutated } = await streamGenieChat(text, sessionId, {
        onSession: (sid) => setSessionId(sid),
        onToolCall: (toolName, args) => {
          updateMessage(assistantId, (prev) => ({
            toolTraces: [
              ...(prev.toolTraces || []),
              {
                id: `pending_${toolName}_${Date.now()}`,
                toolName,
                status: "running",
                args,
                summary: `Calling ${toolName} via MCP...`,
                timestamp: new Date().toISOString(),
              },
            ],
          }));
        },
        onToolResult: (trace) => {
          updateMessage(assistantId, (prev) => {
            const existing = [...(prev.toolTraces || [])];
            const runningIdx = existing.findIndex(
              (t) => t.status === "running" && t.toolName === trace.toolName
            );
            if (runningIdx >= 0) {
              existing[runningIdx] = trace;
            } else {
              existing.push(trace);
            }
            return { toolTraces: existing };
          });
        },
        onToken: (chunk) => {
          updateMessage(assistantId, (prev) => ({
            content: prev.content + chunk,
          }));
        },
        onState: (payload) => {
          updateMessage(assistantId, () => payload);
        },
        onDone: () => {
          updateMessage(assistantId, () => ({ streaming: false }));
        },
      });

      if (cartOrOrderMutated) {
        await queryClient.invalidateQueries({ queryKey: CART_QUERY_KEY });
        await queryClient.invalidateQueries({ queryKey: ORDERS_QUERY_KEY });
      }
    } catch (err) {
      const msg = err instanceof Error ? err.message : "Failed to reach Genie AI Agent.";
      updateMessage(assistantId, () => ({
        content: `**Connection / Guardrail Error:** ${msg}`,
        streaming: false,
      }));
    } finally {
      setSending(false);
    }
  };

  useEffect(() => {
    const promptParam = searchParams.get("prompt");
    if (promptParam && dispatchedPromptRef.current !== promptParam && !isSending) {
      dispatchedPromptRef.current = promptParam;
      const next = new URLSearchParams(searchParams);
      next.delete("prompt");
      setSearchParams(next, { replace: true });
      void handleSend(promptParam);
    }
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [searchParams, isSending]);

  return (
    <div className="flex h-[calc(100vh-10rem)] min-h-[520px] flex-col overflow-hidden rounded-2xl border border-stone-200 bg-stone-50 shadow-xs">
      <div className="flex items-center justify-between border-b border-stone-200 bg-white px-4 py-3">
        <div className="flex items-center gap-2">
          <Sparkles className="h-4 w-4 text-orange-600" />
          <h1 className="text-sm font-bold text-stone-900">Genie Assistant</h1>
          <span className="rounded-full bg-emerald-100 px-2 py-0.5 text-[11px] font-semibold text-emerald-800">
            MCP Streamable HTTP Connected
          </span>
        </div>
        <button
          type="button"
          onClick={clearMessages}
          className="inline-flex items-center gap-1 rounded-lg px-2.5 py-1 text-xs font-medium text-stone-600 hover:bg-stone-100"
        >
          <RotateCcw className="h-3.5 w-3.5" />
          New Chat
        </button>
      </div>

      <MessageList messages={messages} isSending={isSending} />

      <div className="border-t border-stone-200 bg-stone-50/90 px-3 py-2">
        <SuggestedPrompts onSelect={(p) => void handleSend(p)} disabled={isSending} />
      </div>

      <ChatInput onSend={(text) => void handleSend(text)} disabled={isSending} />
    </div>
  );
}
