import { useCallback, useState } from "react";
import { PetCanvas3D } from "./PetCanvas3D.js";
import {
  CLAUDE_CREATURES,
  DEFAULT_CLAUDE_CREATURE_ID,
  creatureById,
} from "./expressions.js";

export type PetAction =
  | "idle"
  | "listening"
  | "thinking"
  | "happy"
  | "learn"
  | "curious"
  | "error";

export interface PetViewportProps {
  name: string;
  mood: string;
  energy: number;
  action: PetAction;
  placeholderNote: string;
  /** Textos de la prueba 3D temporal; opcionales para no romper usos previos. */
  pet3dLoading?: string;
  pet3dError?: string;
  petCreatureLabel?: string;
  petView2d?: string;
  petView3d?: string;
}

type ModelState = "loading" | "ready" | "error";

/**
 * Representación visual de la mascota.
 *
 * Prueba de integración temporal: Pip V4 (art/mascot-design/pip-baby-v4,
 * por defecto) ocupa el hueco del placeholder CSS anterior, con selector de
 * evaluación que conserva Pip V3, Pip V2 y las cuatro criaturas de Claude. El
 * bloque CSS se conserva íntegro como fallback mientras carga, si el GLB falla
 * y como vista alternable para comparar. El contrato de props no cambia: la
 * mascota "nace" como un personaje de proporciones infantiles, sin niveles
 * ni evolución.
 */
export function PetViewport({
  name,
  mood,
  energy,
  action,
  placeholderNote,
  pet3dLoading = "Cargando la mascota 3D…",
  pet3dError = "No se pudo cargar la mascota 3D; se muestra la versión provisional.",
  petCreatureLabel = "Criatura (prueba)",
  petView2d = "Vista provisional",
  petView3d = "Vista 3D",
}: PetViewportProps) {
  const [creatureId, setCreatureId] = useState(DEFAULT_CLAUDE_CREATURE_ID);
  const [mode, setMode] = useState<"3d" | "css">("3d");
  const [modelState, setModelState] = useState<ModelState>("loading");

  const creature = creatureById(creatureId);
  const showCss = mode === "css" || modelState !== "ready";
  const showError = mode === "3d" && modelState === "error";

  const handleReady = useCallback(() => setModelState("ready"), []);
  const handleError = useCallback(() => setModelState("error"), []);

  const changeCreature = (id: string) => {
    setCreatureId(id);
    setModelState("loading");
  };

  return (
    <section className="pet-stage" aria-label={name} data-action={action}>
      {showCss && (
        <div className="pet-body" aria-hidden="true">
          <span className="pet-eye" />
          <span className="pet-eye" />
          <span className="pet-cheek pet-cheek-left" />
          <span className="pet-cheek pet-cheek-right" />
          <span className="pet-mouth" />
        </div>
      )}
      {mode === "3d" && modelState !== "error" && (
        <div className="pet-canvas-wrap">
          <PetCanvas3D
            creature={creature}
            action={action}
            onReady={handleReady}
            onError={handleError}
          />
        </div>
      )}
      {mode === "3d" && modelState === "loading" && (
        <p className="pet-note" role="status">
          {pet3dLoading}
        </p>
      )}
      {showError && (
        <p className="pet-note pet-error-note" role="alert">
          {pet3dError}
        </p>
      )}
      <p className="pet-name">{name}</p>
      {(mode === "css" || showError) && <p className="pet-note">{placeholderNote}</p>}
      <p className="pet-state">
        {mood} · {energy}%
      </p>
      {/* Herramienta temporal de evaluación visual (no funcionalidad final). */}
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
        <button
          type="button"
          aria-pressed={mode === "3d"}
          onClick={() => {
            if (mode === "css") setModelState("loading");
            setMode(mode === "3d" ? "css" : "3d");
          }}
        >
          {mode === "3d" ? petView2d : petView3d}
        </button>
      </div>
    </section>
  );
}
