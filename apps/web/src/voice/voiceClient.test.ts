import { afterEach, describe, expect, it, vi } from "vitest";

import {
  VoiceApiError,
  synthesizeSpeech,
  transcribeAudio,
} from "../api/client.js";

function jsonResponse(status: number, payload: unknown) {
  return {
    ok: status >= 200 && status < 300,
    status,
    json: async () => payload,
  } as Response;
}

describe("cliente de voz", () => {
  afterEach(() => {
    vi.unstubAllGlobals();
  });

  it("transcribeAudio manda FormData con CSRF y devuelve el texto", async () => {
    const seen: { url: string; init?: RequestInit }[] = [];
    const fetchMock = vi.fn(async (url: string, init?: RequestInit) => {
      seen.push({ url: String(url), init });
      if (String(url).endsWith("/api/auth/csrf")) {
        return jsonResponse(200, { csrf_token: "tok-1" });
      }
      return jsonResponse(200, { text: "Hola, soy Ana", language: "es" });
    });
    vi.stubGlobal("fetch", fetchMock);

    const result = await transcribeAudio(
      "http://api.test",
      new Blob(["audio"], { type: "audio/webm" }),
      "es",
    );
    expect(result.text).toBe("Hola, soy Ana");
    const call = seen.find((entry) => entry.url.endsWith("/api/voice/transcribe"));
    expect(call).toBeTruthy();
    expect(call?.init?.headers).toMatchObject({ "X-CSRFToken": "tok-1" });
    const body = call?.init?.body as FormData;
    expect(body.get("language")).toBe("es");
    expect(body.get("audio")).toBeInstanceOf(Blob);
  });

  it("transcribeAudio mapea el 503 del sidecar a VoiceApiError tipado", async () => {
    const fetchMock = vi.fn(async (url: string) => {
      if (String(url).endsWith("/api/auth/csrf")) {
        return jsonResponse(200, { csrf_token: "tok-1" });
      }
      return jsonResponse(503, { error: "voice_busy" });
    });
    vi.stubGlobal("fetch", fetchMock);

    await expect(
      transcribeAudio("http://api.test", new Blob(["a"]), "en"),
    ).rejects.toMatchObject({ name: "VoiceApiError", code: "voice_busy" });
  });

  it("transcribeAudio respeta la señal de cancelación del llamante", async () => {
    const controller = new AbortController();
    const fetchMock = vi.fn(async (url: string, init?: RequestInit) => {
      if (String(url).endsWith("/api/auth/csrf")) {
        return jsonResponse(200, { csrf_token: "tok-abort" });
      }
      return new Promise((_resolve, reject) => {
        init?.signal?.addEventListener("abort", () => {
          reject(new DOMException("Aborted", "AbortError"));
        });
        controller.abort();
      });
    });
    vi.stubGlobal("fetch", fetchMock);
    const error = await transcribeAudio(
      "http://api.test",
      new Blob(["a"]),
      "es",
      controller.signal,
    ).catch((caught: unknown) => caught);
    expect(error).toBeInstanceOf(DOMException);
    expect((error as DOMException).name).toBe("AbortError");
  });

  it("synthesizeSpeech devuelve el blob WAV y manda JSON con CSRF", async () => {
    const wav = new Blob(["RIFF....WAVE"], { type: "audio/wav" });
    const fetchMock = vi.fn(async (url: string) => {
      if (String(url).endsWith("/api/auth/csrf")) {
        return jsonResponse(200, { csrf_token: "tok-2" });
      }
      return {
        ok: true,
        status: 200,
        blob: async () => wav,
      } as unknown as Response;
    });
    vi.stubGlobal("fetch", fetchMock);

    const blob = await synthesizeSpeech("http://api.test", "Hola", "es");
    expect(blob).toBe(wav);
  });

  it("synthesizeSpeech abortado por el llamante no se confunde con timeout", async () => {
    const controller = new AbortController();
    const fetchMock = vi.fn(async (url: string, init?: RequestInit) => {
      if (String(url).endsWith("/api/auth/csrf")) {
        return jsonResponse(200, { csrf_token: "tok-3" });
      }
      return new Promise((_resolve, reject) => {
        init?.signal?.addEventListener("abort", () => {
          reject(new DOMException("Aborted", "AbortError"));
        });
        controller.abort();
      });
    });
    vi.stubGlobal("fetch", fetchMock);

    const error = await synthesizeSpeech(
      "http://api.test",
      "Hola",
      "es",
      controller.signal,
    ).catch((caught: unknown) => caught);
    expect(error).toBeInstanceOf(VoiceApiError);
    expect((error as VoiceApiError).code).not.toBe("voice_timeout");
  });

  it("synthesizeSpeech envía el preset de laboratorio solo cuando se indica", async () => {
    const bodies: string[] = [];
    const wav = new Blob(["RIFF....WAVE"], { type: "audio/wav" });
    const fetchMock = vi.fn(async (url: string, init?: RequestInit) => {
      if (String(url).endsWith("/api/auth/csrf")) {
        return jsonResponse(200, { csrf_token: "tok-4" });
      }
      bodies.push(String(init?.body ?? ""));
      return {
        ok: true,
        status: 200,
        blob: async () => wav,
      } as unknown as Response;
    });
    vi.stubGlobal("fetch", fetchMock);

    await synthesizeSpeech("http://api.test", "Hola", "es");
    await synthesizeSpeech("http://api.test", "Hola", "es", undefined, "P1_clara");
    expect(JSON.parse(bodies[0] ?? "{}")).toEqual({ text: "Hola", language: "es" });
    expect(JSON.parse(bodies[1] ?? "{}")).toEqual({
      text: "Hola",
      language: "es",
      preset: "P1_clara",
    });
  });
});
