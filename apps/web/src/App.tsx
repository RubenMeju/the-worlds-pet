import { useEffect, useRef, useState } from "react";
import type { FormEvent } from "react";
import {
  ApiTimeoutError,
  ApiUnavailableError,
  askPet,
  fetchHealth,
  fetchPet,
  getSessionRef,
  teachPet,
} from "./api/client.js";
import type {
  AskResponse,
  HealthResponse,
  PetState,
  TeachResponse,
} from "./api/types.js";
import { ChatTranscript, type ChatMessage } from "./components/ChatTranscript.js";
import { detectLocale, locales, type Locale } from "./i18n/locales.js";
import { PetViewport, type PetAction } from "./pet3d/PetViewport.js";

const API_URL = import.meta.env.VITE_API_URL ?? "http://127.0.0.1:8001";

const TRAIT_KEYS = [
  "curiosity",
  "sociability",
  "humor",
  "courage",
  "affection",
  "patience",
] as const;

type MoodKey = "moodNeutral" | "moodHappy" | "moodCurious" | "moodSleepy" | "moodSad";

const MOOD_KEYS: Record<string, MoodKey> = {
  neutral: "moodNeutral",
  happy: "moodHappy",
  curious: "moodCurious",
  sleepy: "moodSleepy",
  sad: "moodSad",
};

