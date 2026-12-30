import { describe, expect, it } from "vitest";
import {
  estimateSpeechDurationMs,
  speechLevelAt,
  speechProgress,
  visibleText,
} from "./speech.js";

describe("reloj de habla estimado (S1)", () => {
  it("texto vacío termina al instante sin revelar nada ni mover la boca", () => {
    expect(estimateSpeechDurationMs("")).toBe(0);
    expect(speechProgress("", 0)).toEqual({
      revealed: 0,
      total: 0,
      done: true,
      level: 0,
    });
  });

  it("la duración crece con la longitud y respeta el mínimo", () => {
    const short = estimateSpeechDurationMs("Hola");
    const long = estimateSpeechDurationMs("Hola, ¿cómo estás hoy?");
    expect(short).toBeGreaterThanOrEqual(450);
    expect(long).toBeGreaterThan(short);
  });

  it("la puntuación añade pausa (coma y punto final)", () => {
    expect(estimateSpeechDurationMs("hola, mundo")).toBeGreaterThan(
      estimateSpeechDurationMs("hola mundo"),
    );
    expect(estimateSpeechDurationMs("hola.")).toBeGreaterThan(
      estimateSpeechDurationMs("hola"),
    );
  });

  it("es determinista y el revelado es monótono hasta done", () => {
    const text = "Un coche tiene 4 ruedas.";
    const total = estimateSpeechDurationMs(text);
    expect(estimateSpeechDurationMs(text)).toBe(total);
    expect(speechProgress(text, 0).revealed).toBe(0);
    let last = -1;
    for (let t = 0; t <= total + 100; t += 40) {
      const progress = speechProgress(text, t);
      expect(progress.revealed).toBeGreaterThanOrEqual(last);
      expect(progress.revealed).toBeLessThanOrEqual(progress.total);
      expect(progress.level).toBeGreaterThanOrEqual(0);
      expect(progress.level).toBeLessThanOrEqual(1);
      last = progress.revealed;
    }
    const done = speechProgress(text, total + 1);
    expect(done.done).toBe(true);
    expect(done.revealed).toBe(done.total);
    expect(done.level).toBe(0);
  });

  it("trabaja por code points (emoji, CJK, RTL) sin partir caracteres", () => {
    const text = "🐙 章鱼 مرحبا";
    const chars = Array.from(text);
    expect(speechProgress(text, 0).total).toBe(chars.length);
    expect(visibleText(text, 1)).toBe("🐙");
    expect(visibleText(text, chars.length + 10)).toBe(text);
    expect(visibleText(text, 0)).toBe("");
  });

  it("el nivel de boca se mueve durante el habla y se queda a 0 al final", () => {
    const text = "Los pulpos tienen tres corazones";
    const total = estimateSpeechDurationMs(text);
    const samples = [120, 300, 600, 900].map((t) => speechProgress(text, t).level);
    expect(Math.max(...samples)).toBeGreaterThan(0.25);
    expect(speechProgress(text, total).level).toBe(0);
    expect(speechProgress(text, total + 500).level).toBe(0);
  });

  it("speechLevelAt oscila 0..1 y con reducedMotion es 0 (sin aleteo)", () => {
    for (const t of [0, 0.05, 0.13, 0.27, 1.1]) {
      const level = speechLevelAt(t);
      expect(level).toBeGreaterThanOrEqual(0);
      expect(level).toBeLessThanOrEqual(1);
    }
    expect(speechLevelAt(0.0)).not.toBeCloseTo(speechLevelAt(0.12), 2);
    expect(speechLevelAt(0.12, true)).toBe(0);
  });
});
