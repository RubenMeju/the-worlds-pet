import type { WorldPhase } from "../world/useTimeOfDay.js";

/**
 * Capa de sonido del mundo (Sprint 4, dirección de arte).
 *
 * La home deja de ser una película muda: brisa (ruido filtrado con LFO),
 * grillos programados al ocaso y la noche (nunca de día), y cues
 * sintetizados — campanita al enviar, destello al aprender, pop al cuidar,
 * blip grave al fallar. Todo WebAudio generativo, sin archivos.
 *
 * Políticas: OFF por defecto (preferencia persistida), el AudioContext se
 * crea/retoma sobre un gesto del usuario (autoplay), y se suspende con la
 * pestaña oculta. Las especificaciones de cues y la lógica de grillos son
 * datos puros testeables; nada de esto arranca en render estático.
 */

export type SoundCue = "send" | "learn" | "care" | "error";

const STORAGE_KEY = "worldpet.sound";

/** ¿La fase admite grillos? Solo ocaso y noche. */
export function cricketsForPhase(phase: WorldPhase): boolean {
  return phase === "dusk" || phase === "night";
}

/** Especificación de cada cue (puro, testeable). */
export const CUE_SPECS: Readonly<Record<SoundCue, { gain: number; seconds: number }>> = {
  send: { gain: 0.16, seconds: 0.55 },
  learn: { gain: 0.14, seconds: 0.5 },
  care: { gain: 0.12, seconds: 0.18 },
  error: { gain: 0.1, seconds: 0.32 },
};

export function readSoundEnabled(): boolean {
  if (typeof window === "undefined") return false;
  try {
    return window.localStorage.getItem(STORAGE_KEY) === "1";
  } catch {
    return false;
  }
}

export function writeSoundEnabled(enabled: boolean): void {
  if (typeof window === "undefined") return;
  try {
    window.localStorage.setItem(STORAGE_KEY, enabled ? "1" : "0");
  } catch {
    // Sin persistencia: la preferencia vive solo en esta carga.
  }
}

interface Stoppable {
  stop: () => void;
}

export class WorldAudio {
  private ctx: AudioContext | null = null;
  private master: GainNode | null = null;
  private ambient: Stoppable[] = [];
  private cricketTimer: number | null = null;
  private gestureBound = false;
  private visibilityBound = false;
  private phase: WorldPhase = "night";
  private enabled = false;

  isEnabled(): boolean {
    return this.enabled;
  }

  /** Enciende el mundo sonoro. Crear/retomar el AudioContext fuera de un
   *  gesto deja el contexto suspendido: se remite con el primer clic. */
  enable(): void {
    if (typeof window === "undefined") return;
    this.enabled = true;
    if (!this.ctx) {
      const Ctor =
        window.AudioContext ??
        (window as unknown as { webkitAudioContext?: typeof AudioContext })
          .webkitAudioContext;
      if (!Ctor) return;
      this.ctx = new Ctor();
      this.master = this.ctx.createGain();
      this.master.gain.value = 0.9;
      this.master.connect(this.ctx.destination);
    }
    void this.ctx.resume().catch(() => {});
    this.startAmbient();
    this.bindGestureResume();
    this.bindVisibility();
  }

  disable(): void {
    this.enabled = false;
    this.stopAmbient();
    if (this.ctx && this.ctx.state === "running") void this.ctx.suspend().catch(() => {});
  }

  setPhase(phase: WorldPhase): void {
    this.phase = phase;
  }

  playCue(name: SoundCue): void {
    if (!this.enabled || !this.ctx || !this.master) return;
    const ctx = this.ctx;
    switch (name) {
      case "send":
        this.chime(ctx);
        break;
      case "learn":
        this.sparkle(ctx);
        break;
      case "care":
        this.pop(ctx);
        break;
      case "error":
        this.errorBlip(ctx);
        break;
    }
  }

  // --- Ambiente ---------------------------------------------------------

  private startAmbient(): void {
    const ctx = this.ctx;
    const master = this.master;
    if (!ctx || !master) return;
    this.stopAmbient();
    this.ambient.push(this.wind(ctx, master));
    this.scheduleCricket();
  }

  private stopAmbient(): void {
    for (const node of this.ambient) node.stop();
    this.ambient = [];
    if (this.cricketTimer != null) {
      window.clearTimeout(this.cricketTimer);
      this.cricketTimer = null;
    }
  }

  /** Brisa: ruido marrón en loop por un lowpass cuya frecuencia respira
   *  con un LFO lentísimo. */
  private wind(ctx: AudioContext, dest: AudioNode): Stoppable {
    const seconds = 2;
    const bufferSize = Math.floor(ctx.sampleRate * seconds);
    const buffer = ctx.createBuffer(1, bufferSize, ctx.sampleRate);
    const data = buffer.getChannelData(0);
    let last = 0;
    for (let i = 0; i < bufferSize; i++) {
      const white = Math.random() * 2 - 1;
      last = (last + 0.02 * white) / 1.02;
      data[i] = last * 3.5;
    }
    const src = ctx.createBufferSource();
    src.buffer = buffer;
    src.loop = true;
    const filter = ctx.createBiquadFilter();
    filter.type = "lowpass";
    filter.frequency.value = 320;
    filter.Q.value = 0.6;
    const gain = ctx.createGain();
    gain.gain.value = 0.045;
    const lfo = ctx.createOscillator();
    lfo.frequency.value = 0.07;
    const lfoGain = ctx.createGain();
    lfoGain.gain.value = 150;
    lfo.connect(lfoGain);
    lfoGain.connect(filter.frequency);
    src.connect(filter);
    filter.connect(gain);
    gain.connect(dest);
    src.start();
    lfo.start();
    return {
      stop: () => {
        try {
          src.stop();
          lfo.stop();
        } catch {
          // Nodos ya detenidos: nada que hacer.
        }
      },
    };
  }