export function App() {
  const [locale, setLocale] = useState<Locale>(detectLocale);
  const strings = locales[locale];
  const [health, setHealth] = useState<HealthResponse | null>(null);
  const [pet, setPet] = useState<PetState | null>(null);
  const [failed, setFailed] = useState(false);
  const [action, setAction] = useState<PetAction>("idle");
  const [mode, setMode] = useState<"ask" | "teach">("ask");
  const [composerText, setComposerText] = useState("");
  const [busy, setBusy] = useState(false);
  const [messages, setMessages] = useState<ChatMessage[]>([]);
  const nextId = useRef(1);

  useEffect(() => {
    document.documentElement.lang = locale;
    document.documentElement.dir = "ltr"; // ES/EN; locales RTL ajustarán `dir` al añadirse (§14).
  }, [locale]);

  useEffect(() => {
    let cancelled = false;
    async function load() {
      try {
        const [healthJson, petJson] = await Promise.all([
          fetchHealth(API_URL),
          fetchPet(API_URL),
        ]);
        if (cancelled) return;
        setHealth(healthJson);
        setPet(petJson);
      } catch {
        if (!cancelled) setFailed(true);
      }
    }
    void load();
    return () => {
      cancelled = true;
    };
  }, []);

  function append(role: ChatMessage["role"], text: string, chip?: string) {
    const id = nextId.current++;
    setMessages((current) => [...current, { id, role, text, chip }]);
  }

  const outcomeLabel = (outcome: TeachResponse["outcome"]) =>
    outcome === "accepted"
      ? strings.outcomeAccepted
      : outcome === "duplicate"
        ? strings.outcomeDuplicate
        : outcome === "disputed"
          ? strings.outcomeDisputed
          : outcome === "pending_review"
            ? strings.outcomePending
            : strings.outcomeRejected;

  const askStatusLabel = (status: AskResponse["status"]) =>
    status === "known"
      ? strings.statusKnown
      : status === "disputed"
        ? strings.outcomeDisputed
        : status === "ambiguous"
          ? strings.statusAmbiguous
          : strings.statusUnknown;

  async function handleSubmit(event: FormEvent) {
    event.preventDefault();
    const text = composerText.trim();
    if (!text || busy) return;
    append("user", text);
    setComposerText("");
    setBusy(true);
    setAction("thinking");
    try {
      if (mode === "teach") {
        const result = await teachPet(API_URL, {
          text,
          language: locale,
          session_ref: getSessionRef(),
        });
        append("pet", result.pet_text, outcomeLabel(result.outcome));
        setAction(
          result.outcome === "accepted"
            ? "learn"
            : result.outcome === "duplicate"
              ? "happy"
              : result.outcome === "rejected"
                ? "idle"
                : "curious",
        );
      } else {
        const result = await askPet(API_URL, { question: text, language: locale });
        append("pet", result.pet_text, askStatusLabel(result.status));
        setAction(result.status === "known" ? "happy" : "curious");
      }
    } catch (error) {
      // 503 del backend (proveedor no disponible) no es un fallo de conexión:
      // se muestra el mensaje honesto del servidor tal cual.
      const text =
        error instanceof ApiUnavailableError
          ? error.serverMessage
          : error instanceof ApiTimeoutError
            ? strings.timeoutError
            : strings.networkError;
      append("pet", text, strings.errorShort);
      setAction("error");
    } finally {
      setBusy(false);
    }
  }

  const moodLabel = pet
    ? strings[MOOD_KEYS[pet.current_mood] ?? "moodNeutral"]
    : "";

  return (
    <main className="app">
      <header className="app-header">
        <h1>{strings.title}</h1>
        <p>{strings.subtitle}</p>

        {failed ? (
          <p className="status status-error" role="alert">
            {strings.error}
          </p>
        ) : (
          <ul className="status-list">
            <li>
              {strings.backend}:{" "}
              <strong>{health ? strings.ok : strings.loading}</strong>
            </li>
            <li>
              {strings.database}:{" "}
              <strong>
                {health ? (health.database === "ok" ? strings.ok : strings.errorShort) : "…"}
              </strong>
            </li>
            <li>
              {strings.aiProvider}: <strong>{health?.ai_provider ?? "…"}</strong>
            </li>
          </ul>
        )}
      </header>

      {pet && (
        <>
          <p className="shared-pet">
            <strong>{strings.sharedPet}</strong>
            <span>{strings.sharedPetHint}</span>
          </p>

          <PetViewport
            name={pet.name}
            mood={moodLabel}
            energy={pet.energy}
            action={action}
            placeholderNote={strings.placeholderNote}
          />

          <ChatTranscript
            messages={messages}
            emptyText={strings.transcriptEmpty}
            label={strings.conversation}
          />

          <section className="panel" aria-label={strings.conversation}>
            <form onSubmit={handleSubmit} className="interaction-form">
              <div className="mode-toggle" role="group" aria-label={strings.conversation}>
                <button
                  type="button"
                  aria-pressed={mode === "ask"}
                  className={mode === "ask" ? "mode-active" : ""}
                  onClick={() => setMode("ask")}
                >
                  {strings.modeAsk}
                </button>
                <button
                  type="button"
                  aria-pressed={mode === "teach"}
                  className={mode === "teach" ? "mode-active" : ""}
                  onClick={() => setMode("teach")}
                >
                  {strings.modeTeach}
                </button>
                <label>
                  {strings.language}
                  <select
                    value={locale}
                    onChange={(event) => setLocale(event.target.value as Locale)}
                  >
                    <option value="es">Español</option>
                    <option value="en">English</option>
                  </select>
                </label>
              </div>
              <p className="panel-hint">
                {mode === "teach" ? strings.teachHint : strings.askTitle}
              </p>
              <textarea
                value={composerText}
                onChange={(event) => setComposerText(event.target.value)}
                onFocus={() => {
                  if (!busy) setAction("listening");
                }}
                onBlur={() =>
                  setAction((current) => (current === "listening" ? "idle" : current))
                }
                placeholder={
                  mode === "teach" ? strings.teachPlaceholder : strings.askPlaceholder
                }
                maxLength={mode === "teach" ? 1000 : 500}
                rows={3}
              />
              <button type="submit" disabled={busy || !composerText.trim()}>
                {busy
                  ? strings.sending
                  : mode === "teach"
                    ? strings.teachButton
                    : strings.askButton}
              </button>
            </form>
          </section>

          <section className="panel" aria-label={strings.personality}>
            <h2>{strings.personality}</h2>
            <ul className="traits">
              {TRAIT_KEYS.map((trait) => (
                <li key={trait}>
                  <span>{strings[trait]}</span>
                  <progress value={pet.personality[trait]} max={100} />
                  <span>{pet.personality[trait]}</span>
                </li>
              ))}
            </ul>
          </section>
        </>
      )}
    </main>
  );
}
