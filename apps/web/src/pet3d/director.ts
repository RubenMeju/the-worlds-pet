import type { PetAction } from "./PetViewport.js";

/**
 * Director de animación puro (S4, PROJECT_SPEC §11).
 *
 * Convierte eventos de interacción en un estado visible con prioridades y
 * duración mínima para que la cara no parpadee entre estados:
 *   error > reacción transitoria > speaking > thinking > listening > idle/sleep
 *
 * No conoce React, DOM, Three.js ni el proveedor de IA: es un autómata
 * determinista y testeable. El canvas solo consume `action`; las capas
 * (mirada ambiental, boca, parpadeo) siguen viviendo en `rig.ts`/canvas.
 */

export type DirectorEvent =
  | { type: "focus" }
  | { type: "blur" }
  | { type: "interact" }
  | { type: "mic_start" }
  | { type: "mic_level"; level?: number }
  | { type: "mic_stop" }
  | { type: "transcribing" }
  | { type: "transcribe_done" }
  | { type: "send" }
  | { type: "response" }
  | { type: "speech_done"; action: PetAction; durationMs?: number }
  | { type: "reaction"; action: PetAction; durationMs?: number }
  | { type: "care"; action: "feed" | "pet" | "play" }
  | { type: "audio_start" }
  | { type: "audio_end" }
  | { type: "error" }
  | { type: "idle_timeout" }
  | { type: "cancel" };

export interface PetDirectorOptions {
  /** Tiempo sin interacción antes de dormir (ms). */
  sleepAfterMs?: number;
  /** Duración mínima de un estado antes de aceptar uno de menor prioridad. */
  minDwellMs?: number;
}

export interface DirectorSnapshot {
  action: PetAction;
  since: number;
}

const PRIORITY: Record<PetAction, number> = {
  error: 7,
  learn: 6,
  happy: 6,
  curious: 6,
  confused: 6,
  play: 6,
  eat: 6,
  affection: 6,
  speaking: 5,
  thinking: 4,
  listening: 3,
  idle: 1,
  sleep: 0,
};

export const DIRECTOR_REACTION_MS: Readonly<Record<string, number>> = {
  learn: 2400,
  happy: 1600,
  curious: 2200,
  confused: 2400,
  eat: 2000,
  play: 2600,
  affection: 2800,
  idle: 0,
  sleep: 0,
};

export const CARE_ACTION_TO_PET: Readonly<
  Record<"feed" | "pet" | "play", PetAction>
> = {
  feed: "eat",
  pet: "affection",
  play: "play",
};

const DEFAULT_SLEEP_AFTER_MS = 45_000;
const DEFAULT_MIN_DWELL_MS = 250;

export class PetDirector {
  private sleepAfterMs: number;
  private readonly minDwellMs: number;
  private current: PetAction = "idle";
  private since = 0;
  private lastInteraction = 0;
  private started = false;
  private focused = false;
  private micActive = false;
  private transcribing = false;
  private thinking = false;
  private speaking = false;
  private audioPlaying = false;
  private error = false;
  private reaction: { action: PetAction; until: number } | null = null;

  constructor(options: PetDirectorOptions = {}) {
    this.sleepAfterMs = options.sleepAfterMs ?? DEFAULT_SLEEP_AFTER_MS;
    this.minDwellMs = options.minDwellMs ?? DEFAULT_MIN_DWELL_MS;
  }

  /**
   * Actualiza el tiempo de inactividad para dormir sin recrear el director.
   * La fase del día cambia 4 veces al día: conservar el estado evita cortar
   * una respuesta en curso (speaking/thinking) al cruzar el minuto de cambio.
   */
  setSleepAfterMs(ms: number): void {
    if (Number.isFinite(ms) && ms > 0) this.sleepAfterMs = ms;
  }

