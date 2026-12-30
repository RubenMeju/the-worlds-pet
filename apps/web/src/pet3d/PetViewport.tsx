import { useCallback, useState } from "react";
import { PetCanvas3D } from "./PetCanvas3D.js";
import {
  CLAUDE_CREATURES,
  DEFAULT_CLAUDE_CREATURE_ID,
  creatureById,
  type PersonalityBands,
} from "./expressions.js";

export type PetAction =
  | "idle"
  | "listening"
  | "thinking"
  | "happy"
  | "learn"
  | "curious"
  | "confused"
  | "error";

export interface PetViewportProps {
  name: string;
  mood: string;
  energy: number;
  action: PetAction;
  /** Bandas cualitativas de personalidad; ausente = modulación neutra. */
  personality?: PersonalityBands;
  placeholderNote: string;
  /** Textos de la escena; opcionales para no romper usos previos. */
  pet3dLoading?: string;
  pet3dError?: string;
  petCreatureLabel?: string;
  petView2d?: string;
  petView3d?: string;
  greetingTitle?: string;
  greetingBody?: string;
  choosePetLabel?: string;
  view3dLabel?: string;
  view2dLabel?: string;
  evalLabel?: string;
  /** Selector temporal de gesto; `gestureLabels` localiza cada acción. */
  testGestureLabel?: string;
  gestureAutoLabel?: string;
  gestureLabels?: Readonly<Partial<Record<PetAction, string>>>;
}

type ModelState = "loading" | "ready" | "error";

const ALL_ACTIONS: readonly PetAction[] = [
  "idle",
  "listening",
  "thinking",
  "happy",
  "learn",
  "curious",
  "confused",
  "error",
];

const DEFAULT_GESTURE_LABELS: Record<PetAction, string> = {
  idle: "En reposo",
  listening: "Escuchando",
  thinking: "Pensando",
  happy: "Feliz",
  learn: "Aprendiendo",
  curious: "Curioso",
  confused: "Confuso",
  error: "Error",
};

/** Criaturas destacadas del selector principal (como en ejemplo.png). */
const FEATURED_CREATURES: ReadonlyArray<{ id: string; label: string }> = [
  { id: "pip-v4", label: "Pip" },
  { id: "nimbo", label: "Nimbo" },
  { id: "lumi", label: "Lumi" },
  { id: "mo", label: "Mo" },
];

/** Gesto forzado inicial desde `?gesture=<acción>` (evaluación/capturas). */
function gestureFromUrl(): PetAction | "auto" {
  if (typeof window === "undefined") return "auto";
  const value = new URL(window.location.href).searchParams.get("gesture");
  return value && (ALL_ACTIONS as readonly string[]).includes(value)
    ? (value as PetAction)
    : "auto";
}

/** Criatura inicial desde `?creature=<id>` (evaluación/capturas). */
function creatureFromUrl(): string {
  if (typeof window === "undefined") return DEFAULT_CLAUDE_CREATURE_ID;
  const value = new URL(window.location.href).searchParams.get("creature");
  return value && CLAUDE_CREATURES.some((c) => c.id === value)
    ? value
    : DEFAULT_CLAUDE_CREATURE_ID;
}

/**
 * Escena de la mascota: saludo + Pip 3D grande sobre fondo nocturno,
 * selector de mascota y vista 3D/2D. El bloque CSS es el fallback mientras
 * carga, si el GLB falla y como vista 2D alternable; el contrato de props
 * sigue siendo de solo lectura (la mascota "nace" sin niveles ni evolución).
 */
