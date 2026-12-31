/**
 * Reproductor TTS (S6): sintetiza por trozos (≤500 caracteres), decodifica y
 * reproduce en orden por el contexto compartido, alimentando el nivel RMS y
 * el progreso que lee el canvas. Cancelable (barge-in): aborta peticiones,
 * para las fuentes y desconecta el analizador. Nada se persiste; los buffers
 * de la última respuesta quedan en memoria solo para «reescuchar».
 */

import { chunkSpeechText, type SpeechAudioState } from "../pet3d/speech.js";
import { getSharedAudioContext, resumeSharedAudioContext } from "./audioContext.js";
import { computeRms } from "./micController.js";

export interface VoiceOutputCallbacks {
  onStart?: () => void;
  onProgress?: (progress: number) => void;
  onEnd?: () => void;
  onError?: (error: unknown) => void;
}

export interface VoiceOutputDeps {
  synthesize: (text: string, language: string, signal: AbortSignal) => Promise<Blob>;
  getContext?: () => AudioContext | null;
  resumeContext?: () => void;
}

export class VoiceOutputController {
  private readonly deps: VoiceOutputDeps;
  private readonly state: SpeechAudioState;
  private generation = 0;
  private abort: AbortController | null = null;
  private sources: AudioBufferSourceNode[] = [];
  private analyser: AnalyserNode | null = null;
  private meterTimer: number | null = null;
  private lastBuffers: AudioBuffer[] = [];
  private lastText = "";
  private lastLanguage = "es";
  private levelSmooth = 0;

  constructor(
    state: SpeechAudioState,
    deps: VoiceOutputDeps,
  ) {
    this.state = state;
    this.deps = deps;
  }

  get canReplay(): boolean {
    return this.lastBuffers.length > 0;
  }

  get lastPlayText(): string {
    return this.lastText;
  }

  get lastPlayLanguage(): string {
    return this.lastLanguage;
  }

  async play(
    text: string,
    language: string,
    callbacks: VoiceOutputCallbacks = {},
  ): Promise<void> {
    const chunks = chunkSpeechText(text);
    if (chunks.length === 0) {
      callbacks.onEnd?.();
      return;
    }
    this.stop();
    const generation = this.generation;
    const controller = new AbortController();
    this.abort = controller;
    let buffers: AudioBuffer[];
    try {
      const ctx = this.deps.getContext?.() ?? getSharedAudioContext();
      if (!ctx) throw new Error("AudioContext no disponible");
      this.deps.resumeContext?.() ?? resumeSharedAudioContext();
      buffers = [];
      for (const chunk of chunks) {
        if (generation !== this.generation) return;
        const blob = await this.deps.synthesize(chunk, language, controller.signal);
        if (generation !== this.generation) return;
        buffers.push(await ctx.decodeAudioData(await blob.arrayBuffer()));
      }
    } catch (error) {
      if (generation === this.generation) callbacks.onError?.(error);
      return;
    }
    if (generation !== this.generation || buffers.length === 0) return;
    this.lastBuffers = buffers;
    this.lastText = text;
    this.lastLanguage = language;
    this.playBuffers(buffers, text, callbacks, generation);
  }

  replay(callbacks: VoiceOutputCallbacks = {}): boolean {
    if (this.lastBuffers.length === 0) return false;
    this.stop();
    const generation = this.generation;
    this.playBuffers(this.lastBuffers, this.lastText, callbacks, generation);
    return true;
  }

  /** Olvida la última respuesta (p. ej. al cambiar de voz en el laboratorio). */
  clear(): void {
    this.stop();
    this.lastBuffers = [];
    this.lastText = "";
  }

  stop(): void {
    this.generation += 1;
    this.abort?.abort();
    this.abort = null;
    for (const source of this.sources) {
      try {
        source.stop();
      } catch {
        // Ya terminó: desconectar es suficiente.
      }
      try {
        source.disconnect();
      } catch {
        // Ídem.
      }
    }
    this.sources = [];
    this.analyser?.disconnect();
    this.analyser = null;
    if (this.meterTimer !== null) {
      window.clearInterval(this.meterTimer);
      this.meterTimer = null;
    }
    this.state.level = null;
    this.state.progress = null;
    this.levelSmooth = 0;
  }

  private playBuffers(
    buffers: AudioBuffer[],
    text: string,
    callbacks: VoiceOutputCallbacks,
    generation: number,
  ): void {
    const ctx = this.deps.getContext?.() ?? getSharedAudioContext();
    if (!ctx) {
      callbacks.onError?.(new Error("AudioContext no disponible"));
      return;
    }
    this.deps.resumeContext?.() ?? resumeSharedAudioContext();
    this.analyser = ctx.createAnalyser();
    this.analyser.fftSize = 512;
    this.analyser.connect(ctx.destination);
    const totalChars = Math.max(1, Array.from(text).length);
    const chunkChars = chunkSpeechText(text).map((chunk) => Array.from(chunk).length);
    const totalDuration = buffers.reduce((sum, buffer) => sum + buffer.duration, 0);
    const startedAt = ctx.currentTime + 0.05;
    let offset = startedAt;
    this.sources = buffers.map((buffer, index) => {
      const source = ctx.createBufferSource();
      source.buffer = buffer;
      source.connect(this.analyser as AnalyserNode);
      source.start(offset);
      offset += buffer.duration;
      if (index === buffers.length - 1) {
        source.onended = () => {
          if (generation !== this.generation) return;
          this.state.level = null;
          this.state.progress = null;
          if (this.meterTimer !== null) {
            window.clearInterval(this.meterTimer);
            this.meterTimer = null;
          }
          callbacks.onProgress?.(1);
          callbacks.onEnd?.();
        };
      }
      return source;
    });
    callbacks.onStart?.();
    const meter = () => {
      if (generation !== this.generation) return;
      const elapsed = Math.min(
        totalDuration,
        Math.max(0, ctx.currentTime - startedAt),
      );
      // Progreso por caracteres: proporcional dentro del último trozo,
      // acumulado por los anteriores (aprox. monótona y suficiente).
      let consumed = 0;
      let remaining = elapsed;
      for (let i = 0; i < buffers.length; i += 1) {
        const buffer = buffers[i] as AudioBuffer;
        const chars = chunkChars[i] ?? 0;
        if (remaining >= buffer.duration) {
          consumed += chars;
          remaining -= buffer.duration;
        } else {
          consumed += buffer.duration > 0 ? (remaining / buffer.duration) * chars : 0;
          break;
        }
      }
      const progress = Math.min(1, consumed / totalChars);
      let level = 0;
      if (this.analyser) {
        const data = new Float32Array(this.analyser.fftSize);
        this.analyser.getFloatTimeDomainData(data);
        const raw = computeRms(data);
        this.levelSmooth = Math.max(Math.min(1, raw * 2.2), this.levelSmooth * 0.7);
        level = this.levelSmooth;
      }
      this.state.level = level;
      this.state.progress = progress;
      callbacks.onProgress?.(progress);
    };
    meter();
    this.meterTimer = window.setInterval(meter, 50);
  }
}
