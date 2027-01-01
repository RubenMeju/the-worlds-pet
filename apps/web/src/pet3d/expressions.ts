import type { PetAction } from "./PetViewport.js";

/**
 * Pip V4 es la única criatura del producto (PROJECT_SPEC §11, v0.6): sin
 * selector de mascotas ni criaturas alternativas en runtime. Las fuentes de
 * arte de pruebas anteriores viven en `art/`, fuera de `public/`.
 */
export interface PetCreature {
  id: string;
  label: string;
  url: string;
  /** GLB simplificado opcional para móviles de gama baja / ahorro de datos. */
  lodUrl?: string;
  avatar?: string;
  /**
   * Morphs faciales canónicos que el GLB declara (ver `RIG_MORPHS`).
   * El canvas intersecta esta declaración con los `targetNames` reales del
   * GLB: si un modelo no anuncia un morph, nunca se le aplica.
   */
  morphs: readonly string[];
}

/**
 * Vocabulario canónico de morphs (contrato en docs/architecture/pet-gestures.md).
 * No inventar nombres fuera de esta lista: los gestos y reacciones solo usan
 * estos, y se filtran por las capacidades reales del rig.
 */
export const RIG_MORPHS = [
  // párpado superior
  "blink",
  "half",
  "sleepy",
  "sad",
  "lid_raise",
  // párpado inferior
  "smile",
  "joy",
  // boca
  "o",
  "open_happy",
  "frown",
  "wavy",
  "tiny",
  "yawn",
  // cejas
  "brow_up",
  "brow_inner_up",
  "brow_down",
  // mirada (dirección de los ojos)
  "gaze_left",
  "gaze_right",
  "gaze_up",
  "gaze_down",
  // cuerpo
  "perk",
  "droop",
  // boca: visemas reales y mandíbula (Fase 3)
  "viseme_a",
  "viseme_e",
  "viseme_i",
  "viseme_o",
  "viseme_u",
  "viseme_m",
  "viseme_fv",
  "jaw_open",
] as const;

/** Visemas del rig facial (Fase 3). */
export const VISEME_MORPHS = [
  "viseme_a",
  "viseme_e",
  "viseme_i",
  "viseme_o",
  "viseme_u",
  "viseme_m",
  "viseme_fv",
] as const;

export type VisemeId = (typeof VISEME_MORPHS)[number];

/**
 * Morphs del rig facial y corporal de Pip V9 (heredados del rig facial V4/V5/V6/V7/V8):
 * párpados, cejas, boca, mirada, bostezo y postura. 30 morphs: 22 base + 7
 * visemas + `jaw_open`.
 * Los nombres internos de nodos/materiales del GLB (`PipV4_*`) se mantienen
 * por compatibilidad con el runtime y la asimetría facial.
 */
export const PIP_V9_RIG_MORPHS: readonly string[] = [
  "blink",
  "half",
  "sleepy",
  "sad",
  "lid_raise",
  "brow_up",
  "brow_inner_up",
  "brow_down",
  "smile",
  "open_happy",
  "o",
  "frown",
  "wavy",
  "tiny",
  "yawn",
  "joy",
  "perk",
  "droop",
  "gaze_left",
  "gaze_right",
  "gaze_up",
  "gaze_down",
  "viseme_a",
  "viseme_e",
  "viseme_i",
  "viseme_o",
  "viseme_u",
  "viseme_m",
  "viseme_fv",
  "jaw_open",
];

/**
 * Única criatura del producto. Activo **V9**: cuerpo continuo `PipV9_Body`
 * (100 % quads, 11.856 tris), cuello real bajo la bufanda, rig de 53 huesos
 * con mandíbula y lengua, orejas redondeadas V5 conservadas, 30 morphs y 54
 * animaciones. LOD móvil con cuerpo/cara/orejas decimadas y morphs
 * transferidos (23.649 tris). Exportación compactada con poda de canales en
 * rest pose y deduplicación de accessors/samplers.
 * `url` = GLB principal (`?v=1`), `lodUrl` = LOD móvil (`?v=1`).
 * El póster `/pet/pip-poster.png` es el fallback 2D y la carga previa.
 */
