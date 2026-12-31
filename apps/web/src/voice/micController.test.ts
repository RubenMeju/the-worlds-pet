import { describe, expect, it, vi } from "vitest";

import {
  VoiceRecorder,
  computeRms,
  pickRecordingMimeType,
  type VoiceRecorderDeps,
} from "./micController.js";

describe("micrófono (puro)", () => {
  it("elige el primer MIME soportado y cae al del navegador si ninguno", () => {
    expect(pickRecordingMimeType((m) => m === "audio/webm")).toBe("audio/webm");
    expect(pickRecordingMimeType(() => false)).toBeUndefined();
  });

  it("computeRms acota a 0..1 y trata el silencio como 0", () => {
    expect(computeRms([])).toBe(0);
    expect(computeRms([0, 0, 0])).toBe(0);
    expect(computeRms([0.5, -0.5])).toBeCloseTo(0.5);
    expect(computeRms([2, 2])).toBe(1);
  });
});

class FakeMediaRecorder extends EventTarget {
  static isTypeSupported(mime: string): boolean {
    return mime.startsWith("audio/webm");
  }
  state: "inactive" | "recording" | "paused" = "inactive";
  mimeType = "audio/webm;codecs=opus";
  constructor(
    stream: MediaStream,
    options?: MediaRecorderOptions,
  ) {
    super();
    void stream;
    if (options?.mimeType) this.mimeType = options.mimeType;
  }
  start(): void {
    this.state = "recording";
    this.dispatchEvent(
      new Event("dataavailable") as BlobEvent,
    );
    const withData = new Event("dataavailable") as BlobEvent;
    Object.defineProperty(withData, "data", {
      value: new Blob(["audio"], { type: "audio/webm" }),
    });
    this.dispatchEvent(withData);
  }
  stop(): void {
    this.state = "inactive";
    this.dispatchEvent(new Event("stop"));
  }
  pause(): void {}
  resume(): void {}
  requestData(): void {}
  addEventListener(...args: Parameters<EventTarget["addEventListener"]>): void {
    super.addEventListener(...(args as [string, EventListener]));
  }
  removeEventListener(...args: Parameters<EventTarget["removeEventListener"]>): void {
    super.removeEventListener(...(args as [string, EventListener]));
  }
}

function fakeDeps(trackStop: () => void): VoiceRecorderDeps {
  const stream = {
    getTracks: () => [{ stop: trackStop }],
  } as unknown as MediaStream;
  const analyser = {
    fftSize: 4,
    getFloatTimeDomainData(data: Float32Array) {
      data.fill(0.5);
    },
  };
  const ctx = {
    createAnalyser: () => analyser,
    createMediaStreamSource: () => ({
      connect: vi.fn(),
      disconnect: vi.fn(),
    }),
  };
  return {
    mediaDevices: { getUserMedia: async () => stream },
    mediaRecorderCtor: FakeMediaRecorder as unknown as typeof MediaRecorder,
    getContext: () => ctx as unknown as AudioContext,
    resumeContext: () => {},
  };
}

describe("VoiceRecorder con fakes", () => {
  it("start → sampleLevel → stop devuelve el blob y suelta las pistas", async () => {
    const trackStop = vi.fn();
    const recorder = new VoiceRecorder(fakeDeps(trackStop));
    await recorder.start();
    expect(recorder.recording).toBe(true);
    expect(recorder.sampleLevel()).toBeGreaterThan(0);
    const blob = await recorder.stop();
    expect(blob.size).toBeGreaterThan(0);
    expect(trackStop).toHaveBeenCalled();
    expect(recorder.recording).toBe(false);
  });

  it("cancel descarta y suelta las pistas", async () => {
    const trackStop = vi.fn();
    const recorder = new VoiceRecorder(fakeDeps(trackStop));
    await recorder.start();
    recorder.cancel();
    expect(recorder.recording).toBe(false);
    expect(trackStop).toHaveBeenCalled();
  });
});
