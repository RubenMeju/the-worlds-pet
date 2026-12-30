import { describe, expect, it } from "vitest";
import { PHASE_LIGHTS } from "../pet3d/phaseLights.js";
import {
  PARALLAX_MAX_X_PX,
  PARALLAX_MAX_Y_PX,
  pointerToOffset,
} from "./parallax.js";
import {
  greetingKeyForPhase,
  phaseForHour,
} from "./useTimeOfDay.js";
import {
  INTRO_FULL_SEQUENCE,
  INTRO_SHORT_SEQUENCE,
  introPlan,
} from "./useIntro.js";
import { hashId, starPosition, starScale, starTwinkleMs } from "./constellation.js";

describe("guion de luz por hora (Sprint 1)", () => {
  it("reparte las 24 horas en las cuatro fases", () => {
    expect(phaseForHour(0)).toBe("night");
    expect(phaseForHour(4.99)).toBe("night");
    expect(phaseForHour(5)).toBe("dawn");
    expect(phaseForHour(7.9)).toBe("dawn");
    expect(phaseForHour(8)).toBe("day");
    expect(phaseForHour(17.9)).toBe("day");
    expect(phaseForHour(18)).toBe("dusk");
    expect(phaseForHour(20.9)).toBe("dusk");
    expect(phaseForHour(21)).toBe("night");
    expect(phaseForHour(23.5)).toBe("night");
  });

  it("asigna un saludo distinto a cada fase", () => {
    expect(greetingKeyForPhase("dawn")).toBe("greetingDawn");
    expect(greetingKeyForPhase("day")).toBe("greetingDay");
    expect(greetingKeyForPhase("dusk")).toBe("greetingDusk");
    expect(greetingKeyForPhase("night")).toBe("greetingNight");
  });

  it("la fase night replica el rig de luces original del canvas", () => {
    const night = PHASE_LIGHTS.night;
    expect(night.hemisphereSky).toBe(0x8fa6ff);
    expect(night.hemisphereGround).toBe(0x2a1a4a);
    expect(night.hemisphereIntensity).toBe(0.62);
    expect(night.keyColor).toBe(0xffe0bd);
    expect(night.keyIntensity).toBe(2.15);
    expect(night.fillColor).toBe(0x7fa8ff);
    expect(night.fillIntensity).toBe(0.52);
    expect(night.rimWarmColor).toBe(0xffc48a);
    expect(night.rimWarmIntensity).toBe(1.45);
    expect(night.rimCoolColor).toBe(0x86b8ff);
    expect(night.rimCoolIntensity).toBe(0.82);
  });

  it("las cuatro fases tienen rig completo y dentro de un rango sano", () => {
    for (const phase of ["dawn", "day", "dusk", "night"] as const) {
      const rig = PHASE_LIGHTS[phase];
      expect(rig.hemisphereIntensity).toBeGreaterThan(0);
      expect(rig.hemisphereIntensity).toBeLessThanOrEqual(2);
      expect(rig.keyIntensity).toBeGreaterThan(1);
      expect(rig.keyIntensity).toBeLessThanOrEqual(4);
      expect(rig.rimWarmIntensity).toBeGreaterThan(0);
      expect(rig.rimCoolIntensity).toBeGreaterThan(0);
    }
  });
});

describe("paralaje de puntero (Sprint 1)", () => {
  it("normaliza el puntero a un offset acotado", () => {
    expect(pointerToOffset(0, 0, 1000, 500)).toEqual({
      x: -PARALLAX_MAX_X_PX,
      y: -PARALLAX_MAX_Y_PX,
    });
    expect(pointerToOffset(1000, 500, 1000, 500)).toEqual({
      x: PARALLAX_MAX_X_PX,
      y: PARALLAX_MAX_Y_PX,
    });
    expect(pointerToOffset(500, 250, 1000, 500)).toEqual({ x: 0, y: 0 });
  });

  it("es seguro con dimensiones nulas", () => {
    expect(pointerToOffset(10, 10, 0, 0)).toEqual({ x: 0, y: 0 });
  });
});

describe("plano de establecimiento (Sprint 3)", () => {
  it("la secuencia completa abre con velo y cierra en done", () => {
    expect(INTRO_FULL_SEQUENCE[0].stage).toBe("veil");
    expect(INTRO_FULL_SEQUENCE[INTRO_FULL_SEQUENCE.length - 1].stage).toBe("done");
    const stages = INTRO_FULL_SEQUENCE.map((step) => step.stage);
    expect(stages).toContain("sky");
    expect(stages).toContain("pet");
    expect(stages).toContain("settle");
  });

  it("reduced-motion omite el intro por completo", () => {
    expect(introPlan({ seenThisSession: false, reducedMotion: true })).toEqual([
      { stage: "done", atMs: 0 },
    ]);
  });

  it("la secuencia corta salta la entrada caminando de Meli", () => {
    expect(INTRO_SHORT_SEQUENCE.map((step) => step.stage)).not.toContain("pet");
    expect(introPlan({ seenThisSession: true, reducedMotion: false })).toBe(
      INTRO_SHORT_SEQUENCE,
    );
    expect(introPlan({ seenThisSession: false, reducedMotion: false })).toBe(
      INTRO_FULL_SEQUENCE,
    );
  });
});

describe("constelación de memoria (Sprint 5)", () => {
  it("el hash es determinista y disperso", () => {
    expect(hashId("mismo-id")).toBe(hashId("mismo-id"));
    expect(hashId("id-a")).not.toBe(hashId("id-b"));
    expect(hashId("")).toBe(0x811c9dc5);
  });

  it("la posición cae siempre en la franja de cielo abierto", () => {
    for (const id of ["a", "b", "c", "d", "e", "f", "g", "h"]) {
      const pos = starPosition(id);
      expect(pos.x).toBeGreaterThanOrEqual(3);
      expect(pos.x).toBeLessThanOrEqual(97);
      expect(pos.y).toBeGreaterThanOrEqual(14);
      expect(pos.y).toBeLessThanOrEqual(60);
    }
  });

  it("el mismo concepto da la misma estrella en cualquier dispositivo", () => {
    expect(starPosition("0f0e0d0c-0b0a-4909-8807-060504030201")).toEqual(
      starPosition("0f0e0d0c-0b0a-4909-8807-060504030201"),
    );
  });

  it("el brillo acompaña a la confianza y el parpadeo es propio", () => {
    expect(starScale(0)).toBeCloseTo(0.75);
    expect(starScale(1)).toBeCloseTo(1.5);
    expect(starScale(Number.NaN)).toBeCloseTo(1.125); // sin confianza: 0.5
    expect(starTwinkleMs("a")).toBeGreaterThanOrEqual(2600);
    expect(starTwinkleMs("a")).toBeLessThan(6200);
  });
});
