import { describe, expect, it } from "vitest";
import { VitalityDriver } from "./vitality.js";

describe("VitalityDriver", () => {
  it("reducedMotion y sleep devuelven cero exacto", () => {
    const d = new VitalityDriver();
    for (let i = 0; i < 120; i++) {
      const out = d.update({ dt: 1 / 60, action: "idle", reducedMotion: true });
      expect(out).toEqual({
        chestRx: 0,
        spine02Rx: 0,
        chestRy: 0,
        scarfSway: 0,
        breathPhase: 0,
      });
    }
    expect(d.update({ dt: 1 / 60, action: "sleep" }).chestRx).toBe(0);
  });

  it("es determinista con la misma secuencia", () => {
    const run = () => {
      const d = new VitalityDriver();
      const samples: number[] = [];
      for (let i = 0; i < 300; i++) {
        samples.push(
          d.update({ dt: 1 / 60, action: "listening", energy: 70 }).chestRx,
        );
      }
      return samples;
    };
    expect(run()).toEqual(run());
  });

  it("respira con amplitudes acotadas y no es constante", () => {
    const d = new VitalityDriver();
    let min = 1;
    let max = -1;
    for (let i = 0; i < 600; i++) {
      const out = d.update({ dt: 1 / 60, action: "listening", energy: 100 });
      expect(Math.abs(out.chestRx)).toBeLessThanOrEqual(0.008);
      expect(Math.abs(out.spine02Rx)).toBeLessThanOrEqual(0.005);
      expect(Math.abs(out.chestRy)).toBeLessThanOrEqual(0.004);
      expect(Math.abs(out.scarfSway)).toBeLessThanOrEqual(0.03);
      min = Math.min(min, out.chestRx);
      max = Math.max(max, out.chestRx);
    }
    expect(max - min).toBeGreaterThan(0.004);
  });

  it("con poca energía respira más profundo y más despacio", () => {
    const measure = (energy: number) => {
      const d = new VitalityDriver();
      let peak = 0;
      let crossings = 0;
      let prev = 0;
      for (let i = 0; i < 2400; i++) {
        const out = d.update({ dt: 1 / 60, action: "idle", energy });
        peak = Math.max(peak, Math.abs(out.chestRx));
        if (prev <= 0 && out.chestRx > 0) crossings++;
        prev = out.chestRx;
      }
      return { peak, crossings };
    };
    const low = measure(10);
    const high = measure(100);
    expect(low.peak).toBeGreaterThan(high.peak);
    expect(low.crossings).toBeLessThan(high.crossings);
  });

  it("un dt extremo se acota y no produce NaN", () => {
    const d = new VitalityDriver();
    for (let i = 0; i < 50; i++) {
      const out = d.update({ dt: 10, action: "idle", energy: 50 });
      for (const v of Object.values(out)) expect(Number.isFinite(v)).toBe(true);
    }
  });
});
