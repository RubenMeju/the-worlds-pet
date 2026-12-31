import type { PetAction } from "./PetViewport.js";
import type { PersonalityBands } from "./expressions.js";

/**
 * Contrato de clips de Pip V5 final (GLB con esqueleto + 31 clips corporales: actuación, descanso y locomoción).
 * La cara y el lip-sync no van en los clips: los superpone el runtime.
 * Datos puros y deterministas (sin Three.js ni DOM) para poder testearlos.
 */

export type ClipName =
  | "idle_breath"
  | "idle_bored"
  | "idle_look"
  | "idle_shift"
  | "idle_yawn"
  | "idle_stretch"
  | "greet_wave"
  | "happy_bounce"
  | "learn_eureka"
  | "curious_tilt"
  | "confused_hmm"
  | "think_paw"
  | "speaking_base"
  | "listening_base"
  | "error_deflate"
  | "sleep_enter"
  | "sleep_loop"
  | "wake_stretch"
  | "eat_chew"
  | "play_jump"
  | "affection_nuzzle"
  | "sit_idle"
  | "idle_sniff"
  | "idle_bow"
  | "stand_idle"
  | "sit_to_stand"
  | "stand_to_sit"
  | "walk_loop"
  | "trot_loop"
  | "turn_left"
  | "turn_right";

export type LocomotionClipName =
  | "stand_idle"
  | "sit_to_stand"
  | "stand_to_sit"
  | "walk_loop"
  | "trot_loop"
  | "turn_left"
  | "turn_right";

export type OneShotIdleClip =
  | "idle_look"
  | "idle_shift"
  | "idle_yawn"
  | "idle_stretch"
  | "greet_wave"
  | "idle_sniff"
  | "idle_bow";

/** Secuencias de descanso planificadas en reposo (no son clips aislados). */
export type IdleSequenceId = "sit_rest" | "lie_rest";

export type IdlePick =
  | { kind: "clip"; clip: OneShotIdleClip }
  | { kind: "sequence"; id: IdleSequenceId };

/** Fase de sueño de una secuencia `lie_rest` elegida por el scheduler de idle. */
export type LieRestPhase = "sleeping" | "waking" | null;

export interface LieRestLike {
  kind: "clip" | IdleSequenceId;
  stages: ReadonlyArray<{ clip: ClipName }>;
  index: number;
}

/**
 * Durante `lie_rest` la acción visible sigue siendo `idle`, así que la cara de
 * dormir no puede depender de `currentAction === "sleep"`. Esta función pura
 * decide si la etapa actual debe mostrar la cara de sueño, la de despertar o
 * ninguna (p. ej. `sit_rest`).
 */
export function lieRestPhase(
  idle: LieRestLike | null | undefined,
): LieRestPhase {
  if (!idle || idle.kind !== "lie_rest") return null;
  const clip = idle.stages[idle.index]?.clip;
  if (clip === "sleep_enter" || clip === "sleep_loop") return "sleeping";
  if (clip === "wake_stretch") return "waking";
  return null;
}

export interface ClipInfo {
  durationMs: number;
  loop: boolean;
  /** Al terminar se queda en el último frame (error/sleep_enter). */
  hold?: boolean;
}

export const CLIPS: Readonly<Record<ClipName, ClipInfo>> = {
  idle_breath: { durationMs: 4000, loop: true },
  idle_bored: { durationMs: 4200, loop: true },
  idle_look: { durationMs: 3000, loop: false },
  idle_shift: { durationMs: 3600, loop: false },
  idle_yawn: { durationMs: 2400, loop: false },
  idle_stretch: { durationMs: 2800, loop: false },
  greet_wave: { durationMs: 2400, loop: false },
  happy_bounce: { durationMs: 1600, loop: false },
  learn_eureka: { durationMs: 2400, loop: false },
  curious_tilt: { durationMs: 2200, loop: false },
  confused_hmm: { durationMs: 2400, loop: false },
  think_paw: { durationMs: 2800, loop: true },
  speaking_base: { durationMs: 2800, loop: true },
  listening_base: { durationMs: 2800, loop: true },
  error_deflate: { durationMs: 2400, loop: false, hold: true },
  sleep_enter: { durationMs: 2800, loop: false, hold: true },
  sleep_loop: { durationMs: 5200, loop: true },
  wake_stretch: { durationMs: 2700, loop: false },
  eat_chew: { durationMs: 1600, loop: true },
  play_jump: { durationMs: 2200, loop: true },
  affection_nuzzle: { durationMs: 2800, loop: true },
  stand_idle: { durationMs: 3200, loop: true },
  sit_to_stand: { durationMs: 1100, loop: false },
  stand_to_sit: { durationMs: 1100, loop: false },
  walk_loop: { durationMs: 1000, loop: true },
  trot_loop: { durationMs: 600, loop: true },
  turn_left: { durationMs: 800, loop: true },
  turn_right: { durationMs: 800, loop: true },
  sit_idle: { durationMs: 4200, loop: true },
  idle_sniff: { durationMs: 2200, loop: false },
  idle_bow: { durationMs: 2000, loop: false },
};

