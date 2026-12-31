/**
 * Controlador de micrófono push-to-talk (S5) con dependencias inyectables.
 *
 * Nada toca el DOM al importar el módulo: todo acceso a `navigator`,
 * `MediaRecorder` y `AudioContext` va por funciones/fábricas, para poder
 * probarlo con fakes en Vitest sin navegador real. El audio grabado vive
 * solo en memoria (chunks del recorder); al parar se sueltan las pistas.
 */

import { getSharedAudioContext, resumeSharedAudioContext } from "./audioContext.js";

export interface MediaDevicesLike {
  getUserMedia(constraints: MediaStreamConstraints): Promise<MediaStream>;
}

export interface VoiceRecorderDeps {
  mediaDevices?: MediaDevicesLike;
  mediaRecorderCtor?: typeof MediaRecorder;
  getContext?: () => AudioContext | null;
  resumeContext?: () => void;
}

const MIME_CANDIDATES = [
  "audio/webm;codecs=opus",
  "audio/webm",
  "audio/mp4",
  "audio/ogg;codecs=opus",
] as const;

/** Primer MIME que el navegador sabe grabar (undefined = el del navegador). */
export function pickRecordingMimeType(
  isTypeSupported: (mime: string) => boolean,
): string | undefined {
  for (const mime of MIME_CANDIDATES) {
    if (isTypeSupported(mime)) return mime;
  }
  return undefined;
}

/** RMS 0..1 de una muestra float (puro, testeable). */
export function computeRms(samples: ArrayLike<number>): number {
  if (samples.length === 0) return 0;
  let sum = 0;
  for (let i = 0; i < samples.length; i += 1) {
    const value = samples[i] ?? 0;
    sum += value * value;
  }
  return Math.min(1, Math.sqrt(sum / samples.length));
}

export function browserVoiceSupported(): boolean {
  return (
    typeof navigator !== "undefined" &&
    "mediaDevices" in navigator &&
    typeof navigator.mediaDevices?.getUserMedia === "function" &&
    typeof window !== "undefined" &&
    typeof window.MediaRecorder !== "undefined"
  );
}

function browserDeps(): VoiceRecorderDeps {
  return {
    mediaDevices: navigator.mediaDevices as MediaDevicesLike,
    mediaRecorderCtor: window.MediaRecorder,
    getContext: getSharedAudioContext,
    resumeContext: resumeSharedAudioContext,
  };
}

export class VoiceRecorder {
  private readonly deps: VoiceRecorderDeps;
  private recorder: MediaRecorder | null = null;
  private stream: MediaStream | null = null;
  private source: MediaStreamAudioSourceNode | null = null;
  private analyser: AnalyserNode | null = null;
  private chunks: Blob[] = [];
  private level = 0;
  private resolveStop: ((blob: Blob) => void) | null = null;

  constructor(deps: VoiceRecorderDeps = browserDeps()) {
    this.deps = deps;
  }

  get recording(): boolean {
    return this.recorder !== null && this.recorder.state !== "inactive";
  }

  async start(): Promise<void> {
    const { mediaDevices, mediaRecorderCtor } = this.deps;
    if (!mediaDevices || !mediaRecorderCtor) {
      throw new DOMException("Microphone recording is not supported", "NotSupportedError");
    }
    this.deps.resumeContext?.();
    this.stream = await mediaDevices.getUserMedia({
      audio: { echoCancellation: true, noiseSuppression: true },
    });
    const mimeType = pickRecordingMimeType((mime) =>
      mediaRecorderCtor.isTypeSupported(mime),
    );
    this.recorder = new mediaRecorderCtor(
      this.stream,
      mimeType ? { mimeType } : undefined,
    );
    this.chunks = [];
    this.recorder.addEventListener("dataavailable", (event) => {
      if (event.data && event.data.size > 0) this.chunks.push(event.data);
    });
    this.recorder.addEventListener("stop", () => {
      const blob = new Blob(this.chunks, {
        type: this.recorder?.mimeType || mimeType || "audio/webm",
      });
      this.cleanup();
      const resolve = this.resolveStop;
      this.resolveStop = null;
      resolve?.(blob);
    });
    const ctx = this.deps.getContext?.();
    if (ctx) {
      this.analyser = ctx.createAnalyser();
      this.analyser.fftSize = 512;
      this.source = ctx.createMediaStreamSource(this.stream);
      this.source.connect(this.analyser);
    }
    this.level = 0;
    this.recorder.start();
  }

  /** Nivel RMS suavizado 0..1 para el director (mic_level). */
  sampleLevel(): number {
    if (!this.analyser) return 0;
    const data = new Float32Array(this.analyser.fftSize);
    this.analyser.getFloatTimeDomainData(data);
    const raw = computeRms(data);
    this.level = Math.max(Math.min(1, raw * 2.2), this.level * 0.7);
    return this.level;
  }

  stop(): Promise<Blob> {
    if (!this.recorder || this.recorder.state === "inactive") {
      return Promise.resolve(new Blob([], { type: "audio/webm" }));
    }
    const stopped = new Promise<Blob>((resolve) => {
      this.resolveStop = resolve;
    });
    this.recorder.stop();
    return stopped;
  }

  cancel(): void {
    this.chunks = [];
    this.resolveStop = null;
    if (this.recorder && this.recorder.state !== "inactive") {
      this.recorder.stop();
    } else {
      this.cleanup();
    }
  }

  private cleanup(): void {
    try {
      this.source?.disconnect();
    } catch {
      // El nodo ya pudo desconectarse; soltar las pistas es lo importante.
    }
    this.source = null;
    this.analyser = null;
    this.stream?.getTracks().forEach((track) => track.stop());
    this.stream = null;
    this.recorder = null;
    this.level = 0;
  }
}
