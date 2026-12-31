import type { PetAction } from "./PetViewport.js";

/**
 * Capa de vitalidad procedural (pura, determinista, sin Three.js/DOM).
 *
 * Añade una respiración muy suave y un micro-balanceo a CUALQUIER clip base
 * para que los estados "quietos" (`listening`, `curious` sostenido,
 * `speaking`) nunca parezcan una estatua. Amplitudes mínimas (≤ 0.006 rad)
 * para reforzar el clip, nunca para pelearse con él; `reducedMotion` y
 * `sleep` devuelven cero porque ya tienen su propia respiración.
 */

const clampRange = (v: number, min: number, max: number): number =>
  Math.min(max, Math.max(min, v));

export interface VitalityInput {
  dt: number;
  action: PetAction;
  energy?: number;
  moodKey?: string | null;
  reducedMotion?: boolean;
}

export interface VitalityOutput {
  /** Respiración en pecho (rx) y espalda alta (rx), rad. */
  chestRx: number;
  spine02Rx: number;
  /** Micro-balanceo lateral del pecho (ry), rad. */
  chestRy: number;
  /** Vaivén de la bufanda (rz), rad. */
  scarfSway: number;
  /** Fase respiratoria 0..1 (para reutilizarla en otras capas). */
  breathPhase: number;
}

const ZERO: VitalityOutput = {
  chestRx: 0,
  spine02Rx: 0,
  chestRy: 0,
  scarfSway: 0,
  breathPhase: 0,
};

export class VitalityDriver {
  private phase = 0;

  reset(): void {
    this.phase = 0;
  }

  update(input: VitalityInput): VitalityOutput {
    if (input.reducedMotion || input.action === "sleep") return { ...ZERO };
    const dt = clampRange(Number.isFinite(input.dt) ? input.dt : 0, 0, 0.05);
    const energy = clampRange(
      typeof input.energy === "number" && Number.isFinite(input.energy) ? input.energy : 100,
      0,
      100,
    );
    const mood = input.moodKey ?? null;
    const energyNorm = energy / 100;
    const sleepy = mood === "sleepy" || energy < 30;
    // Más lento y profundo con poca energía; algo más vivo con alegría.
    let rate = 0.20 + 0.10 * energyNorm;
    if (sleepy) rate = Math.min(rate, 0.18);
    if (input.action === "happy" || input.action === "play" || input.action === "learn") {
      rate *= 1.15;
    }
    let scale = 0.65 + 0.35 * (1 - energyNorm);
    if (input.action === "error") scale *= 0.5;
    this.phase = (this.phase + dt * rate) % 1;
    const wave = Math.sin(this.phase * Math.PI * 2);
    const slow = Math.sin(this.phase * Math.PI * 2 * 0.5 + 1.3);
    const amp = 0.006 * scale;
    return {
      chestRx: amp * wave,
      spine02Rx: 0.004 * scale * wave,
      chestRy: 0.003 * slow * (0.4 + 0.6 * energyNorm),
      scarfSway: 0.022 * scale * Math.sin(this.phase * Math.PI * 2 * 0.62 + 0.4),
      breathPhase: this.phase,
    };
  }
}