  dispatch(event: DirectorEvent, now: number): PetAction {
    if (!this.started) {
      this.started = true;
      this.lastInteraction = now;
      this.since = now;
    }
    switch (event.type) {
      case "focus":
        this.focused = true;
        this.error = false;
        this.lastInteraction = now;
        break;
      case "blur":
        this.focused = false;
        break;
      case "interact":
        this.lastInteraction = now;
        this.error = false;
        break;
      case "mic_start":
        this.micActive = true;
        this.error = false;
        this.lastInteraction = now;
        break;
      case "mic_level":
        this.lastInteraction = now;
        break;
      case "mic_stop":
        this.micActive = false;
        break;
      case "transcribing":
        this.transcribing = true;
        this.lastInteraction = now;
        break;
      case "transcribe_done":
        this.transcribing = false;
        this.micActive = false;
        this.lastInteraction = now;
        break;
      case "send":
        this.thinking = true;
        this.speaking = false;
        this.audioPlaying = false;
        this.transcribing = false;
        this.reaction = null;
        this.error = false;
        this.lastInteraction = now;
        break;
      case "response":
        this.thinking = false;
        this.transcribing = false;
        this.speaking = true;
        this.error = false;
        this.reaction = null;
        this.lastInteraction = now;
        break;
      case "audio_start":
        this.audioPlaying = true;
        this.error = false;
        this.lastInteraction = now;
        break;
      case "audio_end":
        this.audioPlaying = false;
        this.lastInteraction = now;
        break;
      case "speech_done":
        this.speaking = false;
        this.audioPlaying = false;
        this.thinking = false;
        this.transcribing = false;
        this.startReaction(event.action, event.durationMs, now);
        break;
      case "reaction":
        this.startReaction(event.action, event.durationMs, now);
        break;
      case "care":
        this.startReaction(CARE_ACTION_TO_PET[event.action], undefined, now);
        this.error = false;
        break;
      case "error":
        this.error = true;
        this.thinking = false;
        this.speaking = false;
        this.transcribing = false;
        this.micActive = false;
        this.audioPlaying = false;
        this.reaction = null;
        break;
      case "idle_timeout":
        this.focused = false;
        this.micActive = false;
        this.lastInteraction = now - this.sleepAfterMs;
        break;
      case "cancel":
        this.focused = false;
        this.micActive = false;
        this.transcribing = false;
        this.thinking = false;
        this.speaking = false;
        this.audioPlaying = false;
        this.error = false;
        this.reaction = null;
        this.lastInteraction = now;
        break;
      default:
        break;
    }
    return this.tick(now);
  }

  private startReaction(action: PetAction, durationMs: number | undefined, now: number): void {
    const duration =
      durationMs ?? DIRECTOR_REACTION_MS[action] ?? DIRECTOR_REACTION_MS.happy;
    this.lastInteraction = now;
    if (action === "idle" || action === "sleep" || duration <= 0) {
      this.reaction = null;
      return;
    }
    this.reaction = { action, until: now + duration };
  }

  private desired(now: number): PetAction {
    if (this.error) return "error";
    if (this.reaction !== null) {
      if (now < this.reaction.until) return this.reaction.action;
      this.reaction = null;
    }
    if (this.speaking || this.audioPlaying) return "speaking";
    if (this.thinking || this.transcribing) return "thinking";
    // Dormir por inactividad tiene prioridad sobre el foco del composer: si
    // el usuario deja el campo enfocado y no interactúa, Meli se duerme.
    if (now - this.lastInteraction >= this.sleepAfterMs) return "sleep";
    if (this.micActive || this.focused) return "listening";
    return "idle";
  }

  tick(now: number): PetAction {
    if (!this.started) {
      this.started = true;
      this.lastInteraction = now;
      this.since = now;
    }
    const next = this.desired(now);
    if (next === this.current) return this.current;
    const higher = PRIORITY[next] > PRIORITY[this.current];
    const dwellElapsed = now - this.since >= this.minDwellMs;
    // Un estado de mayor prioridad entra de inmediato; uno de menor prioridad
    // espera a que el actual haya durado su dwell mínimo (sin parpadeo).
    if (higher || dwellElapsed || this.current === "idle") {
      this.current = next;
      this.since = now;
    }
    return this.current;
  }

  get snapshot(): DirectorSnapshot {
    return { action: this.current, since: this.since };
  }
}
