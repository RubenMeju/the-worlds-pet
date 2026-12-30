import { describe, expect, it } from "vitest";
import { PetAction } from "./PetViewport.js";
import {
  ACTION_FOR_OUTCOME,
  CLAUDE_01_MORPHS,
  CLAUDE_CREATURES,
  CLAUDE_RIG_MORPHS,
  EXPRESSION_FOR_ACTION,
  GESTURES,
  PIP_V4_RIG_MORPHS,
  REACTIONS,
  REACTION_FOR_ACTION,
  actionForOutcome,
  creatureById,
  personalityBands,
  traitBand,
} from "./expressions.js";
import {
  BlinkTimer,
  ambientGaze,
  blendPose,
  composeMorphWeights,
  reactionEnvelope,
  resolveGesture,
  restrictToCapabilities,
  smoothWeights,
} from "./rig.js";

describe("BlinkTimer", () => {
  it("arranca a los 1,6 s, dura 0,22 s y no pulsa fuera de la ventana", () => {
    const timer = new BlinkTimer(() => 0);
    expect(timer.pulse(1.5)).toBe(0);
    expect(timer.pulse(1.6)).toBeCloseTo(0, 5);
    expect(timer.pulse(1.71)).toBeCloseTo(1, 5);
    expect(timer.pulse(1.82)).toBeCloseTo(0, 5);
    expect(timer.pulse(1.83)).toBe(0);
  });

  it("sortea el siguiente intervalo con el rng inyectado", () => {
    const timer = new BlinkTimer(() => 0); // intervalo = 2,6 s
    expect(timer.pulse(4.79)).toBe(0);
    // Pasada la pausa inicial de 3,2 s, el primer tick reinicia la fase.
    expect(timer.pulse(4.9)).toBeCloseTo(0, 5);
    expect(timer.pulse(5.01)).toBeCloseTo(1, 5);
    expect(timer.pulse(7.51)).toBeCloseTo(0, 5); // 2,6 s después vuelve a pulsar
    expect(timer.pulse(7.62)).toBeCloseTo(1, 5);
  });

  it("a veces parpadea dos veces seguidas (25 %) con pausa de 0,35 s", () => {
    // rng()>0,75 al terminar el primer pulso → segundo pulso a los 0,35 s.
    const timer = new BlinkTimer(() => 0.99);
    expect(timer.pulse(1.71)).toBeCloseTo(1, 5);
    expect(timer.pulse(1.9)).toBe(0); // primer pulso cerrado; pausa
    const secondStart = 1.9 + 0.35;
    expect(timer.pulse(secondStart)).toBeCloseTo(0, 5);
    expect(timer.pulse(secondStart + 0.11)).toBeCloseTo(1, 5);
    expect(timer.pulse(secondStart + 0.25)).toBe(0);
  });

  it("con rng bajo nunca hay parpadeo doble", () => {
    const timer = new BlinkTimer(() => 0);
    expect(timer.pulse(1.71)).toBeCloseTo(1, 5);
    expect(timer.pulse(1.9)).toBe(0);
    expect(timer.pulse(2.25)).toBe(0);
    expect(timer.pulse(2.36)).toBe(0);
  });
});

