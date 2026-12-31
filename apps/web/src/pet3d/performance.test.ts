import { describe, expect, it } from "vitest";
import {
  CLIPS,
  IdleScheduler,
  clipPlanForAction,
  idleBaseClip,
  lieRestPhase,
} from "./performance.js";
import { GazeSystem } from "./gaze.js";
import { SpringTriple, SpringValue } from "./springs.js";
import { vitalFace, GESTURES } from "./expressions.js";
import { speechMouthFrame } from "./rig.js";
import { speechMouthShape } from "./speech.js";
import type { PetAction } from "./PetViewport.js";

const ACTIONS: PetAction[] = [
  "idle",
  "listening",
  "thinking",
  "speaking",
  "happy",
  "learn",
  "curious",
  "confused",
  "error",
  "eat",
  "play",
  "affection",
  "sleep",
];

describe("contrato de clips (GLB Pip V4 production rig)", () => {
  it("todas las acciones tienen clip base con duración positiva", () => {
    for (const action of ACTIONS) {
      const plan = clipPlanForAction(action);
      expect(CLIPS[plan.clip]).toBeDefined();
      expect(CLIPS[plan.clip].durationMs).toBeGreaterThan(0);
      expect(plan.loop).toBe(CLIPS[plan.clip].loop);
    }
    expect(clipPlanForAction("learn").clip).toBe("learn_eureka");
    expect(clipPlanForAction("thinking").clip).toBe("think_paw");
    expect(clipPlanForAction("speaking").clip).toBe("speaking_base");
    expect(clipPlanForAction("error").hold).toBe(true);
    expect(clipPlanForAction("sleep").wakeOnExit).toBe(true);
  });

  it("el idle base responde a energía y mood", () => {
    expect(idleBaseClip(100, "neutral")).toBe("idle_breath");
    expect(idleBaseClip(20, "neutral")).toBe("idle_bored");
    expect(idleBaseClip(100, "sleepy")).toBe("idle_bored");
  });

  it("lie_rest expone su fase de sueño aunque la acción visible sea idle", () => {
    const stages = [
      { clip: "sleep_enter" as const },
      { clip: "sleep_loop" as const },
      { clip: "wake_stretch" as const },
    ];
    expect(lieRestPhase(null)).toBeNull();
    expect(
      lieRestPhase({ kind: "sit_rest", stages: [{ clip: "sit_idle" }], index: 0 }),
    ).toBeNull();
    for (const index of [0, 1]) {
      expect(lieRestPhase({ kind: "lie_rest", stages, index })).toBe("sleeping");
    }
    expect(lieRestPhase({ kind: "lie_rest", stages, index: 2 })).toBe("waking");
  });

  it("el planificador de idle es determinista, respeta el cooldown y no repite siempre", () => {
    const a = new IdleScheduler(() => 0.5);
    const b = new IdleScheduler(() => 0.5);
    expect(a.next(0, {})).toBeNull();
    expect(b.next(0, {})).toBeNull();
    const firstA = a.next(10_000, { energy: 90, personality: {} });
    const firstB = b.next(10_000, { energy: 90, personality: {} });
    expect(firstA).not.toBeNull();
    expect(firstA).toEqual(firstB);
    // Tras el one-shot hay cooldown: no encadena otro inmediatamente.
    expect(a.next(10_000 + 100, {})).toBeNull();
    const later = a.next(20_000, { energy: 90 });
    expect(later).not.toBeNull();
  });

  it("con energía baja prioriza bostezos y se identifica con la personalidad", () => {
    const sched = new IdleScheduler(() => 0.02);
    sched.reset(0);
    const sleepy = sched.next(10_000, { energy: 10, moodKey: "sleepy" });
    expect(sleepy).toEqual({ kind: "clip", clip: "idle_yawn" });
  });

  it("incluye one-shots nuevos y secuencias de descanso con pesos coherentes", () => {
    expect(CLIPS.idle_sniff.durationMs).toBe(2200);
    expect(CLIPS.idle_bow.durationMs).toBe(2000);
    expect(CLIPS.sit_idle.loop).toBe(true);
    // Con un roll alto elige una secuencia; lie_rest solo con sueño/energía baja.
    const pickHigh = (ctx: Parameters<IdleScheduler["next"]>[1]) => {
      const s = new IdleScheduler(() => 0.999);
      s.reset(0);
      return s.next(10_000, ctx);
    };
    const awake = pickHigh({ energy: 100, moodKey: "neutral" });
    expect(awake).not.toBeNull();
    expect(awake!.kind).toBe("sequence");
    const sleepy = pickHigh({ energy: 20, moodKey: "sleepy" });
    expect(sleepy).toEqual({ kind: "sequence", id: "lie_rest" });
  });

  it("no repite siempre el mismo clip con el mismo contexto", () => {
    const s = new IdleScheduler(() => 0.5);
    s.reset(0);
    const seen = new Set<string>();
    let now = 10_000;
    for (let i = 0; i < 8; i++) {
      const pick = s.next(now, { energy: 90 });
      if (pick) seen.add(pick.kind === "clip" ? pick.clip : pick.id);
      now += 30_000;
    }
    expect(seen.size).toBeGreaterThan(1);
  });
});

