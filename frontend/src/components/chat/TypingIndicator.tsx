export function TypingIndicator() {
  return (
    <div className="flex items-center gap-2 text-xs text-stone-500">
      <span className="flex gap-1">
        <span className="h-2 w-2 animate-bounce rounded-full bg-orange-500 [animation-delay:-0.3s]" />
        <span className="h-2 w-2 animate-bounce rounded-full bg-orange-500 [animation-delay:-0.15s]" />
        <span className="h-2 w-2 animate-bounce rounded-full bg-orange-500" />
      </span>
      <span>Genie is consulting Twiggy Commerce...</span>
    </div>
  );
}