export interface ClipPlan {
  clip: ClipName;
  loop: boolean;
  hold: boolean;
  /** Al salir de este estado se encadena wake_stretch (solo sleep). */
  wakeOnExit?: boolean;
}

/** Estado visible → clip base determinista (la IA nunca elige animación). */
export function clipPlanForAction(action: PetAction): ClipPlan {
  switch (action) {
    case "idle":
      return { clip: "idle_breath", loop: true, hold: false };
    case "listening":
      return { clip: "listening_base", loop: true, hold: false };
    case "thinking":
      return { clip: "think_paw", loop: true, hold: false };
    case "speaking":
      return { clip: "speaking_base", loop: true, hold: false };
    case "happy":
      return { clip: "happy_bounce", loop: false, hold: false };
    case "learn":
      return { clip: "learn_eureka", loop: false, hold: false };
    case "curious":
      return { clip: "curious_tilt", loop: false, hold: false };
    case "confused":
      return { clip: "confused_hmm", loop: false, hold: false };
    case "error":
      return { clip: "error_deflate", loop: false, hold: true };
    case "sleep":
      return { clip: "sleep_loop", loop: true, hold: false, wakeOnExit: true };
    case "eat":
      return { clip: "eat_chew", loop: true, hold: false };
    case "play":
      return { clip: "play_jump", loop: true, hold: false };
    case "affection":
      return { clip: "affection_nuzzle", loop: true, hold: false };
  }
}

/** Clip base de idle según energía/mood (bostezo lento vs respiración). */
export function idleBaseClip(energy = 100, moodKey?: string | null): ClipName {
  if (moodKey === "sleepy" || energy < 35) return "idle_bored";
  return "idle_breath";
}

export interface IdleSchedulerContext {
  energy?: number;
  moodKey?: string | null;
  personality?: PersonalityBands;
}

/** Retención en cada secuencia de descanso (pausa sentada / tumbado). */
export const IDLE_REST_HOLD_MS: Readonly<Record<IdleSequenceId, number>> = {
  sit_rest: 8000,
  lie_rest: 11000,
};

/** Duración nominal de la secuencia completa (para cooldown del planificador). */
export const IDLE_SEQUENCE_MS: Readonly<Record<IdleSequenceId, number>> = {
  sit_rest:
    CLIPS.stand_to_sit.durationMs +
    IDLE_REST_HOLD_MS.sit_rest +
    CLIPS.sit_to_stand.durationMs,
  lie_rest:
    CLIPS.sleep_enter.durationMs +
    IDLE_REST_HOLD_MS.lie_rest +
    CLIPS.wake_stretch.durationMs,
};

/**
 * Planificador de micro-comportamientos de reposo (puro, RNG inyectable).
 * Elige un one-shot o una secuencia de descanso cada pocos segundos con pesos
 * según energía, ánimo y personalidad, sin repetir siempre y con cooldown.
 */
export class IdleScheduler {
  private nextAt = 0;
  private last: string | null = null;
  private started = false;

  constructor(private readonly rng: () => number = Math.random) {}

  reset(now: number): void {
    this.started = true;
    this.last = null;
    this.nextAt = now + 4500 + this.rng() * 3500;
  }