export const PIP_V9: PetCreature = {
  id: "pip-v9",
  label: "Meli",
  url: "/pet/pip-baby-v9-rig.glb?v=1",
  lodUrl: "/pet/pip-baby-v9-lod.glb?v=1",
  avatar: "/pet/avatars/pip-v9.png?v=1",
  morphs: PIP_V9_RIG_MORPHS,
};

/** Movimiento procedural de la raíz que acompaña a un gesto facial. */
export interface BodyGesture {
  /** Inclinación lateral de la raíz en radianes (sesgo de curiosidad). */
  tilt?: number;
  /** Altura del salto de entusiasmo como fracción de TARGET_HEIGHT. */
  hop?: number;
}

/**
 * Gesto sostenido de un estado: pose facial + movimiento de raíz.
 * Es solo dato: el motor (`rig.ts`) lo mezcla y el canvas lo pinta. Añadir
 * un gesto no requiere tocar el canvas; el rig aplica la parte que declara
 * (degradación por capacidades).
 */
export interface GestureSpec {
  face: Readonly<Record<string, number>>;
  body: BodyGesture;
}

/** Multiplicadores independientes por lado para una morph ya resuelta. */
export type FacialAsymmetry = Readonly<
  Record<string, Readonly<{ L?: number; R?: number }>>
>;

/**
 * Asimetrías sutiles de actuación. Se aplican después de `resolveFacialPose`,
 * por lo que no alteran los presets ni las reglas de colisión existentes.
 * Los valores son multiplicadores, no pesos nuevos ni una segunda autoridad.
 */
export const GESTURE_ASYMMETRY: Partial<Record<PetAction, FacialAsymmetry>> = {
  thinking: {
    brow_inner_up: { L: 0.45, R: 1.15 },
    half: { L: 0.9, R: 1.0 },
  },
  curious: {
    brow_up: { L: 0.65, R: 1.15 },
    perk: { L: 0.85, R: 1.05 },
  },
  confused: {
    brow_inner_up: { L: 1.0, R: 0.35 },
    brow_down: { L: 0.25, R: 1.0 },
    half: { L: 0.85, R: 1.0 },
  },
  error: {
    brow_inner_up: { L: 0.75, R: 1.15 },
    droop: { L: 0.95, R: 1.05 },
  },
  listening: {
    brow_up: { L: 0.8, R: 1.15 },
    perk: { L: 0.9, R: 1.08 },
  },
  speaking: {
    joy: { L: 0.95, R: 1.05 },
    perk: { L: 0.9, R: 1.1 },
  },
};

/**
 * Biblioteca de gestos por estado. Los pesos faciales de boca usan
 * `smile/open_happy/o/frown/wavy/tiny`, párpado superior
 * `sleepy/half/sad`, párpado inferior `smile/joy`, cuerpo `perk/droop`.
 * `blink` no vive aquí: lo superpone el temporizador del canvas.
 * `speaking` es el gesto base mientras Meli "habla" por texto o voz: la
 * apertura de boca la añade la capa de habla (`speechMouth` en `rig.ts`).
 */
