import { useEffect, useState } from "react";
import type { HealthResponse, PetState } from "./api/types.js";
import { detectLocale, locales, type Locale } from "./i18n/locales.js";
import { PetViewport } from "./pet3d/PetViewport.js";

const API_URL = import.meta.env.VITE_API_URL ?? "http://127.0.0.1:8001";

const TRAIT_KEYS = [
  "curiosity",
  "sociability",
  "humor",
  "courage",
  "affection",
  "patience",
] as const;

export function App() {
  const [locale] = useState<Locale>(detectLocale);
  const strings = locales[locale];
  const [health, setHealth] = useState<HealthResponse | null>(null);
  const [pet, setPet] = useState<PetState | null>(null);
  const [failed, setFailed] = useState(false);

  useEffect(() => {
    document.documentElement.lang = locale;
    document.documentElement.dir = "ltr"; // ES/EN; locales RTL ajustarán `dir` al añadirse (§14).
  }, [locale]);

  useEffect(() => {
    let cancelled = false;
    async function load() {
      try {
        const [healthRes, petRes] = await Promise.all([
          fetch(`${API_URL}/health`),
          fetch(`${API_URL}/api/pet`),
        ]);
        if (!healthRes.ok || !petRes.ok) throw new Error("Respuesta no válida del backend");
        const [healthJson, petJson] = await Promise.all([healthRes.json(), petRes.json()]);
        if (cancelled) return;
        setHealth(healthJson as HealthResponse);
        setPet(petJson as PetState);
      } catch {
        if (!cancelled) setFailed(true);
      }
    }
    void load();
    return () => {
      cancelled = true;
    };
  }, []);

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
          <PetViewport
            name={pet.name}
            mood={pet.current_mood}
            energy={pet.energy}
            placeholderNote={strings.placeholderNote}
          />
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