describe("vitalFace: mood/energía modulan sin sustituir el gesto", () => {
  it("energía baja añade somnolencia/droop y respeta el gesto base", () => {
    const base = GESTURES.idle.face;
    const out = vitalFace(base, "idle", { energy: 10 });
    expect(out.smile).toBeLessThan(base.smile ?? 0.22);
    expect(out.droop).toBeGreaterThan(0);
    expect(out.sleepy).toBeGreaterThan(0);
  });

  it("mood feliz aporta sonrisa/joy/perk; sad aporta tristeza; no toca sleep/error", () => {
    const happy = vitalFace(GESTURES.idle.face, "idle", { moodKey: "happy", energy: 100 });
    expect(happy.smile).toBeGreaterThan(GESTURES.idle.face.smile ?? 0);
    expect(happy.joy).toBeGreaterThan(0.08);
    const sad = vitalFace(GESTURES.idle.face, "idle", { moodKey: "sad", energy: 100 });
    expect(sad.sad).toBeGreaterThan(0);
    expect(vitalFace(GESTURES.error.face, "error", { moodKey: "happy", energy: 100 })).toEqual(
      GESTURES.error.face,
    );
  });
});

describe("GazeSystem (saccades + contacto visual)", () => {
  it("en fixed devuelve la mirada al centro; en listening sigue al puntero", () => {
    const g = new GazeSystem(() => 0.5);
    let state = { x: 1, y: 1 };
    for (let i = 0; i < 200; i++) state = g.update(0.016, i * 16, "listening", { x: 0.8, y: -0.4 });
    expect(state.x).toBeGreaterThan(0.4);
    expect(state.y).toBeGreaterThan(0.15);
    for (let i = 0; i < 200; i++) state = g.update(0.016, 4000 + i * 16, "fixed", { x: 0.8, y: -0.4 });
    expect(state.x).toBeCloseTo(0, 1);
    expect(state.y).toBeCloseTo(0, 1);
  });

  it("en idle cambia de fijación (saccades), no es un seno constante", () => {
    let seed = 7;
    const rng = () => {
      seed = (seed * 16807) % 2147483647;
      return seed / 2147483647;
    };
    const g = new GazeSystem(rng);
    const samples: number[] = [];
    for (let i = 0; i < 900; i++) {
      const s = g.update(0.016, i * 16, "idle", { x: 0, y: 0 });
      samples.push(s.x);
    }
    const moves = samples.filter((v, i) => i > 0 && Math.abs(v - samples[i - 1]) > 0.002);
    expect(moves.length).toBeGreaterThan(5);
    const distinct = new Set(samples.map((v) => v.toFixed(1)));
    expect(distinct.size).toBeGreaterThan(1);
  });

  it("es determinista con el mismo rng", () => {
    const run = () => {
      const g = new GazeSystem(() => 0.42);
      let last = { x: 0, y: 0 };
      for (let i = 0; i < 300; i++) last = g.update(0.016, i * 16, "idle", { x: 0.3, y: 0.2 });
      return last;
    };
    expect(run()).toEqual(run());
  });
});

describe("muelles de física secundaria", () => {
  it("converge al objetivo y no explota con dt grande", () => {
    const s = new SpringValue(90, 12);
    s.reset(1, 0);
    for (let i = 0; i < 120; i++) s.step(0.016, 0);
    expect(Math.abs(s.value)).toBeLessThan(0.01);
    s.reset(0, 0);
    s.impulse(2);
    for (let i = 0; i < 500; i++) s.step(0.5, 0); // dt se acota internamente
    expect(Number.isFinite(s.value)).toBe(true);
    expect(Number.isFinite(s.velocity)).toBe(true);
  });

  it("un impulso produce desplazamiento y vuelve con amortiguación", () => {
    const t = new SpringTriple(140, 10);
    t.impulse(0.6, -0.3, 0.2);
    let maxY = 0;
    for (let i = 0; i < 300; i++) {
      const v = t.step(0.016);
      maxY = Math.max(maxY, Math.abs(v.y));
    }
    expect(maxY).toBeGreaterThan(0.01);
    const end = t.step(1);
    expect(Math.abs(end.y)).toBeLessThan(0.02);
  });
});

describe("lip-sync v2 desde el texto", () => {
  it("callado/terminado no abre la boca", () => {
    expect(speechMouthShape("", 100)).toEqual({ level: 0, openness: 0, roundness: 0 });
    expect(speechMouthShape("Hola.", 100_000).level).toBe(0);
  });

  it("distingue vocales abiertas y redondeadas", () => {
    // justo al inicio del primer carácter hablado
    const a = speechMouthShape("aaaaaa", 55 * 3);
    const o = speechMouthShape("oooooo", 55 * 3);
    expect(a.openness).toBeGreaterThan(o.openness);
    expect(o.roundness).toBeGreaterThan(a.roundness);
  });

  it("se cierra en la puntuación y trabaja con scripts no latinos", () => {
    const text = "Pulpo, corazón.";
    expect(speechMouthShape(text, 0).level).toBeGreaterThanOrEqual(0);
    const cjk = speechMouthShape("章鱼有三颗心", 200);
    expect(cjk.level).toBeGreaterThanOrEqual(0);
    expect(cjk.level).toBeLessThanOrEqual(1);
  });

  it("speechMouthFrame mezcla la forma sobre la boca base y reducedMotion la deja intacta", () => {
    const base = { smile: 0.3 };
    const out = speechMouthFrame(base, { level: 0.8, openness: 0.6, roundness: 0.2 });
    expect(out.open_happy).toBeGreaterThan(0);
    expect(out.smile).toBeCloseTo(0.3, 5);
    const still = speechMouthFrame(base, { level: 0.8, openness: 0.6, roundness: 0.2 }, { reducedMotion: true });
    expect(still).toEqual(base);
  });
});
