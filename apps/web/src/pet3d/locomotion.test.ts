import { describe, expect, it } from "vitest";
import {
  ARRIVAL_SETTLE_SECONDS,
  LocomotionDirector,
  StrideSync,
  TROT_STRIDE_FACTOR,
  WALK_STRIDE_FACTOR,
  ZERO_LOCOMOTION,
  isGaitClip,
  leanTarget,
  phaseMatchedTime,
  trotTimeScale,
  walkTimeScale,
  type LocomotionSignal,
} from "./locomotion.js";

function signal(overrides: Partial<LocomotionSignal> = {}): LocomotionSignal {
  return { ...ZERO_LOCOMOTION, active: true, actorWidth: 480, actorHeight: 415, ...overrides };
}

function advance(
  director: LocomotionDirector,
  input: LocomotionSignal | null,
  seconds: number,
  reducedMotion = false,
  dt = 1 / 60,
) {
  const count = Math.ceil(seconds / dt);
  let pose = director.update(input, reducedMotion, dt);
  for (let i = 0; i < count; i++) {
    pose = director.update(input, reducedMotion, dt);
  }
  return pose;
}

describe("LocomotionDirector", () => {
  it("en reposo en casa no sustituye el clip base de la acción (de pie)", () => {
    const director = new LocomotionDirector();
    const pose = director.update({ ...ZERO_LOCOMOTION, active: false }, false, 1 / 60);
    expect(pose.phase).toBe("resting");
    expect(pose.clip).toBeNull();
    expect(pose.overrideBase).toBe(false);
    expect(pose.yaw).toBe(0);
  });

  it("sale de casa directo a la marcha, sin sentarse ni levantarse", () => {
    const director = new LocomotionDirector();
    const pose = advance(director, signal({ speed: 140, heading: 0.4 }), 0.2);
    expect(pose.phase).toBe("walk");
    expect(pose.clip).toBe("walk_loop");
    expect(pose.overrideBase).toBe(true);
    expect(pose.yaw).toBeCloseTo(0.4, 5);
    // El legado standingUp no fuerza sit_to_stand.
    expect(pose.clip).not.toBe("sit_to_stand");
  });

  it("elige giro en el sitio, paso, trote y pausa de pie según la señal", () => {
    const d = new LocomotionDirector();
    advance(d, signal({ speed: 0 }), 0.2);

    let pose = d.update(signal({ speed: 0, turning: true, turnDir: -1 }), false, 1 / 60);
    expect(pose.clip).toBe("turn_left");
    pose = d.update(signal({ speed: 0, turning: true, turnDir: 1 }), false, 1 / 60);
    expect(pose.clip).toBe("turn_right");

    pose = d.update(signal({ speed: 120, actorWidth: 480 }), false, 1 / 60);
    expect(pose.clip).toBe("walk_loop");
    expect(pose.timeScale).toBeCloseTo(120 / (480 * WALK_STRIDE_FACTOR), 5);

    pose = d.update(signal({ speed: 280, actorWidth: 480 }), false, 1 / 60);
    expect(pose.clip).toBe("trot_loop");
    expect(pose.timeScale).toBeCloseTo(280 / (480 * TROT_STRIDE_FACTOR), 5);

    pose = d.update(signal({ speed: 0, turning: false }), false, 1 / 60);
    expect(pose.clip).toBe("stand_idle");
    expect(pose.phase).toBe("standing");
  });

  it("al llegar a casa hace una pausa de pie y vuelve al reposo sin pose sentada", () => {
    const director = new LocomotionDirector();
    advance(director, signal({ speed: 140 }), 0.8);
    let pose = director.update({ ...ZERO_LOCOMOTION, active: false }, false, 1 / 60);
    expect(pose.clip).toBe("stand_idle");
    expect(pose.phase).toBe("standing");
    expect(pose.overrideBase).toBe(true);
    expect(pose.yaw).toBe(0);

    pose = advance(director, { ...ZERO_LOCOMOTION, active: false }, ARRIVAL_SETTLE_SECONDS + 0.1);
    expect(pose.phase).toBe("resting");
    expect(pose.clip).toBeNull();
    expect(pose.overrideBase).toBe(false);
  });

  it("reduce motion resetea a reposo sin clips de locomoción", () => {
    const director = new LocomotionDirector();
    advance(director, signal({ speed: 280 }), 0.8);
    const pose = director.update(signal({ speed: 280 }), true, 1 / 60);
    expect(pose.phase).toBe("resting");
    expect(pose.clip).toBeNull();
    expect(pose.overrideBase).toBe(false);
    expect(pose.yaw).toBe(0);
  });

  it("mantiene acotadas las escalas de tiempo de paso y trote", () => {
    expect(walkTimeScale(10, 480)).toBe(0.7);
    expect(walkTimeScale(5000, 480)).toBe(2.5);
    expect(trotTimeScale(10, 480)).toBe(0.8);
    expect(trotTimeScale(5000, 480)).toBe(3.0);
  });

  it("conserva la fase normalizada al cambiar entre paso y trote", () => {
    expect(isGaitClip("walk_loop")).toBe(true);
    expect(isGaitClip("trot_loop")).toBe(true);
    expect(isGaitClip("stand_idle")).toBe(false);
    expect(isGaitClip(null)).toBe(false);
    // 0.25 s de un clip de 1.0 s = fase 0.25 → 0.15 s en un clip de 0.6 s.
    expect(phaseMatchedTime("walk_loop", 0.25, "trot_loop")).toBeCloseTo(0.15, 6);
    // fase 0.5 de trote (0.6 s) → 0.5 s de paso.
    expect(phaseMatchedTime("trot_loop", 0.3, "walk_loop")).toBeCloseTo(0.5, 6);
    // tiempos fuera de rango se envuelven.
    expect(phaseMatchedTime("walk_loop", 1.25, "walk_loop")).toBeCloseTo(0.25, 6);
  });

  it("un dt extremo se acota y no rompe la pausa de llegada", () => {
    const director = new LocomotionDirector();
    advance(director, signal({ speed: 120 }), 0.2);
    let pose = director.update({ ...ZERO_LOCOMOTION, active: false }, false, 10);
    expect(pose.clip).toBe("stand_idle");
    for (let i = 0; i < 25; i++) {
      pose = director.update({ ...ZERO_LOCOMOTION, active: false }, false, 10);
    }
    expect(pose.phase).toBe("resting");
    expect(pose.clip).toBeNull();
  });
});