  /** Devuelve el siguiente plan de reposo si toca, o null. */
  next(now: number, context: IdleSchedulerContext = {}): IdlePick | null {
    if (!this.started) this.reset(now);
    if (now < this.nextAt) return null;
    const picked = this.pick(context);
    this.last = picked.kind === "clip" ? picked.clip : picked.id;
    const gap = 3800 + this.rng() * 5200 - this.patienceDiscount(context);
    const duration =
      picked.kind === "clip" ? CLIPS[picked.clip].durationMs : IDLE_SEQUENCE_MS[picked.id];
    this.nextAt = now + duration + Math.max(1800, gap);
    return picked;
  }

  private patienceDiscount(context: IdleSchedulerContext): number {
    const p = context.personality ?? {};
    let discount = 0;
    if (p.sociability === "high") discount += 700;
    if (p.curiosity === "high") discount += 500;
    if (p.patience === "low") discount += 500;
    if (p.patience === "high") discount -= 600;
    return discount;
  }

  private pick(context: IdleSchedulerContext): IdlePick {
    const energy =
      typeof context.energy === "number" && Number.isFinite(context.energy)
        ? Math.max(0, Math.min(100, context.energy))
        : 100;
    const mood = context.moodKey ?? null;
    const p = context.personality ?? {};
    const sleepy = mood === "sleepy" || energy < 30;
    const sad = mood === "sad";
    const weights: Record<OneShotIdleClip, number> = sleepy
      ? {
          idle_yawn: 3.2,
          idle_shift: 1.2,
          idle_stretch: 0.35,
          idle_look: 0.8,
          greet_wave: 0.05,
          idle_sniff: 0.5,
          idle_bow: 0.15,
        }
      : sad
        ? {
            idle_look: 1.6,
            idle_shift: 1.6,
            idle_yawn: 1.1,
            idle_stretch: 0.5,
            greet_wave: 0.05,
            idle_sniff: 0.3,
            idle_bow: 0.1,
          }
        : {
            idle_look: 3,
            idle_shift: 2,
            idle_stretch: 1.2,
            idle_yawn: energy < 55 ? 1.8 : 0.7,
            greet_wave: p.sociability === "high" ? 1.1 : p.sociability === "low" ? 0.1 : 0.35,
            idle_sniff: 1.2,
            idle_bow: 0.9,
          };
    if (p.curiosity === "high") {
      weights.idle_look *= 1.35;
      weights.idle_sniff *= 1.5;
    }
    if (p.curiosity === "low") {
      weights.idle_look *= 0.75;
      weights.idle_sniff *= 0.6;
    }
    if (p.humor === "high") {
      weights.idle_stretch *= 1.2;
      weights.idle_bow *= 1.5;
    }
    if (p.humor === "low") weights.idle_bow *= 0.6;
    if (p.affection === "high") {
      weights.greet_wave *= 1.3;
      weights.idle_bow *= 1.15;
    }
    const sequenceWeights: Record<IdleSequenceId, number> = {
      sit_rest:
        (energy >= 35 ? 1.5 : 1.8) *
        (p.patience === "high" ? 1.35 : p.patience === "low" ? 0.7 : 1),
      lie_rest: mood === "sleepy" || energy < 45 ? 2.2 * (p.patience === "high" ? 1.25 : 1) : 0,
    };
    type Entry = { key: string; pick: IdlePick; weight: number };
    const entries: Entry[] = [];
    for (const [clip, weight] of Object.entries(weights) as Array<[OneShotIdleClip, number]>) {
      entries.push({ key: clip, pick: { kind: "clip", clip }, weight });
    }
    for (const [id, weight] of Object.entries(sequenceWeights) as Array<
      [IdleSequenceId, number]
    >) {
      if (weight > 0) entries.push({ key: id, pick: { kind: "sequence", id }, weight });
    }
    for (const e of entries) {
      if (this.last === e.key) e.weight *= 0.2;
    }
    const total = entries.reduce((sum, e) => sum + e.weight, 0);
    let roll = this.rng() * total;
    for (const e of entries) {
      roll -= e.weight;
      if (roll <= 0) return e.pick;
    }
    return entries[entries.length - 1].pick;
  }
}
