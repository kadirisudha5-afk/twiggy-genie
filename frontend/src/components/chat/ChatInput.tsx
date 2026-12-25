import { useState, type FormEvent } from "react";
import { SendHorizontal } from "lucide-react";
import { Button } from "../common/Button";

export function ChatInput({
  onSend,
  disabled,
}: {
  onSend: (text: string) => void;
  disabled?: boolean;
}) {
  const [value, setValue] = useState("");

  const handleSubmit = (e: FormEvent) => {
    e.preventDefault();
    const trimmed = value.trim();
    if (!trimmed || disabled) return;
    onSend(trimmed);
    setValue("");
  };

  return (
    <form onSubmit={handleSubmit} className="flex items-center gap-2 border-t border-stone-200 bg-white p-3">
      <input
        type="text"
        value={value}
        disabled={disabled}
        onChange={(e) => setValue(e.target.value)}
        placeholder="Ask Genie... e.g. spicy under ₹300 in 30 minutes, no peanuts"
        className="flex-1 rounded-xl border border-stone-300 bg-stone-50 px-4 py-2.5 text-sm text-stone-900 placeholder:text-stone-400 focus:border-orange-500 focus:bg-white focus:outline-none focus:ring-2 focus:ring-orange-200"
      />
      <Button
        type="submit"
        disabled={disabled || !value.trim()}
        loading={disabled}
        icon={<SendHorizontal className="h-4 w-4" />}
      >
        Send
      </Button>
    </form>
  );
}
