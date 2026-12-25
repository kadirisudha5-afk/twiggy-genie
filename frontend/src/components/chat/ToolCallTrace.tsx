import { useState } from "react";
import { CheckCircle2, ChevronDown, ChevronRight, Wrench, XCircle } from "lucide-react";
import type { ToolCallTraceEntry } from "../../types/api";

export function ToolCallTrace({ traces }: { traces: ToolCallTraceEntry[] }) {
  const [expanded, setExpanded] = useState(false);

  if (!traces.length) return null;

  return (
    <div className="mt-2 rounded-xl border border-stone-200 bg-stone-50 text-xs">
      <button
        type="button"
        onClick={() => setExpanded((v) => !v)}
        className="flex w-full items-center justify-between px-3 py-2 text-left font-medium text-stone-700 hover:bg-stone-100 rounded-xl"
      >
        <span className="inline-flex items-center gap-1.5">
          <Wrench className="h-3.5 w-3.5 text-orange-600" />
          Tool Trace ({traces.length} {traces.length === 1 ? "call" : "calls"})
        </span>
        {expanded ? <ChevronDown className="h-3.5 w-3.5" /> : <ChevronRight className="h-3.5 w-3.5" />}
      </button>

      {expanded && (
        <div className="space-y-2 border-t border-stone-200 p-2.5">
          {traces.map((trace) => (
            <div
              key={trace.id}
              className="rounded-lg border border-stone-200 bg-white p-2.5"
            >
              <div className="flex items-center justify-between gap-2">
                <span className="inline-flex items-center gap-1.5 font-mono font-semibold text-stone-900">
                  {trace.status === "success" ? (
                    <CheckCircle2 className="h-3.5 w-3.5 text-emerald-600" />
                  ) : (
                    <XCircle className="h-3.5 w-3.5 text-red-600" />
                  )}
                  {trace.toolName}
                </span>
                {trace.durationMs !== undefined && (
                  <span className="text-[11px] text-stone-400">{trace.durationMs}ms</span>
                )}
              </div>
              <p className="mt-1 text-stone-600">{trace.summary}</p>
              {trace.errorDetail && (
                <p className="mt-1 font-medium text-red-600">{trace.errorDetail}</p>
              )}
              <pre className="mt-1.5 overflow-x-auto rounded bg-stone-100 p-1.5 font-mono text-[11px] text-stone-700">
                {JSON.stringify(trace.args, null, 2)}
              </pre>
            </div>
          ))}
        </div>
      )}
    </div>
  );
}