describe("composeMorphWeights", () => {
  it("superpone el parpadeo cuando no hay párpado cerrado", () => {
    const pose = composeMorphWeights({ smile: 0.25 }, 1);
    expect(pose.blink).toBeCloseTo(1, 5);
    expect(pose.smile).toBeCloseTo(0.25, 5);
  });

  it("atenúa el parpadeo si el ojo ya está half/sleepy (sin doble pliegue)", () => {
    const pose = composeMorphWeights({ half: 0.55, wavy: 0.7 }, 1);
    expect(pose.blink).toBeCloseTo(0.45, 5);
    expect(pose.half).toBeCloseTo(0.55, 5);
  });

  it("atenúa el parpadeo con el ojo entrecerrado de alegría (joy)", () => {
    const pose = composeMorphWeights({ joy: 0.9 }, 1);
    expect(pose.blink).toBeCloseTo(0.1, 5);
  });

  it("toma el mayor de los párpados cerrados y acota", () => {
    const pose = composeMorphWeights({ sleepy: 0.3, half: 0.2, joy: 0.6 }, 1);
    expect(pose.blink).toBeCloseTo(0.4, 5);
  });

  it("normaliza la apertura de boca si la suma pasa de 1", () => {
    const pose = composeMorphWeights(
      { open_happy: 0.9, o: 0.6, tiny: 0.2, smile: 0.4 },
      0,
    );
    const mouthOpen = pose.open_happy + pose.o + pose.tiny;
    expect(mouthOpen).toBeCloseTo(1, 6);
    expect(pose.open_happy / pose.o).toBeCloseTo(0.9 / 0.6, 5);
    expect(pose.smile).toBeCloseTo(0.4, 5);
  });

  it("no normaliza si la apertura no llega a 1", () => {
    const pose = composeMorphWeights({ o: 0.4, open_happy: 0.5 }, 0);
    expect(pose.o).toBeCloseTo(0.4, 5);
    expect(pose.open_happy).toBeCloseTo(0.5, 5);
  });

  it("acota todos los pesos a [0, 1] y conserva un blink base explícito mayor", () => {
    const pose = composeMorphWeights({ smile: 1.4, joy: -0.2, blink: 0.4 }, 0.2);
    expect(pose.smile).toBe(1);
    expect(pose.joy).toBe(0);
    expect(pose.blink).toBeCloseTo(0.4, 5);
  });
});

describe("blendPose (reacción superpuesta)", () => {
  const base = { open_happy: 1, joy: 0.9 };
  const surprise = { brow_up: 1, o: 0.9 };

  it("en amount=0 devuelve la pose base con claves ausentes a cero", () => {
    const pose = blendPose(base, surprise, 0);
    expect(pose.open_happy).toBe(1);
    expect(pose.brow_up).toBe(0);
    expect(pose.o).toBe(0);
  });

  it("en amount=1 devuelve la reacción y desvanece la pose del estado", () => {
    const pose = blendPose(base, surprise, 1);
    expect(pose.open_happy).toBe(0);
    expect(pose.joy).toBe(0);
    expect(pose.brow_up).toBe(1);
    expect(pose.o).toBeCloseTo(0.9, 5);
  });

  it("en el punto medio mezcla ambas poses", () => {
    const pose = blendPose(base, surprise, 0.5);
    expect(pose.open_happy).toBeCloseTo(0.5, 5);
    expect(pose.brow_up).toBeCloseTo(0.5, 5);
    expect(pose.o).toBeCloseTo(0.45, 5);
  });
});

describe("reactionEnvelope", () => {
  it("es 0 fuera de rango y pico en la mitad", () => {
    expect(reactionEnvelope(-1, 450)).toBe(0);
    expect(reactionEnvelope(0, 450)).toBe(0);
    expect(reactionEnvelope(225, 450)).toBeCloseTo(1, 5);
    expect(reactionEnvelope(450, 450)).toBeCloseTo(0, 5);
    expect(reactionEnvelope(500, 450)).toBe(0);
    expect(reactionEnvelope(100, 0)).toBe(0);
  });
});

describe("smoothWeights", () => {
  it("converge hacia el objetivo y desvanece claves retiradas", () => {
    const current: Record<string, number> = { smile: 1 };
    const target = { smile: 0, o: 1 };
    for (let i = 0; i < 200; i++) smoothWeights(current, target, 0.016);
    expect(current.smile).toBeCloseTo(0, 3);
    expect(current.o).toBeCloseTo(1, 3);
  });
});

describe("restrictToCapabilities", () => {
  it("descarta los morphs que la criatura no declara", () => {
    const pose = { blink: 1, brow_up: 0.8, smile: 0.4 };
    const out = restrictToCapabilities(pose, new Set(["blink", "smile"]));
    expect(out).toEqual({ blink: 1, smile: 0.4 });
  });
});

