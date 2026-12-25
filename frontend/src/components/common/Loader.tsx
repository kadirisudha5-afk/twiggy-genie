import { Loader2 } from "lucide-react";

export function Loader({ label = "Loading..." }: { label?: string }) {
  return (
    <div className="flex flex-col items-center justify-center gap-2 py-10 text-stone-500">
      <Loader2 className="h-6 w-6 animate-spin text-orange-600" />
      <p className="text-sm font-medium">{label}</p>
    </div>
  );
}
