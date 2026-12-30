import { describe, expect, it } from "vitest";
import { CUE_SPECS, cricketsForPhase, readSoundEnabled } from "./worldAudio.js";

describe("capa de sonido del mundo (Sprint 4)", () => {
  it("los grillos solo cantan al ocaso y de noche", () => {
    expect(cricketsForPhase("dusk")).toBe(true);
    expect(cricketsForPhase("night")).toBe(true);
    expect(cricketsForPhase("day")).toBe(false);
    expect(cricketsForPhase("dawn")).toBe(false);
  });

  it("los cuatro cues tienen volumen y duración sanos", () => {
    for (const name of ["send", "learn", "care", "error"] as const) {
      const spec = CUE_SPECS[name];
      expect(spec.gain).toBeGreaterThan(0);
      expect(spec.gain).toBeLessThanOrEqual(0.5);
      expect(spec.seconds).toBeGreaterThan(0.05);
      expect(spec.seconds).toBeLessThanOrEqual(1);
    }
  });

  it("la preferencia de sonido es segura sin window (render estático)", () => {
    expect(readSoundEnabled()).toBe(false);
  });
});
