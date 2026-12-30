import { useCallback, useRef, useState } from "react";
import { PetCanvas3D } from "./PetCanvas3D.js";
import { PetRoamLayer } from "./PetRoamLayer.js";
import { PIP_V4, type PersonalityBands } from "./expressions.js";
import { ZERO_LOCOMOTION, type LocomotionSignal } from "./locomotion.js";

export type PetAction =
  | "idle"
  | "listening"
  | "thinking"
  | "speaking"
  | "happy"
  | "learn"
  | "curious"
  | "confused"
  | "eat"
  | "play"
  | "affection"
  | "sleep"
  | "error";

export interface PetViewportProps {
  name: string;
  mood: string;
  energy: number;
  action: PetAction;
  /** Bandas cualitativas de personalidad; ausente = modulación neutra. */
  personality?: PersonalityBands;
  /** Clave cruda de mood del backend (`neutral|happy|curious|sleepy|sad`). */
  moodKey?: string | null;
  /** Texto que Meli está pronunciando (lip-sync en modo texto). */
  speechText?: string | null;
  placeholderNote: string;
  /** Textos de la escena; opcionales para no romper usos previos. */
  pet3dLoading?: string;
  pet3dError?: string;
  greetingTitle?: string;
  greetingBody?: string;
}

type ModelState = "loading" | "ready" | "error";

/**
 * Escena de Meli (única criatura, Pip V4): saludo + 3D grande sobre fondo
 * nocturno y fallback CSS digno mientras carga, si el GLB falla o sin WebGL.
 * Sin selector de mascotas ni herramientas de evaluación: el contrato de
 * props sigue siendo de solo lectura y la boca la anima el canvas (`speaking`).
 */
export function PetViewport({
  name,
  mood,
  energy,
  action,
  personality,
  moodKey,
  speechText,
  placeholderNote,
  pet3dLoading = "Cargando la mascota 3D…",
  pet3dError = "No se pudo cargar la mascota 3D; se muestra la versión provisional.",
  greetingTitle = "¡Hola!",
  greetingBody,
}: PetViewportProps) {
  const [modelState, setModelState] = useState<ModelState>("loading");
  const showError = modelState === "error";
  const anchorRef = useRef<HTMLDivElement>(null);
  const locomotionRef = useRef<LocomotionSignal>({ ...ZERO_LOCOMOTION });

  const handleReady = useCallback(() => setModelState("ready"), []);
  const handleError = useCallback(() => setModelState("error"), []);
  const canUsePortal = typeof document !== "undefined";

  // Capas apiladas en la misma caja: póster único, canvas 3D y brillo de
  // carga. En navegador se monta dentro de la capa de paseo (portal a body);
  // en render estático sin DOM se conserva el markup inline de siempre.
  const frame = (
    <div className="pet-frame">
      <div
        className={modelState === "ready" ? "pet-body is-leaving" : "pet-body"}
        aria-hidden="true"
      >
        <span className="pet-eye" />
        <span className="pet-eye" />
        <span className="pet-cheek pet-cheek-left" />
        <span className="pet-cheek pet-cheek-right" />
        <span className="pet-mouth" />
      </div>
      {modelState !== "error" && (
        <div className={modelState === "ready" ? "pet-canvas-wrap is-ready" : "pet-canvas-wrap"}>
          <PetCanvas3D
            creature={PIP_V4}
            action={action}
            personality={personality}
            moodKey={moodKey}
            energy={energy}
            speechText={speechText}
            locomotionRef={locomotionRef}
            onReady={handleReady}
            onError={handleError}
          />
        </div>
      )}
      {modelState === "loading" && (
        <div className="pet-loading" aria-hidden="true">
          <span className="pet-loading-glow" />
        </div>
      )}
    </div>
  );

  return (
    <section className="pet-stage" aria-label={name} data-action={action}>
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

        {canUsePortal ? (
          <>
            {/* Hueco que reserva el sitio de casa con el mismo tamaño responsive
                que .pet-frame; el actor del portal se coloca encima. */}
            <div
              className="pet-frame pet-home-anchor"
              ref={anchorRef}
              aria-hidden="true"
            />
            <PetRoamLayer
              anchorRef={anchorRef}
              action={action}
              energy={energy}
              personality={personality}
              moodKey={moodKey}
              locomotionRef={locomotionRef}
            >
              {frame}
            </PetRoamLayer>
          </>
        ) : (
          frame
        )}

        <div className="pet-notes">
          {modelState === "loading" && (
            <p className="pet-note" role="status">
              {pet3dLoading}
            </p>
          )}
          {showError && (
            <p className="pet-note pet-error-note" role="alert">
              {pet3dError}
            </p>
          )}
          {showError && <p className="pet-note">{placeholderNote}</p>}
        </div>
      </div>
    </section>
  );
}