export const GESTURES: Record<PetAction, GestureSpec> = {
  idle: { face: { smile: 0.22, joy: 0.08 }, body: {} },
  listening: {
    face: { perk: 0.65, brow_up: 0.25, o: 0.28, smile: 0.2, joy: 0.12 },
    body: {},
  },
  thinking: {
    face: {
      half: 0.55,
      wavy: 0.7,
      brow_inner_up: 0.25,
      droop: 0.25,
      gaze_up: 0.5,
      gaze_left: 0.3,
    },
    // Ladeo de raíz para el fallback sin clips; en 3D la cabeza usa HeadMode
    // "thinking" (misma intención, articulada sobre cuello/cabeza).
    body: { tilt: -0.035 },
  },
  speaking: { face: { smile: 0.32, joy: 0.1, perk: 0.15 }, body: {} },
  happy: {
    face: { open_happy: 0.82, smile: 0.48, joy: 0.9, perk: 0.55 },
    body: { hop: 0.045 },
  },
  learn: {
    face: { open_happy: 0.95, smile: 0.45, joy: 0.95, perk: 0.8, brow_up: 0.3 },
    body: { hop: 0.045 },
  },
  curious: {
    face: { o: 0.7, perk: 0.6, smile: 0.2, joy: 0.1, brow_up: 0.3, gaze_up: 0.25 },
    body: { tilt: -0.05 },
  },
  // Duda por conocimiento disputado/ambiguo/desconocido (no es un fallo
  // técnico): entrecerrar + boca ondulada + ceja interna arriba + ladeo al
  // lado contrario que `curious`. En Pip V4 se lee con half + brow_inner_up.
  confused: {
    face: {
      half: 0.45,
      wavy: 0.85,
      brow_inner_up: 0.7,
      brow_down: 0.15,
      o: 0.28,
      droop: 0.35,
      gaze_right: 0.35,
      gaze_down: 0.1,
    },
    body: { tilt: 0.035 },
  },
  eat: {
    face: { o: 0.5, smile: 0.48, joy: 0.35, perk: 0.2 },
    body: { hop: 0.01 },
  },
  play: {
    face: { open_happy: 0.85, smile: 0.5, joy: 0.8, perk: 0.4 },
    body: { hop: 0.055 },
  },
  affection: {
    face: { joy: 0.95, smile: 0.65, open_happy: 0.35, brow_up: 0.2, perk: 0.3 },
    body: { hop: 0.03 },
  },
  sleep: {
    // Ojos cerrados reales (blink) + boca pequeña cerrada (tiny) para una
    // sonrisita tranquila; cejas y cuerpo relajados como en la pose dormida.
    face: { blink: 0.92, sleepy: 0.1, tiny: 0.45, droop: 0.72, smile: 0.08, gaze_down: 0.35 },
    body: {},
  },
  error: {
    face: {
      frown: 0.8,
      sad: 0.7,
      droop: 0.75,
      brow_inner_up: 0.25,
      tiny: 0.3,
      gaze_down: 0.25,
    },
    body: {},
  },
};

/**
 * Capa vital sobre la cara base: el estado real de la mascota (mood/energy del
 * backend) modula postura y expresión sin sustituir el gesto. Pura y acotada.
 */
export interface VitalState {
  moodKey?: string | null;
  energy?: number;
}

export function vitalFace(
  base: Readonly<Record<string, number>>,
  action: PetAction,
  vital: VitalState = {},
): Record<string, number> {
  const out: Record<string, number> = { ...base };
  if (action === "sleep" || action === "error") return out;
  const energy =
    typeof vital.energy === "number" && Number.isFinite(vital.energy)
      ? Math.max(0, Math.min(100, vital.energy))
      : 100;
  const tired = energy < 35 ? 1 - energy / 35 : 0;
  const add = (name: string, value: number) => {
    out[name] = Math.min(1, Math.max(0, (out[name] ?? 0) + value));
  };
  if (tired > 0) {
    add("droop", 0.18 * tired);
    add("sleepy", 0.22 * tired);
    if (out.smile) out.smile = Math.max(0, out.smile - 0.12 * tired);
  }
  if (vital.moodKey === "sleepy") {
    add("sleepy", 0.22);
    add("droop", 0.12);
    add("gaze_down", 0.08);
  } else if (vital.moodKey === "happy") {
    add("smile", 0.12);
    add("joy", 0.12);
    add("perk", 0.15);
  } else if (vital.moodKey === "sad") {
    add("sad", 0.2);
    add("droop", 0.15);
    add("brow_inner_up", 0.15);
  }
  return out;
}

