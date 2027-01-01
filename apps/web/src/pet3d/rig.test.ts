import { describe, expect, it } from "vitest";
import { PetAction } from "./PetViewport.js";
import {
  ACTION_FOR_OUTCOME,
  EXPRESSION_FOR_ACTION,
  GESTURES,
  GESTURE_ASYMMETRY,
  PIP_V7,
  PIP_V7_RIG_MORPHS,
  REACTIONS,
  REACTION_FOR_ACTION,
  RIG_MORPHS,
  actionForOutcome,
  personalityBands,
  traitBand,
} from "./expressions.js";
import {
  BlinkTimer,
  ambientGaze,
  applyFacialAsymmetry,
  blendPose,
  composeMorphWeights,
  facialSideForObjectName,
  reactionEnvelope,
  resolveFacialPose,
  resolveGesture,
  restrictToCapabilities,
  smoothWeights,
  speechMouth,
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

describe("asimetría facial por lado", () => {
  it("identifica mallas izquierdas, derechas y centrales", () => {
    expect(facialSideForObjectName("PipV4_Brow_L")).toBe("L");
    expect(facialSideForObjectName("PipV4_EarSrc_R_Mesh")).toBe("R");
    expect(facialSideForObjectName("PipV4_Brow_L.001")).toBe("L");
    expect(facialSideForObjectName("PipV4_Head")).toBeNull();
  });

  it("sin lado o sin configuración devuelve una copia sin cambios", () => {
    const base = { brow_up: 0.3, perk: 0.6 };
    const out = applyFacialAsymmetry(base, null, GESTURE_ASYMMETRY.curious);
    expect(out).toEqual(base);
    expect(out).not.toBe(base);
    expect(applyFacialAsymmetry(base, "L")).toEqual(base);
  });

  it("aplica solo los multiplicadores del lado y de la morph indicados", () => {
    const base = { brow_inner_up: 0.7, brow_down: 0.15, perk: 0.6 };
    const left = applyFacialAsymmetry(base, "L", GESTURE_ASYMMETRY.confused);
    const right = applyFacialAsymmetry(base, "R", GESTURE_ASYMMETRY.confused);
    expect(left.brow_inner_up).toBeCloseTo(0.7, 5);
    expect(left.brow_down).toBeCloseTo(0.0375, 5);
    expect(right.brow_inner_up).toBeCloseTo(0.245, 5);
    expect(right.brow_down).toBeCloseTo(0.15, 5);
    expect(left.perk).toBe(0.6);
    expect(right.perk).toBe(0.6);
    expect(base.brow_inner_up).toBe(0.7);
  });

  it("thinking, curious, confused, error, listening y speaking producen expresiones laterales distintas", () => {
    for (const action of ["thinking", "curious", "confused", "error", "listening", "speaking"] as const) {
      const base = GESTURES[action].face;
      const left = applyFacialAsymmetry(base, "L", GESTURE_ASYMMETRY[action]);
      const right = applyFacialAsymmetry(base, "R", GESTURE_ASYMMETRY[action]);
      expect(left).not.toEqual(right);
    }
  });

  it("las asimetrías usan acciones y morphs canónicos", () => {
    const canonical = new Set<string>(RIG_MORPHS);
    for (const [action, rules] of Object.entries(GESTURE_ASYMMETRY)) {
      expect(Object.keys(GESTURES)).toContain(action);
      for (const name of Object.keys(rules)) expect(canonical.has(name)).toBe(true);
    }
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
    expect(GESTURES.speaking.face.smile).toBeGreaterThan(0);
  });

  it("todos los morphes usados por gestos y reacciones están en el catálogo canónico", () => {
    const canonical = new Set<string>(RIG_MORPHS);
    for (const gesture of Object.values(GESTURES)) {
      for (const name of Object.keys(gesture.face)) expect(canonical.has(name)).toBe(true);
    }
    for (const reaction of Object.values(REACTIONS)) {
      for (const name of Object.keys(reaction.face)) expect(canonical.has(name)).toBe(true);
    }
  });

  it("Pip V7 es la única criatura y declara morphs canónicos de su rig", () => {
    const canonical = new Set<string>(RIG_MORPHS);
    for (const name of PIP_V7.morphs) expect(canonical.has(name)).toBe(true);
    expect(PIP_V7.id).toBe("pip-v7");
    expect(PIP_V7.morphs).toEqual(PIP_V7_RIG_MORPHS);
    expect(PIP_V7.morphs).toContain("blink");
    expect(PIP_V7.morphs).toContain("brow_up");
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
      expect(PIP_V7_RIG_MORPHS).toContain(name);
    }
    expect(PIP_V7.url).toContain("pip-baby-v7-rig.glb");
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
    expect(actionForOutcome("greeting")).toBe("happy");
    expect(actionForOutcome("emotion")).toBe("happy");
    expect(actionForOutcome("social")).toBe("happy");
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

describe("speechMouth (capa de habla S1)", () => {
  it("a nivel 0 (o <= 0) devuelve una copia idéntica sin mutar la base", () => {
    const base = { smile: 0.4, o: 0.2, blink: 0.1 };
    const out = speechMouth(base, 0);
    expect(out).toEqual(base);
    expect(out).not.toBe(base);
    expect(speechMouth(base, -2)).toEqual(base);
  });

  it("abre la boca con el nivel y acota a [0, 1]", () => {
    const low = speechMouth({}, 0.2);
    const high = speechMouth({}, 0.9);
    expect(high.o).toBeGreaterThan(low.o);
    expect(speechMouth({}, 5).o).toBeLessThanOrEqual(1);
    expect(speechMouth({}, 0.5).tiny).toBeGreaterThan(0);
  });

  it("se mezcla sobre la boca del gesto base: la sonrisa y open_happy sobreviven", () => {
    const happy = { open_happy: 0.85, smile: 0.4, joy: 0.8, perk: 0.4 };
    const out = speechMouth(happy, 0.8);
    expect(out.smile).toBe(0.4);
    expect(out.open_happy).toBe(0.85);
    expect(out.joy).toBe(0.8);
    expect(out.perk).toBe(0.4);
    expect(out.o).toBeCloseTo(0.72 * 0.8, 5);
  });

  it("no toca párpados, cejas ni mirada", () => {
    const base = { half: 0.5, brow_up: 0.8, gaze_left: 0.3, wavy: 0.6 };
    const out = speechMouth(base, 0.7);
    expect(out.half).toBe(0.5);
    expect(out.brow_up).toBe(0.8);
    expect(out.gaze_left).toBe(0.3);
    expect(out.wavy).toBeLessThan(base.wavy);
  });

  it("con reducedMotion devuelve la pose base sin aleteo", () => {
    const base = { smile: 0.3, o: 0.1 };
    expect(speechMouth(base, 0.9, { reducedMotion: true })).toEqual(base);
  });

  it("la apertura resultante se normaliza en composeMorphWeights si supera 1", () => {
    const pose = speechMouth({ open_happy: 0.85, smile: 0.4 }, 1);
    const composed = composeMorphWeights(pose, 0);
    const opening = composed.o + composed.open_happy + composed.tiny;
    expect(opening).toBeCloseTo(1, 5);
    expect(composed.smile).toBe(0.4);
  });
});


describe("resolveFacialPose (reglas de colisión Fase 3)", () => {
  it("normaliza los cierres de párpado a suma ≤ 1 y apaga blink ocluido", () => {
    const pose = resolveFacialPose({ sleepy: 0.95, half: 0.15 }, { blink: 1 });
    expect((pose.sleepy ?? 0) + (pose.half ?? 0)).toBeCloseTo(1, 6);
    expect(pose.blink).toBeCloseTo(0, 6);
  });

  it("cancela cejas opuestas y limita la subida conjunta", () => {
    const c = resolveFacialPose({ brow_up: 0.6, brow_down: 0.2 });
    expect(c.brow_up).toBeCloseTo(0.4, 6);
    expect(c.brow_down).toBe(0);
    const d = resolveFacialPose({ brow_up: 0.9, brow_inner_up: 0.8 });
    expect((d.brow_up ?? 0) + (d.brow_inner_up ?? 0)).toBeCloseTo(1, 6);
  });

  it("cancela smile/frown y perk/droop, y acota el cuerpo", () => {
    const a = resolveFacialPose({ smile: 0.7, frown: 0.2, perk: 0.8, droop: 0.3 });
    expect(a.smile).toBeCloseTo(0.5, 6);
    expect(a.frown).toBe(0);
    expect(a.perk).toBeCloseTo(0.5, 6);
    expect(a.droop).toBe(0);
  });

  it("da prioridad a los visemas, normaliza la apertura y deriva jaw_open", () => {
    const pose = resolveFacialPose(
      { smile: 0.3, wavy: 0.8, o: 0.4, open_happy: 0.5 },
      { visemes: { viseme_a: 0.7 } },
    );
    const opening = (pose.o ?? 0) + (pose.open_happy ?? 0) + (pose.viseme_a ?? 0);
    expect(opening).toBeLessThanOrEqual(1 + 1e-6);
    expect(pose.viseme_a ?? 0).toBeGreaterThan(0.55);
    expect(pose.viseme_a ?? 0).toBeLessThanOrEqual(0.7);
    expect(pose.wavy ?? 0).toBeLessThan(0.8);
    expect(pose.jaw_open ?? 0).toBeGreaterThan(0.1);
    expect(pose.smile).toBeCloseTo(0.3, 5);
  });

  it("cancela miradas opuestas y limita la magnitud total a 1", () => {
    const pose = resolveFacialPose({
      gaze_left: 0.7,
      gaze_right: 0.2,
      gaze_up: 0.6,
      gaze_down: 0.1,
    });
    expect(pose.gaze_right).toBe(0);
    expect(pose.gaze_down).toBe(0);
    const total = (pose.gaze_left ?? 0) + (pose.gaze_up ?? 0);
    expect(total).toBeCloseTo(1, 6);
    expect(pose.gaze_left / pose.gaze_up).toBeCloseTo(0.5 / 0.5, 1);
  });

  it("lid_raise cede ante el cierre y el parpadeo se atenúa con joy", () => {
    const a = resolveFacialPose({ lid_raise: 1, half: 0.5 }, { blink: 1 });
    expect(a.lid_raise).toBeCloseTo(0.6, 5);
    expect(a.blink).toBeCloseTo(0.5, 5);
    const b = resolveFacialPose({ joy: 0.9 }, { blink: 1 });
    expect(b.blink).toBeCloseTo(0.1, 5);
  });
});