describe("contrato de gestos y morphs", () => {
  it("EXPRESSION_FOR_ACTION sigue derivándose de GESTURES", () => {
    for (const action of Object.keys(GESTURES) as PetAction[]) {
      expect(EXPRESSION_FOR_ACTION[action]).toEqual(GESTURES[action].face);
    }
    expect(GESTURES.curious.body.tilt).toBeLessThan(0);
    expect(GESTURES.learn.body.hop).toBeGreaterThan(0);
    expect(GESTURES.idle.body.hop).toBeUndefined();
  });

  it("todos los morphes usados por gestos y reacciones están en el catálogo canónico", () => {
    const canonical = new Set<string>(CLAUDE_RIG_MORPHS);
    for (const gesture of Object.values(GESTURES)) {
      for (const name of Object.keys(gesture.face)) expect(canonical.has(name)).toBe(true);
    }
    for (const reaction of Object.values(REACTIONS)) {
      for (const name of Object.keys(reaction.face)) expect(canonical.has(name)).toBe(true);
    }
  });

  it("las criaturas declaran solo morphs canónicos y coherentes con su rig", () => {
    const canonical = new Set<string>(CLAUDE_RIG_MORPHS);
    for (const creature of CLAUDE_CREATURES) {
      for (const name of creature.morphs) expect(canonical.has(name)).toBe(true);
    }
    expect(creatureById("pip-v4").morphs).toEqual(PIP_V4_RIG_MORPHS);
    expect(creatureById("pip-v4").morphs).toContain("blink");
    expect(creatureById("pip-v4").morphs).toContain("brow_up");
    for (const name of [
      "smile",
      "open_happy",
      "o",
      "frown",
      "wavy",
      "tiny",
      "gaze_left",
      "gaze_right",
      "gaze_up",
      "gaze_down",
    ]) {
      expect(PIP_V4_RIG_MORPHS).toContain(name);
    }
    expect(creatureById("pip-v4").url).toContain("pip-baby-v4-rig.glb");
    expect(creatureById("pip-v3").morphs).toEqual([]);
    expect(creatureById("pip-v2").morphs).toEqual([]);
    for (const id of ["nimbo", "pip", "lumi", "mo"]) {
      expect(creatureById(id).morphs).toEqual(CLAUDE_01_MORPHS);
      expect(creatureById(id).morphs).toContain("blink");
    }
  });

  it("aprender dispara la reacción sorpresa de forma determinista", () => {
    expect(REACTION_FOR_ACTION.learn).toBe("surprise");
    expect(REACTION_FOR_ACTION.idle).toBeUndefined();
    expect(REACTION_FOR_ACTION.error).toBeUndefined();
    expect(REACTIONS.surprise.durationMs).toBeGreaterThan(0);
  });
});

describe("ambientGaze (deriva ocular del ambiente)", () => {
  it("con amount 0 devuelve una copia sin añadir claves de mirada", () => {
    const base = { smile: 0.25 };
    const out = ambientGaze(base, 3.74, 0);
    expect(out).toEqual(base);
    expect(out.gaze_left).toBeUndefined();
    expect(out).not.toBe(base);
  });

  it("mira a un lado/arriba y al opuesto según la fase, sin pasar del tope", () => {
    // t1: sin(0.42·t)=1 → yaw +0,62 (izquierda del personaje); pitch > 0 → arriba
    const t1 = Math.PI / 2 / 0.42;
    const right = ambientGaze({}, t1, 1);
    expect(right.gaze_left).toBeCloseTo(0.62, 2);
    expect(right.gaze_right).toBeUndefined();
    expect(right.gaze_up ?? 0).toBeGreaterThan(0);
    expect(right.gaze_down).toBeUndefined();

    // t2: sin(0.42·t)=-1 → yaw -0,62 (derecha); pitch < 0 → abajo
    const t2 = 1.5 * Math.PI / 0.42;
    const left = ambientGaze({}, t2, 1);
    expect(left.gaze_right).toBeCloseTo(0.62, 2);
    expect(left.gaze_left).toBeUndefined();
    expect(left.gaze_down ?? 0).toBeGreaterThan(0);
  });

  it("modula con amount y se suma a la mirada base con clamp a 1", () => {
    const t1 = Math.PI / 2 / 0.42;
    const soft = ambientGaze({}, t1, 0.45);
    expect(soft.gaze_left).toBeCloseTo(0.62 * 0.45, 2);
    const clamped = ambientGaze({ gaze_left: 0.9 }, t1, 1);
    expect(clamped.gaze_left).toBe(1);
  });
});

