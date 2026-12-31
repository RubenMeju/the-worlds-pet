import { useEffect, useRef } from "react";

export interface ChatMessage {
  id: string | number;
  role: "user" | "pet";
  text: string;
  chip?: string;
  /** Burbuja de error local (fallo de envío); puede ofrecer reintento. */
  error?: boolean;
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
  /** Muestra la burbuja «escribiendo» de Meli con puntos animados. */
  pending?: boolean;
  pendingLabel?: string;
  /** Texto del botón reintentar dentro de una burbuja de error. */
  retryLabel?: string;
  onRetry?: () => void;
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
  pending = false,
  pendingLabel,
  retryLabel,
  onRetry,
}: ChatTranscriptProps) {
  const listRef = useRef<HTMLOListElement | null>(null);

  useEffect(() => {
    const list = listRef.current;
    if (list) list.scrollTop = list.scrollHeight;
  }, [messages, pending]);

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
            <li
              key={message.id}
              className={`msg msg-${message.role}${message.error ? " msg-error" : ""}`}
              role={message.error ? "alert" : undefined}
            >
              {message.chip && (
                <span className="outcome-chip">{message.chip}</span>
              )}{" "}
              <span dir="auto">{message.text}</span>
              {message.error && onRetry && (
                <button
                  type="button"
                  className="msg-retry"
                  onClick={onRetry}
                >
                  {retryLabel}
                </button>
              )}
            </li>
          ))
        )}
        {pending && (
          <li className="msg msg-pet msg-pending" role="status" aria-live="polite">
            <span className="typing-dots" aria-hidden="true">
              <i />
              <i />
              <i />
            </span>
            {pendingLabel && <span>{pendingLabel}</span>}
          </li>
        )}
      </ol>
    </section>
  );
}
