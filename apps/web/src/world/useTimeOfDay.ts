import { useEffect, useState } from "react";

/**
 * Guion de luz del mundo (Sprint 1, dirección de arte de la home).
 *
 * La home deja de ser una noche congelada: el cielo cambia según la hora
 * local del visitante en cuatro fases — amanecer, día, ocaso y noche (la
 * base ya construida). La fase se expone en <html data-phase="…"> para que
 * el CSS pinte el cielo y el canvas 3D tiña su rig de luces.
 *
 * Lógica pura (phaseForHour) para poder testearla sin reloj real.
 */

export type WorldPhase = "dawn" | "day" | "dusk" | "night";

/** Clave de saludo por fase (catálogos de locales.ts). */
export type PhaseGreetingKey =
  | "greetingDawn"
  | "greetingDay"
  | "greetingDusk"
  | "greetingNight";

const DAWN_START_HOUR = 5;
const DAY_START_HOUR = 8;
const DUSK_START_HOUR = 18;
const NIGHT_START_HOUR = 21;

/** Fase para una hora del día (0–24; admite decimales para los tests). */
export function phaseForHour(hour: number): WorldPhase {
  if (hour >= DAWN_START_HOUR && hour < DAY_START_HOUR) return "dawn";
  if (hour >= DAY_START_HOUR && hour < DUSK_START_HOUR) return "day";
  if (hour >= DUSK_START_HOUR && hour < NIGHT_START_HOUR) return "dusk";
  return "night";
}

/** Saludo de Meli acorde al momento del día. */
export function greetingKeyForPhase(phase: WorldPhase): PhaseGreetingKey {
  switch (phase) {
    case "dawn":
      return "greetingDawn";
    case "day":
      return "greetingDay";
    case "dusk":
      return "greetingDusk";
    case "night":
      return "greetingNight";
  }
}

function currentPhase(): WorldPhase {
  return phaseForHour(new Date().getHours());
}

/**
 * Fase actual según el reloj local, reevaluada cada minuto (los cambios de
 * fase ocurren 4 veces al día). En render estático sin efectos devuelve la
 * fase del instante del render.
 */
export function useTimeOfDay(): WorldPhase {
  const [phase, setPhase] = useState<WorldPhase>(currentPhase);
  useEffect(() => {
    const id = window.setInterval(() => {
      setPhase((prev) => {
        const next = currentPhase();
        return prev === next ? prev : next;
      });
    }, 60_000);
    return () => window.clearInterval(id);
  }, []);
  return phase;
}