describe("estado confused y mapeo determinista de outcomes", () => {
  it("confused tiene gesto propio distinto de curious, thinking y error", () => {
    expect(GESTURES.confused.face).not.toEqual(GESTURES.thinking.face);
    expect(GESTURES.confused.face).not.toEqual(GESTURES.curious.face);
    expect(GESTURES.confused.face).not.toEqual(GESTURES.error.face);
    expect(GESTURES.confused.face.brow_inner_up).toBeGreaterThan(0);
    // Ladeo al lado contrario que `curious`.
    expect(GESTURES.confused.body.tilt).toBeGreaterThan(0);
    expect(GESTURES.curious.body.tilt).toBeLessThan(0);
  });

  it("los outcomes de conocimiento dudoso van a confused; error es solo fallo técnico", () => {
    expect(actionForOutcome("accepted")).toBe("learn");
    expect(actionForOutcome("known")).toBe("happy");
    expect(actionForOutcome("duplicate")).toBe("happy");
    expect(actionForOutcome("pending_review")).toBe("curious");
    expect(actionForOutcome("rejected")).toBe("idle");
    for (const outcome of ["disputed", "ambiguous", "unknown"]) {
      expect(actionForOutcome(outcome)).toBe("confused");
    }
    expect(actionForOutcome("unavailable")).toBe("error");
    expect(actionForOutcome(null)).toBe("curious");
    expect(actionForOutcome("outcome_no_reconocido")).toBe("curious");
    expect(ACTION_FOR_OUTCOME.error).toBeUndefined();
  });
});

describe("personalidad y resolveGesture", () => {
  it("los umbrales de banda replican los del backend (33/66)", () => {
    expect(traitBand(0)).toBe("low");
    expect(traitBand(33)).toBe("low");
    expect(traitBand(34)).toBe("medium");
    expect(traitBand(65)).toBe("medium");
    expect(traitBand(66)).toBe("high");
    expect(traitBand(100)).toBe("high");
    expect(personalityBands({ curiosity: 80, humor: 10, sociability: 50 })).toEqual({
      curiosity: "high",
      humor: "low",
      sociability: "medium",
    });
  });

  it("sin contexto o con bandas medium devuelve exactamente el gesto base", () => {
    for (const action of Object.keys(GESTURES) as PetAction[]) {
      const resolved = resolveGesture(action);
      expect(resolved.face).toEqual(GESTURES[action].face);
      expect(resolved.body).toEqual(GESTURES[action].body);
      expect(resolved.reactionScale).toBe(1);
      const neutral = resolveGesture(action, {
        personality: { curiosity: "medium", humor: "medium", sociability: "medium" },
      });
      expect(neutral.face).toEqual(GESTURES[action].face);
      expect(neutral.body).toEqual(GESTURES[action].body);
      expect(neutral.reactionScale).toBe(1);
    }
  });

  it("curiosidad alta amplifica curious/confused y la duración de la sorpresa; baja las atenúa", () => {
    const high = resolveGesture("curious", { personality: { curiosity: "high" } });
    const low = resolveGesture("curious", { personality: { curiosity: "low" } });
    expect(high.face.o).toBeGreaterThan(GESTURES.curious.face.o);
    expect(Math.abs(high.body.tilt ?? 0)).toBeGreaterThan(Math.abs(GESTURES.curious.body.tilt ?? 0));
    expect(low.face.o).toBeLessThan(GESTURES.curious.face.o);
    expect(high.reactionScale).toBeGreaterThan(1);
    expect(low.reactionScale).toBeLessThan(1);

    const confusedHigh = resolveGesture("confused", { personality: { curiosity: "high" } });
    expect(confusedHigh.face.brow_inner_up).toBeGreaterThan(
      GESTURES.confused.face.brow_inner_up,
    );
    expect(confusedHigh.face.brow_inner_up).toBeLessThanOrEqual(1);
  });

  it("humor modula happy/learn, sociabilidad listening e intensidad escala con tope", () => {
    const funny = resolveGesture("learn", { personality: { humor: "high" } });
    expect(funny.body.hop ?? 0).toBeGreaterThan(GESTURES.learn.body.hop ?? 0);
    expect(funny.face.open_happy).toBeLessThanOrEqual(1);

    const reserved = resolveGesture("listening", { personality: { sociability: "low" } });
    expect(reserved.face.perk ?? 0).toBeLessThan(GESTURES.listening.face.perk ?? 0);

    const soft = resolveGesture("idle", { intensity: 0.1 });
    expect(soft.face.smile).toBeCloseTo((GESTURES.idle.face.smile ?? 0) * 0.6, 5);
    const loud = resolveGesture("idle", { intensity: 9 });
    expect(loud.face.smile).toBeCloseTo((GESTURES.idle.face.smile ?? 0) * 1.25, 5);
  });
});
