import { describe, expect, it } from "vitest";
import {
  LocomotionDirector,
  ZERO_LOCOMOTION,
  isGaitClip,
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
  it("sentada en reposo no sustituye el clip base de la acción", () => {
    const director = new LocomotionDirector();
    const pose = director.update({ ...ZERO_LOCOMOTION, active: false }, false, 1 / 60);
    expect(pose.phase).toBe("sitting");
    expect(pose.clip).toBeNull();
    expect(pose.overrideBase).toBe(false);
    expect(pose.yaw).toBe(0);
  });

  it("arranca con sit_to_stand y pasa a step/stand cuando termina el clip", () => {
    const director = new LocomotionDirector();
    let pose = director.update(
      signal({ standingUp: true, speed: 0, heading: 0.4 }),
      false,
      1 / 60,
    );
    expect(pose.clip).toBe("sit_to_stand");
    expect(pose.overrideBase).toBe(true);
    expect(pose.yaw).toBeCloseTo(0.4, 5);

    pose = advance(director, signal({ standingUp: true, speed: 0 }), 0.4);
    expect(pose.clip).toBe("sit_to_stand");

    pose = advance(director, signal({ standingUp: false, speed: 0 }), 0.4);
    expect(pose.clip).toBe("stand_idle");
    expect(pose.phase).toBe("standing");
  });

  it("elige giro en el sitio, paso, trote y pausa de pie según la señal", () => {
    const ready = () => {
      const d = new LocomotionDirector();
      advance(d, signal({ speed: 0, standingUp: false }), 0.7);
      return d;
    };

    let d = ready();
    let pose = d.update(
      signal({ speed: 0, turning: true, turnDir: -1 }),
      false,
      1 / 60,
    );
    expect(pose.clip).toBe("turn_left");
    pose = d.update(signal({ speed: 0, turning: true, turnDir: 1 }), false, 1 / 60);
    expect(pose.clip).toBe("turn_right");

    d = ready();
    pose = d.update(signal({ speed: 120, actorWidth: 480 }), false, 1 / 60);
    expect(pose.clip).toBe("walk_loop");
    expect(pose.timeScale).toBeCloseTo(120 / (480 * 0.255), 5);

    pose = d.update(signal({ speed: 280, actorWidth: 480 }), false, 1 / 60);
    expect(pose.clip).toBe("trot_loop");
    expect(pose.timeScale).toBeCloseTo(280 / (480 * 0.52), 5);

    pose = d.update(signal({ speed: 0, turning: false }), false, 1 / 60);
    expect(pose.clip).toBe("stand_idle");
  });

  it("al perderse la señal activa se sienta con stand_to_sit y luego vuelve al base", () => {
    const director = new LocomotionDirector();
    advance(director, signal({ speed: 140 }), 0.8);
    let pose = director.update({ ...ZERO_LOCOMOTION, active: false }, false, 1 / 60);
    expect(pose.clip).toBe("stand_to_sit");
    expect(pose.overrideBase).toBe(true);
    expect(pose.yaw).toBe(0);

    pose = advance(director, { ...ZERO_LOCOMOTION, active: false }, 0.7);
    expect(pose.phase).toBe("sitting");
    expect(pose.clip).toBeNull();
    expect(pose.overrideBase).toBe(false);
  });

  it("reduced motion resetea a sentada sin clips de locomoción", () => {
    const director = new LocomotionDirector();
    advance(director, signal({ speed: 280 }), 0.8);
    const pose = director.update(signal({ speed: 280 }), true, 1 / 60);
    expect(pose.phase).toBe("sitting");
    expect(pose.clip).toBeNull();
    expect(pose.overrideBase).toBe(false);
    expect(pose.yaw).toBe(0);
  });

  it("mantiene acotadas las escalas de tiempo de paso y trote", () => {
    expect(walkTimeScale(10, 480)).toBe(0.7);
    expect(walkTimeScale(5000, 480)).toBe(1.6);
    expect(trotTimeScale(10, 480)).toBe(0.8);
    expect(trotTimeScale(5000, 480)).toBe(1.7);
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

  it("un dt extremo se acota y no rompe el temporizador de transición", () => {
    const director = new LocomotionDirector();
    let pose = director.update(signal({ standingUp: true }), false, 10);
    expect(pose.clip).toBe("sit_to_stand");
    for (let i = 0; i < 20; i++) {
      pose = director.update(signal({ standingUp: false, speed: 0 }), false, 10);
    }
    expect(pose.clip).toBe("stand_idle");
  });
});
