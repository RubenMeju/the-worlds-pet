import { useEffect, useRef } from "react";

export interface ChatMessage {
  id: string | number;
  role: "user" | "pet";
  text: string;
  chip?: string;
}

/** Idea de arranque para el chat vacío: la etiqueta se muestra en un botón y
 *  `text` es lo que se vuelca en el composer al pulsarlo (sin enviar). */
export interface ChatSuggestion {
  label: string;
  text: string;
}

interface ChatTranscriptProps {
  messages: ChatMessage[];
  emptyText: string;
  label: string;
  suggestions?: ChatSuggestion[];
  suggestionsLabel?: string;
  onSuggestion?: (text: string) => void;
}

/**
 * Historial de la sesión (solo memoria React: al recargar se vacía, el
 * conocimiento de la mascota vive en PostgreSQL y no se toca aquí).
 */
export function ChatTranscript({
  messages,
  emptyText,
  label,
  suggestions,
  suggestionsLabel,
  onSuggestion,
}: ChatTranscriptProps) {
  const listRef = useRef<HTMLOListElement | null>(null);

  useEffect(() => {
    const list = listRef.current;
    if (list) list.scrollTop = list.scrollHeight;
  }, [messages]);

  const showSuggestions =
    messages.length === 0 && !!onSuggestion && !!suggestions && suggestions.length > 0;

  return (
    <section className="panel transcript-panel" aria-label={label}>
      <ol ref={listRef} className="transcript" aria-live="polite">
        {messages.length === 0 ? (
          <li className="transcript-empty">
            {emptyText}
            {showSuggestions && (
              <div
                className="transcript-suggestions"
                role="group"
                aria-label={suggestionsLabel}
              >
                {suggestions.map((suggestion) => (
                  <button
                    key={`${suggestion.label}:${suggestion.text}`}
                    type="button"
                    onClick={() => onSuggestion(suggestion.text)}
                  >
                    {suggestion.label}
                  </button>
                ))}
              </div>
            )}
          </li>
        ) : (
          messages.map((message) => (
            <li key={message.id} className={`msg msg-${message.role}`}>
              {message.chip && (
                <span className="outcome-chip">{message.chip}</span>
              )}{" "}
              <span dir="auto">{message.text}</span>
            </li>
          ))
        )}
      </ol>
    </section>
  );
}
