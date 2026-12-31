import { describe, expect, it } from "vitest";
import {
  chunkSpeechText,
  estimateSpeechDurationMs,
  speechLevelAt,
  speechProgress,
  speechVisemeAt,
  visibleText,
} from "./speech.js";
import { VISEME_MORPHS } from "./expressions.js";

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


describe("visemas reales (Fase 3)", () => {
  it("mapea vocales y consonantes a visemas distintos y deterministas", () => {
    const cases: Array<[string, string]> = [
      ["a", "viseme_a"],
      ["e", "viseme_e"],
      ["i", "viseme_i"],
      ["o", "viseme_o"],
      ["u", "viseme_u"],
      ["m", "viseme_m"],
      ["f", "viseme_fv"],
    ];
    for (const [text, expected] of cases) {
      const v = speechVisemeAt(text, 20);
      expect(Object.keys(v.weights)).toEqual([expected]);
      expect(v.weights[expected as keyof typeof v.weights]).toBeGreaterThan(0);
      expect(v.level).toBeGreaterThan(0);
      expect(speechVisemeAt(text, 20)).toEqual(v);
    }
  });

  it("respeta acentos, eñe y diéresis", () => {
    expect(speechVisemeAt("á", 20).weights).toEqual({ viseme_a: expect.any(Number) });
    expect(speechVisemeAt("ü", 20).weights).toEqual({ viseme_u: expect.any(Number) });
    expect(speechVisemeAt("ñ", 20).weights).toEqual({ viseme_e: expect.any(Number) });
    expect(speechVisemeAt("Ó", 20).weights).toEqual({ viseme_o: expect.any(Number) });
  });

  it("en pausas, espacios, puntuación y al terminar no hay visema", () => {
    expect(speechVisemeAt("", 0).weights).toEqual({});
    expect(speechVisemeAt("a b", 60).weights).toEqual({});
    expect(speechVisemeAt("a.", 70).weights).toEqual({});
    const total = estimateSpeechDurationMs("hola");
    expect(speechVisemeAt("hola", total).weights).toEqual({});
    expect(speechVisemeAt("hola", total + 100).weights).toEqual({});
  });

  it("cambia de visema a lo largo de una frase y usa el vocabulario canónico", () => {
    const text = "mamá";
    const seen = new Set<string>();
    const canonical = new Set<string>(VISEME_MORPHS);
    for (let t = 0; t < estimateSpeechDurationMs(text); t += 20) {
      const v = speechVisemeAt(text, t);
      for (const [name, w] of Object.entries(v.weights)) {
        expect(canonical.has(name)).toBe(true);
        expect(w).toBeGreaterThanOrEqual(0);
        expect(w).toBeLessThanOrEqual(1);
        seen.add(name);
      }
    }
    expect(seen.has("viseme_m")).toBe(true);
    expect(seen.has("viseme_a")).toBe(true);
  });

  it("una frase de prueba recorre al menos 4 visemas distintos", () => {
    const text = "Los pulpos tienen tres corazones";
    const seen = new Set<string>();
    for (let t = 0; t < estimateSpeechDurationMs(text); t += 10) {
      for (const name of Object.keys(speechVisemeAt(text, t).weights)) seen.add(name);
    }
    expect(seen.size).toBeGreaterThanOrEqual(4);
  });

  it("da una forma determinista a escrituras no latinas", () => {
    const v = speechVisemeAt("章", 20);
    expect(Object.keys(v.weights).length).toBe(1);
    expect(VISEME_MORPHS).toContain(Object.keys(v.weights)[0] as never);
  });
});

describe("chunkSpeechText (TTS ≤500 por trozo)", () => {
  it("agrupa frases cortas sin superar el límite ni perder texto", () => {
    const text = "Hola. ¿Cómo estás hoy? Muy bien, gracias.";
    const chunks = chunkSpeechText(text, 20);
    expect(chunks.join(" ")).toBe(text);
    expect(chunks.every((chunk) => chunk.length <= 20)).toBe(true);
  });

  it("parte una frase enorme por espacios sin cortar palabras", () => {
    const text = Array.from({ length: 60 }, () => "palabra").join(" ");
    const chunks = chunkSpeechText(text, 50);
    expect(chunks.length).toBeGreaterThan(1);
    expect(chunks.every((chunk) => chunk.length <= 50)).toBe(true);
    expect(chunks.join(" ")).toBe(text);
  });

  it("texto vacío → ningún trozo", () => {
    expect(chunkSpeechText("   ")).toEqual([]);
  });
});
