import { Suspense, lazy, useCallback, useRef, useState } from "react";
import { PetRoamLayer } from "./PetRoamLayer.js";
import { PIP_V4, type PersonalityBands } from "./expressions.js";
import { ZERO_LOCOMOTION, type LocomotionSignal } from "./locomotion.js";
import type { WorldPhase } from "../world/useTimeOfDay.js";
import type { SpeechAudioState } from "./speech.js";
import { EnergyDial } from "../components/EnergyDial.js";
import { CrescentMoonIcon, SleepHeartIcon } from "../components/icons.js";
import { PET_ACTIONS, type PetAction } from "./actions.js";

export { PET_ACTIONS };
export type { PetAction };

// El canvas 3D arrastra three.js (~1MB): chunk perezoso para que la home
// primera sea ligera. El póster CSS y el glow de carga cubren la espera y
// el plano de establecimiento (Sprint 3) la disfraza de cine.
const PetCanvas3D = lazy(() =>
  import("./PetCanvas3D.js").then((module) => ({ default: module.PetCanvas3D })),
);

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
  /** Nivel/progreso del audio TTS real (S6); ausente = reloj estimado. */
  speechAudioRef?: { current: SpeechAudioState };
  /** Fase del día (Sprint 1): tiñe el rig de luces del canvas. */
  phase?: WorldPhase;
  /** Nota transitoria bajo la escena (p. ej. la estrella de deseo). */
  transientNote?: string | null;
  placeholderNote: string;
  /** Textos de la escena; opcionales para no romper usos previos. */
  pet3dLoading?: string;
  pet3dError?: string;
  greetingTitle?: string;
  greetingBody?: string;
  /** Palabra «Energía» para el aria-label del dial (i18n). */
  energyLabel?: string;
  /** Textos de la píldora de descanso (acción `sleep`); opcionales. */
  sleepingTitle?: string;
  sleepingBody?: string;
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
  speechAudioRef,
  phase,
  transientNote,
  placeholderNote,
  pet3dLoading = "Cargando la mascota 3D…",
  pet3dError = "No se pudo cargar la mascota 3D; se muestra la versión provisional.",
  greetingTitle = "¡Hola!",
  greetingBody,
  energyLabel = "Energía",
  sleepingTitle = "Estoy descansando…",
  sleepingBody = "pero siempre aquí para ti",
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
          <Suspense
            fallback={
              <div className="pet-loading" aria-hidden="true">
                <span className="pet-loading-glow" />
              </div>
            }
          >
            <PetCanvas3D
              creature={PIP_V4}
              action={action}
              personality={personality}
              moodKey={moodKey}
              energy={energy}
              speechText={speechText}
              speechAudioRef={speechAudioRef}
              phase={phase}
              locomotionRef={locomotionRef}
              onReady={handleReady}
              onError={handleError}
            />
          </Suspense>
        </div>
      )}
      {modelState === "loading" && (
        <div className="pet-loading" aria-hidden="true">
          <span className="pet-loading-glow" />
        </div>
      )}
      {action === "sleep" && (
        <div className="pet-sleep-fx" aria-hidden="true">
          <span className="pet-zzz pet-zzz-1">z</span>
          <span className="pet-zzz pet-zzz-2">z</span>
          <span className="pet-zzz pet-zzz-3">Z</span>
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
          <span className="pet-state">{mood}</span>
          <EnergyDial value={energy} label={`${energyLabel}: ${energy}%`} />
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

        {action === "sleep" && (
          <div className="pet-sleep-pill" role="status" aria-live="polite">
            <span className="pet-sleep-badge" aria-hidden="true">
              <CrescentMoonIcon />
            </span>
            <span className="pet-sleep-copy">
              <strong>{sleepingTitle}</strong>
              <span>
                {sleepingBody}
                <span className="pet-sleep-heart" aria-hidden="true">
                  <SleepHeartIcon />
                </span>
              </span>
            </span>
          </div>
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
          {transientNote && (
            <p className="pet-note" role="status">
              {transientNote}
            </p>
          )}
        </div>
      </div>
    </section>
  );
}