/**
 * Pesos faciales por estado (forma histórica). Derivado de `GESTURES` para
 * que no existan dos fuentes de verdad; se mantiene exportado porque los
 * tests y consumidores previos lo esperan.
 */
export const EXPRESSION_FOR_ACTION: Record<PetAction, Readonly<Record<string, number>>> =
  Object.fromEntries(
    (Object.keys(GESTURES) as PetAction[]).map((action) => [action, GESTURES[action].face]),
  ) as Record<PetAction, Readonly<Record<string, number>>>;

/** Reacciones transitorias: se superponen al gesto del estado y se apagan. */
export type ReactionId = "surprise" | "delight";

export interface ReactionSpec extends GestureSpec {
  /** Duración total de la reacción en milisegundos. */
  durationMs: number;
}

/**
 * Catálogo de reacciones. `surprise` usa morphs de cejas/párpado que solo
 * existen en el rig de Pip V4; si faltara alguno se ignora por capacidades.
 */
export const REACTIONS: Record<ReactionId, ReactionSpec> = {
  surprise: {
    face: { brow_up: 1, lid_raise: 0.7, o: 0.9 },
    body: { hop: 0.035 },
    durationMs: 450,
  },
  delight: {
    face: { open_happy: 0.7, joy: 0.6, brow_up: 0.35 },
    body: { hop: 0.02 },
    durationMs: 520,
  },
};

/**
 * Qué reacción dispara cada estado al entrar (un resultado de aprendizaje
 * aceptado sorprende antes de asentarse en `learn`). Determinista: nunca lo
 * decide la IA.
 */
export const REACTION_FOR_ACTION: Partial<Record<PetAction, ReactionId>> = {
  learn: "surprise",
  eat: "delight",
  play: "delight",
  affection: "delight",
};

/**
 * Tabla determinista outcome/status de la interacción → estado visible.
 * La IA nunca elige el estado: App.tsx solo consulta esta tabla. `confused`
 * cubre duda de conocimiento (disputado/ambiguo/desconocido); `error` queda
 * reservado para fallos técnicos (red, proveedor, timeout).
 */
export const ACTION_FOR_OUTCOME: Readonly<Record<string, PetAction>> = {
  accepted: "learn",
  duplicate: "happy",
  known: "happy",
  greeting: "happy",
  emotion: "happy",
  social: "happy",
  pending_review: "curious",
  rejected: "idle",
  disputed: "confused",
  ambiguous: "confused",
  unknown: "confused",
  unavailable: "error",
};

/** Estado para un outcome/status; un valor no reconocido cae en `curious`. */
export function actionForOutcome(outcome: string | null | undefined): PetAction {
  return outcome ? (ACTION_FOR_OUTCOME[outcome] ?? "curious") : "curious";
}

/**
 * Bandas cualitativas de personalidad (mismo contrato que
 * `apps/api/worldpet/personality.py`: low ≤ 33, high ≥ 66). El canvas solo
 * recibe bandas, nunca números crudos, y su ausencia equivale a todo `medium`.
 */
export type TraitBand = "low" | "medium" | "high";

export type TraitKey = "curiosity" | "sociability" | "humor" | "courage" | "affection" | "patience";

export type PersonalityBands = Partial<Record<TraitKey, TraitBand>>;

export const BAND_LOW_MAX = 33;
export const BAND_HIGH_MIN = 66;

export function traitBand(value: number): TraitBand {
  if (value <= BAND_LOW_MAX) return "low";
  if (value >= BAND_HIGH_MIN) return "high";
  return "medium";
}

export function personalityBands(
  values: Partial<Record<TraitKey, number>>,
): PersonalityBands {
  const bands: PersonalityBands = {};
  for (const key of Object.keys(values) as TraitKey[]) {
    const value = values[key];
    if (typeof value === "number" && Number.isFinite(value)) {
      bands[key] = traitBand(value);
    }
  }
  return bands;
}