export function PetViewport({
  name,
  mood,
  energy,
  action,
  personality,
  placeholderNote,
  pet3dLoading = "Cargando la mascota 3D…",
  pet3dError = "No se pudo cargar la mascota 3D; se muestra la versión provisional.",
  petCreatureLabel = "Criatura (prueba)",
  petView2d = "Vista provisional",
  petView3d = "Vista 3D",
  greetingTitle = "¡Hola!",
  greetingBody,
  choosePetLabel = "Elige tu mascota",
  view3dLabel,
  view2dLabel,
  evalLabel = "Evaluación",
  testGestureLabel = "Probar gesto",
  gestureAutoLabel = "Automático",
  gestureLabels,
}: PetViewportProps) {
  const [creatureId, setCreatureId] = useState(creatureFromUrl);
  const [mode, setMode] = useState<"3d" | "css">("3d");
  const [modelState, setModelState] = useState<ModelState>("loading");
  const [forcedGesture, setForcedGesture] = useState<PetAction | "auto">(gestureFromUrl);

  const creature = creatureById(creatureId);
  const effectiveAction = forcedGesture === "auto" ? action : forcedGesture;
  const showCss = mode === "css" || modelState !== "ready";
  const showError = mode === "3d" && modelState === "error";

  const handleReady = useCallback(() => setModelState("ready"), []);
  const handleError = useCallback(() => setModelState("error"), []);

  const changeCreature = (id: string) => {
    setCreatureId(id);
    setModelState("loading");
  };

  return (
    <section className="pet-stage" aria-label={name} data-action={effectiveAction}>
      <div className="pet-copy">
        <h2 className="pet-greeting">{greetingTitle}</h2>
        {greetingBody && <p className="pet-greeting-body">{greetingBody}</p>}
        <p className="pet-id">
          <strong className="pet-name">{name}</strong>
          <span className="pet-state">
            {mood} · {energy}%
          </span>
        </p>
      </div>

      <div className="pet-scene">
        {/* Efectos de mundo por estado (CSS puro, aria-hidden). */}
        <div className="scene-fx" aria-hidden="true">
          <span className="fx-halo" />
          <span className="fx-ring" />
          <span className="fx-burst">
            {Array.from({ length: 12 }, (_, i) => (
              <i key={i} style={{ ["--i" as string]: i }} />
            ))}
          </span>
          <span className="fx-rain" />
        </div>

        <div className={showCss ? "pet-body" : "pet-body is-hidden"} aria-hidden="true">
          <span className="pet-eye" />
          <span className="pet-eye" />
          <span className="pet-cheek pet-cheek-left" />
          <span className="pet-cheek pet-cheek-right" />
          <span className="pet-mouth" />
        </div>
        {mode === "3d" && modelState !== "error" && (
          <div className="pet-canvas-wrap">
            <PetCanvas3D
              creature={creature}
              action={effectiveAction}
              personality={personality}
              onReady={handleReady}
              onError={handleError}
            />
          </div>
        )}
        {mode === "3d" && modelState === "loading" && (
          <div className="pet-loading" role="status">
            <span className="pet-loading-glow" aria-hidden="true" />
            <img
              className="pet-loading-art"
              src="/pet/pip-poster.png"
              alt=""
              width="320"
              height="320"
            />
            <p className="pet-note">{pet3dLoading}</p>
          </div>
        )}
        {showError && (
          <p className="pet-note pet-error-note" role="alert">
            {pet3dError}
          </p>
        )}
        {showCss && <p className="pet-note">{placeholderNote}</p>}
      </div>

      <div className="creature-picker panel-lite">
        <h3>{choosePetLabel}</h3>
        <div className="creature-options">
          {FEATURED_CREATURES.map((featured) => {
            const featuredCreature = creatureById(featured.id);
            const selected = creatureId === featured.id;
            return (
              <button
                key={featured.id}
                type="button"
                className={selected ? "creature-option selected" : "creature-option"}
                aria-pressed={selected}
                aria-label={featured.label}
                onClick={() => changeCreature(featured.id)}
              >
                {featuredCreature.avatar ? (
                  <img src={featuredCreature.avatar} alt="" width="64" height="64" />
                ) : (
                  <span className="creature-orb" aria-hidden="true" />
                )}
                <span>{featured.label}</span>
              </button>
            );
          })}
        </div>
        <div className="view-toggle" role="group" aria-label={choosePetLabel}>
          <button
            type="button"
            aria-pressed={mode === "3d"}
            className={mode === "3d" ? "mode-active" : ""}
            onClick={() => {
              if (mode === "css") setModelState("loading");
              setMode("3d");
            }}
          >
            <span className="view-icon" aria-hidden="true">◈</span>{" "}
            {view3dLabel ?? petView3d}
          </button>
          <button
            type="button"
            aria-pressed={mode === "css"}
            className={mode === "css" ? "mode-active" : ""}
            onClick={() => setMode("css")}
          >
            <span className="view-icon" aria-hidden="true">▢</span>{" "}
            {view2dLabel ?? petView2d}
          </button>
        </div>
      </div>

      {/* Herramienta temporal de evaluación visual (no funcionalidad final). */}
      <details className="eval-details">
        <summary>{evalLabel}</summary>
        <div className="pet-eval-controls">
          <label>
            {petCreatureLabel}{" "}
            <select
              aria-label={petCreatureLabel}
              value={creatureId}
              onChange={(event) => changeCreature(event.target.value)}
            >
              {CLAUDE_CREATURES.map((c) => (
                <option key={c.id} value={c.id}>
                  {c.label}
                </option>
              ))}
            </select>
          </label>
          <label>
            {testGestureLabel}{" "}
            <select
              aria-label={testGestureLabel}
              value={forcedGesture}
              onChange={(event) =>
                setForcedGesture(event.target.value as PetAction | "auto")
              }
            >
              <option value="auto">{gestureAutoLabel}</option>
              {ALL_ACTIONS.map((gesture) => (
                <option key={gesture} value={gesture}>
                  {gestureLabels?.[gesture] ?? DEFAULT_GESTURE_LABELS[gesture]}
                </option>
              ))}
            </select>
          </label>
        </div>
      </details>
    </section>
  );
}