  /** Grillos: chirps espaciados aleatorios, solo en ocaso y noche. */
  private scheduleCricket(): void {
    if (this.cricketTimer != null) window.clearTimeout(this.cricketTimer);
    const delay = 900 + Math.random() * 2600;
    this.cricketTimer = window.setTimeout(() => {
      if (this.enabled && this.ctx && this.master && cricketsForPhase(this.phase)) {
        this.chirp(this.ctx, this.master);
      }
      if (this.enabled) this.scheduleCricket();
    }, delay);
  }

  private chirp(ctx: AudioContext, dest: AudioNode): void {
    const now = ctx.currentTime;
    const pulses = 3 + Math.floor(Math.random() * 3);
    for (let i = 0; i < pulses; i++) {
      const t = now + i * 0.09;
      const osc = ctx.createOscillator();
      osc.type = "triangle";
      osc.frequency.value = 4100 + Math.random() * 500;
      const gain = ctx.createGain();
      gain.gain.setValueAtTime(0.0001, t);
      gain.gain.linearRampToValueAtTime(0.03, t + 0.012);
      gain.gain.exponentialRampToValueAtTime(0.0001, t + 0.06);
      osc.connect(gain);
      gain.connect(dest);
      osc.start(t);
      osc.stop(t + 0.08);
    }
  }

  // --- Cues -------------------------------------------------------------

  private envelope(ctx: AudioContext, at: number, gain: number, seconds: number): GainNode {
    const g = ctx.createGain();
    g.gain.setValueAtTime(0.0001, at);
    g.gain.linearRampToValueAtTime(gain, at + 0.01);
    g.gain.exponentialRampToValueAtTime(0.0001, at + seconds);
    return g;
  }

  /** Campanita al enviar: FM suave, el idioma de «tu mensaje viaja». */
  private chime(ctx: AudioContext): void {
    if (!this.master) return;
    const { gain, seconds } = CUE_SPECS.send;
    const now = ctx.currentTime;
    const carrier = ctx.createOscillator();
    carrier.frequency.value = 660;
    const mod = ctx.createOscillator();
    mod.frequency.value = 990;
    const modGain = ctx.createGain();
    modGain.gain.value = 420;
    mod.connect(modGain);
    modGain.connect(carrier.frequency);
    const env = this.envelope(ctx, now, gain, seconds);
    carrier.connect(env);
    env.connect(this.master);
    carrier.start(now);
    mod.start(now);
    carrier.stop(now + seconds);
    mod.stop(now + seconds);
  }

  /** Destello al aprender: arpegio ascendente de tres puntitos de luz. */
  private sparkle(ctx: AudioContext): void {
    if (!this.master) return;
    const { gain, seconds } = CUE_SPECS.learn;
    const now = ctx.currentTime;
    const notes = [880, 1320, 1760];
    notes.forEach((freq, i) => {
      const at = now + i * 0.07;
      const osc = ctx.createOscillator();
      osc.type = "sine";
      osc.frequency.value = freq;
      const env = this.envelope(ctx, at, gain, Math.min(seconds, 0.22));
      osc.connect(env);
      env.connect(this.master!);
      osc.start(at);
      osc.stop(at + 0.24);
    });
  }

  /** Pop al cuidar: burbuja corta que cae de tono. */
  private pop(ctx: AudioContext): void {
    if (!this.master) return;
    const { gain, seconds } = CUE_SPECS.care;
    const now = ctx.currentTime;
    const osc = ctx.createOscillator();
    osc.type = "sine";
    osc.frequency.setValueAtTime(300, now);
    osc.frequency.exponentialRampToValueAtTime(170, now + seconds);
    const env = this.envelope(ctx, now, gain, seconds);
    osc.connect(env);
    env.connect(this.master);
    osc.start(now);
    osc.stop(now + seconds);
  }

  /** Blip grave al fallar: discreto, sin drama. */
  private errorBlip(ctx: AudioContext): void {
    if (!this.master) return;
    const { gain, seconds } = CUE_SPECS.error;
    const now = ctx.currentTime;
    const osc = ctx.createOscillator();
    osc.type = "sine";
    osc.frequency.setValueAtTime(200, now);
    osc.frequency.exponentialRampToValueAtTime(140, now + seconds);
    const env = this.envelope(ctx, now, gain, seconds);
    osc.connect(env);
    env.connect(this.master);
    osc.start(now);
    osc.stop(now + seconds);
  }

  // --- Políticas de autoplay / visibilidad ------------------------------

  private bindGestureResume(): void {
    if (this.gestureBound || typeof window === "undefined") return;
    this.gestureBound = true;
    const resume = () => {
      if (this.enabled && this.ctx && this.ctx.state === "suspended") {
        void this.ctx.resume().catch(() => {});
      }
    };
    window.addEventListener("pointerdown", resume, { passive: true });
    window.addEventListener("keydown", resume);
  }

  private bindVisibility(): void {
    if (this.visibilityBound || typeof document === "undefined") return;
    this.visibilityBound = true;
    document.addEventListener("visibilitychange", () => {
      if (!this.ctx) return;
      if (document.hidden) {
        if (this.ctx.state === "running") void this.ctx.suspend().catch(() => {});
      } else if (this.enabled && this.ctx.state === "suspended") {
        void this.ctx.resume().catch(() => {});
      }
    });
  }
}

/** Motor único para toda la app. */
export const worldAudio = new WorldAudio();
