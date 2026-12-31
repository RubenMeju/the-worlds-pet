import { PET_ACTIONS, type PetAction } from "../pet3d/actions.js";

/**
 * Selector de depuración de acciones (solo desarrollo).
 *
 * Permite forzar cualquier `PetAction` sin esperar al director (p. ej. `sleep`
 * para ver `sleep_enter → sleep_loop`, o volver a `idle` para ver
 * `wake_stretch`). Se activa con `import.meta.env.DEV` o con `?debugAction=1`,
 * y la acción elegida se guarda en `?action=<valor>` para recargar cómodo.
 */
export const PET_ACTION_LABELS: Readonly<Record<PetAction, string>> = {
  idle: "idle · reposo",
  listening: "listening · escucha",
  thinking: "thinking · piensa",
  speaking: "speaking · habla",
  happy: "happy · contenta",
  learn: "learn · aprende",
  curious: "curious · curiosa",
  confused: "confused · confundida",
  eat: "eat · come",
  play: "play · juega",
  affection: "affection · mimo",
  sleep: "sleep · dormida",
  error: "error · error",
};

export interface DebugActionOption {
  value: PetAction;
  label: string;
}

export const PET_ACTION_OPTIONS: readonly DebugActionOption[] = PET_ACTIONS.map(
  (value) => ({ value, label: PET_ACTION_LABELS[value] }),
);

export function isPetAction(value: string | null | undefined): value is PetAction {
  return value != null && (PET_ACTIONS as readonly string[]).includes(value);
}

/** Visible en desarrollo o con `?debugAction=1` (build de preview/producción). */
export function debugActionEnabled(dev: boolean, search: string): boolean {
  return dev || new URLSearchParams(search).get("debugAction") === "1";
}

/** Lee `?action=<PetAction>`; valores desconocidos = sin forzar (null). */
export function readForcedAction(search: string): PetAction | null {
  const value = new URLSearchParams(search).get("action");
  return isPetAction(value) ? value : null;
}

/** URL con `?action=` actualizado (o eliminado si `action` es null). */
export function writeForcedAction(
  pathname: string,
  search: string,
  action: PetAction | null,
): string {
  const params = new URLSearchParams(search);
  if (action) params.set("action", action);
  else params.delete("action");
  const query = params.toString();
  return query ? `${pathname}?${query}` : pathname;
}
