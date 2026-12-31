import { describe, expect, it } from "vitest";
import { ActorMotionTracker, type ActorMotionInput, type SecondaryDrive } from "./secondary.js";
import { SpringTriple, SpringValue } from "./springs.js";

function motion(overrides: Partial<ActorMotionInput> = {}): ActorMotionInput {
  return {
    active: true,
    heading: 0,
    speed: 0,
    vx: 0,
    vy: 0,
    actorWidth: 480,
    actorHeight: 415,
    ...overrides,
  };
}

function run(
  tracker: ActorMotionTracker,
  frames: number,
  make: (i: number) => ActorMotionInput,
  dt = 1 / 60,
): SecondaryDrive {
  let drive = tracker.update(make(0), dt);
  for (let i = 1; i < frames; i++) drive = tracker.update(make(i), dt);
  return drive;
}

describe("ActorMotionTracker (Fase 5)", () => {
  it("en reposo devuelve todo a cero (sin fuerza fantasma)", () => {
    const tracker = new ActorMotionTracker();
    tracker.update(motion(), 1 / 60);
    const d = tracker.update(motion(), 1 / 60);
    expect(d.earL.impulse).toEqual({ x: 0, y: 0, z: 0 });
    expect(d.earL.target).toEqual({ x: 0, y: 0, z: 0 });
    expect(d.scarf.target).toEqual({ x: 0, y: 0, z: 0 });
    expect(d.turn).toEqual({ impulse: 0, target: 0 });
    expect(d.debug.speedModel).toBe(0);
    expect(tracker.update(null, 1 / 60)).toEqual(d);
  });

  it("al acelerar hacia delante los apéndices se retrasan y la bufanda se sesga", () => {
    const tracker = new ActorMotionTracker();
    const mk = (i: number) => {
      const speed = 220 * Math.min(1, i / 20);
      return motion({ heading: 0, speed, vx: 0, vy: speed });
    };
    let d = tracker.update(mk(0), 1 / 60);
    let maxAccel = 0;
    for (let i = 1; i < 30; i++) {
      const next = tracker.update(mk(i), 1 / 60);
      if (i < 18) maxAccel = Math.max(maxAccel, next.debug.accelForward);
      if (i === 17) d = { ...next, debug: { ...next.debug } };
    }
    expect(maxAccel).toBeGreaterThan(0.5);
    d = d;
    expect(d.earL.impulse.x).toBeLessThan(0);
    expect(d.earR.impulse.x).toBeLessThan(0);
    expect(d.tail.impulse.x).toBeLessThan(0);
    expect(d.antenna.impulse.x).toBeLessThan(0);
    expect(d.scarf.impulse.x).toBeGreaterThan(0);
    // Viento de crucero: orejas/cola/antena atrás, bufanda al frente.
    expect(d.earL.target.x).toBeLessThan(0);
    expect(d.tail.target.x).toBeLessThan(0);
    expect(d.antenna.target.x).toBeLessThan(0);
    expect(d.scarf.target.x).toBeGreaterThan(0);
  });

  it("al frenar se invierten los impulsos y luego se asientan", () => {
    const tracker = new ActorMotionTracker();
    run(tracker, 40, () => motion({ heading: 0, speed: 240, vx: 0, vy: 240 }));
    const braking = tracker.update(motion({ heading: 0, speed: 0, vx: 0, vy: 0 }), 1 / 60);
    expect(braking.debug.accelForward).toBeLessThan(-0.5);
    expect(braking.earL.impulse.x).toBeGreaterThan(0);
    expect(braking.scarf.impulse.x).toBeLessThan(0);
    const settled = run(tracker, 80, () => motion({ heading: 0, speed: 0, vx: 0, vy: 0 }));
    expect(Math.abs(settled.debug.accelForward)).toBeLessThan(0.05);
    expect(Math.abs(settled.earL.target.x)).toBeLessThan(1e-6);
  });

  it("al parar el actor (active=false) frena sin latigazo de giro", () => {
    const tracker = new ActorMotionTracker();
    run(tracker, 20, () => motion({ heading: 1.0, speed: 200, vx: Math.sin(1) * 200, vy: Math.cos(1) * 200 }));
    const stopping = tracker.update(
      motion({ active: false, heading: 0, speed: 0, vx: 0, vy: 0 }),
      1 / 60,
    );
    expect(stopping.debug.accelForward).toBeLessThan(0);
    expect(stopping.debug.yawRate).toBe(0);
    expect(stopping.turn.target).toBe(0);
  });

  it("el giro en el sitio genera retardo opuesto (target e impulso de yaw)", () => {
    const tracker = new ActorMotionTracker();
    const omega = 3.5;
    const turning = run(tracker, 20, (i) => {
      const h = omega * (i / 60);
      return motion({ heading: h, speed: 0, vx: 0, vy: 0 });
    });
    expect(turning.debug.yawRate).toBeGreaterThan(1);
    expect(turning.turn.target).toBeLessThan(0);
    expect(turning.turn.impulse).toBeLessThanOrEqual(0);

    const right = new ActorMotionTracker();
    const opposite = run(right, 20, (i) => {
      const h = -omega * (i / 60);
      return motion({ heading: h, speed: 0, vx: 0, vy: 0 });
    });
    expect(opposite.turn.target).toBeGreaterThan(0);
  });

  it("la aceleración lateral mueve cola/antena/bufanda hacia el lado contrario", () => {
    const tracker = new ActorMotionTracker();
    const d = run(tracker, 20, (i) => {
      const vx = 180 * Math.min(1, i / 15);
      return motion({ heading: 0, speed: vx, vx, vy: 0 });
    });
    expect(d.debug.accelLateral).toBeGreaterThan(0.5);
    expect(d.tail.impulse.z).toBeGreaterThan(0);
    expect(d.antenna.impulse.z).toBeGreaterThan(0);
    expect(d.scarf.impulse.z).toBeLessThan(0);
  });

  it("es determinista, estable a distintos dt y no produce NaN", () => {
    const mk = (i: number) => {
      const speed = 250 * Math.min(1, i / 20);
      return motion({ heading: 0.3, speed, vx: Math.sin(0.3) * speed, vy: Math.cos(0.3) * speed });
    };
    const a = run(new ActorMotionTracker(), 30, mk, 1 / 30);
    const b = run(new ActorMotionTracker(), 30, mk, 1 / 30);
    expect(a).toEqual(b);
    const slow = run(new ActorMotionTracker(), 60, mk, 1 / 60);
    expect(slow.earL.target.x).toBeCloseTo(a.earL.target.x, 5);
    expect(slow.turn.target).toBeCloseTo(a.turn.target, 5);

    const crazy = new ActorMotionTracker();
    let d = crazy.update(motion({ heading: 100, speed: 1e9, vx: 1e9, vy: -1e9 }), 0.05);
    for (let i = 0; i < 5; i++) {
      d = crazy.update(
        motion({ heading: -100 + i, speed: 1e9, vx: -1e9, vy: 1e9 }),
        0.05,
      );
      expect(Number.isFinite(d.earL.impulse.x)).toBe(true);
      expect(Math.abs(d.turn.target)).toBeLessThanOrEqual(0.3);
      expect(Math.abs(d.tail.impulse.z)).toBeLessThan(1);
      expect(Number.isFinite(d.debug.yawRate)).toBe(true);
    }
    expect(crazy.update(motion(), 0).earL.impulse.x).toBe(0);
  });

  it("los muelles reciben target continuo y se asientan al volver a cero", () => {
    const tracker = new ActorMotionTracker();
    const ears = new SpringTriple(170, 12);
    let value = 0;
    for (let i = 0; i < 90; i++) {
      const d = tracker.update(
        motion({ heading: 0, speed: 220, vx: 0, vy: 220 }),
        1 / 60,
      );
      ears.impulse(d.earL.impulse.x, d.earL.impulse.y, d.earL.impulse.z);
      value = ears.step(1 / 60, d.earL.target).x;
    }
    expect(value).toBeLessThan(0);
    expect(value).toBeGreaterThan(-0.25);
    let settled = value;
    for (let i = 0; i < 120; i++) {
      const d = tracker.update(motion(), 1 / 60);
      settled = ears.step(1 / 60, d.earL.target).x;
    }
    expect(Math.abs(settled)).toBeLessThan(0.01);
  });

  it("la cadena distal tail_4/tail_5 hereda el impulso con menos amplitud y se asienta", () => {
    const tracker = new ActorMotionTracker();
    const tail2 = new SpringTriple(130, 9);
    const tail3 = new SpringTriple(155, 10);
    const tail4 = new SpringTriple(110, 8.6);
    const tail5 = new SpringTriple(95, 8.0);
    const peak = { tail2: 0, tail3: 0, tail4: 0, tail5: 0 };
    for (let i = 0; i < 90; i++) {
      const vx = 180 * Math.min(1, i / 15);
      const d = tracker.update(motion({ heading: 0, speed: vx, vx, vy: 0 }), 1 / 60);
      for (const [name, spring, impulse, target] of [
        ["tail2", tail2, 1, 1],
        ["tail3", tail3, 1, 1],
        ["tail4", tail4, 0.55, 0.6],
        ["tail5", tail5, 0.35, 0.42],
      ] as const) {
        spring.impulse(
          d.tail.impulse.x * impulse,
          d.tail.impulse.y * impulse,
          d.tail.impulse.z * impulse,
        );
        const s = spring.step(1 / 60, {
          x: d.tail.target.x * target,
          y: d.tail.target.y * target,
          z: d.tail.target.z * target,
        });
        peak[name] = Math.max(peak[name], Math.abs(s.z));
      }
    }
    expect(peak.tail4).toBeGreaterThan(0.001);
    expect(peak.tail5).toBeGreaterThan(0.001);
    expect(peak.tail5).toBeLessThanOrEqual(peak.tail4);
    let settled = 0;
    for (let i = 0; i < 300; i++) {
      const d = tracker.update(motion(), 1 / 60);
      settled = tail5.step(1 / 60, {
        x: d.tail.target.x * 0.42,
        y: d.tail.target.y * 0.42,
        z: d.tail.target.z * 0.42,
      }).z;
    }
    expect(Math.abs(settled)).toBeLessThan(0.01);
    expect(Number.isFinite(settled)).toBe(true);
  });

  it("SpringTriple admite target por eje y SpringValue converge sin NaN", () => {
    const spring = new SpringTriple(100, 10);
    let v = 0;
    for (let i = 0; i < 240; i++) v = spring.step(1 / 60, { x: 0.2 }).x;
    expect(v).toBeCloseTo(0.2, 2);
    const scalar = new SpringValue(95, 10);
    let s = 0;
    for (let i = 0; i < 240; i++) s = scalar.step(1 / 60, -0.1);
    expect(s).toBeCloseTo(-0.1, 2);
    expect(Number.isFinite(spring.step(0.1, { y: 0.1 }).y)).toBe(true);
  });
});
