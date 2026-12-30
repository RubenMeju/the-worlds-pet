import { useCallback, useEffect, useRef, useState } from "react";

/**
 * Plano de establecimiento de la home (Sprint 3, dirección de arte).
 *
 * La pantalla «empieza», no «se monta»: velo negro → el cielo nocturno
 * queda a solas → Meli entra caminando y saluda → los paneles hacen su
 * stagger. Coreografía una vez por sesión de pestaña (sessionStorage);
 * las visitas repetidas ven una versión corta; cualquier clic salta;
 * prefers-reduced-motion la omite por completo (stage inicial «done»).
 *
 * La stage se expone en <html data-intro="…"> y todo el montaje es CSS:
 * este hook solo cronometra. Secuencias puras para testear sin reloj.
 */

export type IntroStage = "veil" | "sky" | "pet" | "settle" | "done";

export interface IntroStep {
  stage: IntroStage;
  atMs: number;
}

/** Secuencia completa: primera visita de la sesión (~3s). */
export const INTRO_FULL_SEQUENCE: ReadonlyArray<IntroStep> = [
  { stage: "veil", atMs: 0 },
  { stage: "sky", atMs: 350 },
  { stage: "pet", atMs: 1450 },
  { stage: "settle", atMs: 2500 },
  { stage: "done", atMs: 3000 },
];

/** Secuencia corta: visitas repetidas en la misma sesión (~0.85s). */
export const INTRO_SHORT_SEQUENCE: ReadonlyArray<IntroStep> = [
  { stage: "veil", atMs: 0 },
  { stage: "settle", atMs: 250 },
  { stage: "done", atMs: 850 },
];

const SESSION_KEY = "worldpet.intro.v1";

export interface IntroOptions {
  seenThisSession: boolean;
  reducedMotion: boolean;
}

/** Plan de intro según el contexto (puro, testeable). */
export function introPlan({ seenThisSession, reducedMotion }: IntroOptions): ReadonlyArray<IntroStep> {
  if (reducedMotion) return [{ stage: "done", atMs: 0 }];
  return seenThisSession ? INTRO_SHORT_SEQUENCE : INTRO_FULL_SEQUENCE;
}

function readOptions(): IntroOptions {
  let seenThisSession = false;
  try {
    seenThisSession = window.sessionStorage.getItem(SESSION_KEY) === "1";
  } catch {
    // sessionStorage bloqueado: tratamos cada carga como primera visita.
  }
  return {
    seenThisSession,
    reducedMotion: window.matchMedia("(prefers-reduced-motion: reduce)").matches,
  };
}

function markSeen(): void {
  try {
    window.sessionStorage.setItem(SESSION_KEY, "1");
  } catch {
    // Sin persistencia: la próxima carga repetirá el intro completo.
  }
}

export function useIntro(): { stage: IntroStage; skip: () => void } {
  const [stage, setStage] = useState<IntroStage>(() =>
    typeof window === "undefined" ? "veil" : introPlan(readOptions())[0].stage,
  );
  const timers = useRef<number[]>([]);

  const skip = useCallback(() => {
    for (const id of timers.current) window.clearTimeout(id);
    timers.current = [];
    markSeen();
    setStage("done");
  }, []);

  useEffect(() => {
    const plan = introPlan(readOptions());
    for (const step of plan) {
      if (step.stage === "done" && step.atMs === 0) {
        setStage("done");
        continue;
      }
      timers.current.push(
        window.setTimeout(() => setStage(step.stage), Math.max(0, step.atMs)),
      );
    }
    const last = plan[plan.length - 1];
    if (last.stage === "done" && last.atMs > 0) {
      timers.current.push(window.setTimeout(markSeen, last.atMs));
    }
    return () => {
      for (const id of timers.current) window.clearTimeout(id);
      timers.current = [];
    };
  }, []);

  // Cualquier clic o tecla salta el intro (nunca bloquea la interacción:
  // el velo es pointer-events: none).
  useEffect(() => {
    if (stage === "done") return;
    const skipOn = () => skip();
    window.addEventListener("pointerdown", skipOn);
    window.addEventListener("keydown", skipOn);
    return () => {
      window.removeEventListener("pointerdown", skipOn);
      window.removeEventListener("keydown", skipOn);
    };
  }, [stage, skip]);

  return { stage, skip };
}