describe("inclinación al girar y sincronía de zancada", () => {
  it("leanTarget solo inclina con velocidad y respeta la cota", () => {
    expect(leanTarget(2.0, 0)).toBe(0);
    expect(leanTarget(0, 200)).toBe(0);
    expect(leanTarget(2.0, 200)).toBeLessThan(0);
    expect(Math.abs(leanTarget(100, 500))).toBeLessThanOrEqual(0.08);
  });

  it("StrideSync suaviza el arranque y converge a la escala ideal sin deriva infinita", () => {
    const s = new StrideSync();
    const first = s.update(1 / 60, 150, "walk_loop", 480);
    expect(first.timeScale).toBeLessThan(walkTimeScale(150, 480));
    let res = first;
    for (let i = 0; i < 400; i++) {
      res = s.update(1 / 60, 150, "walk_loop", 480);
    }
    expect(res.timeScale).toBeCloseTo(walkTimeScale(150, 480), 2);
    expect(Math.abs(res.driftPx)).toBeLessThan(480 * WALK_STRIDE_FACTOR * 0.6);
  });

  it("StrideSync acota el desfase y se resetea al cambiar de marcha", () => {
    const s = new StrideSync();
    const cap = 480 * WALK_STRIDE_FACTOR * 0.9;
    for (let i = 0; i < 600; i++) {
      s.update(0.05, 40, "walk_loop", 480);
    }
    // Por debajo del mínimo del clip el desfase se satura, no crece sin control.
    let res = s.update(0.05, 40, "walk_loop", 480);
    expect(Math.abs(res.driftPx)).toBeLessThanOrEqual(cap + 1);
    for (let i = 0; i < 300; i++) res = s.update(0.05, 40, "walk_loop", 480);
    expect(Math.abs(res.driftPx)).toBeLessThanOrEqual(cap + 1);
    const changed = s.update(1 / 60, 200, "trot_loop", 480);
    expect(Math.abs(changed.driftPx)).toBeLessThan(1);
  });
});
