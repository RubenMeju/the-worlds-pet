import { useEffect, useRef } from "react";

export interface ChatMessage {
  id: string | number;
  role: "user" | "pet";
  text: string;
  chip?: string;
}

interface ChatTranscriptProps {
  messages: ChatMessage[];
  emptyText: string;
  label: string;
}

/**
 * Historial de la sesión (solo memoria React: al recargar se vacía, el
 * conocimiento de la mascota vive en PostgreSQL y no se toca aquí).
 */
export function ChatTranscript({ messages, emptyText, label }: ChatTranscriptProps) {
  const listRef = useRef<HTMLOListElement | null>(null);

  useEffect(() => {
    const list = listRef.current;
    if (list) list.scrollTop = list.scrollHeight;
  }, [messages]);

  return (
    <section className="panel transcript-panel" aria-label={label}>
      <ol ref={listRef} className="transcript" aria-live="polite">
        {messages.length === 0 ? (
          <li className="transcript-empty">{emptyText}</li>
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
