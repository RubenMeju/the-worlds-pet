import type { PetAction } from "./PetViewport.js";

/**
 * Criaturas de Claude (ronda 01) disponibles en esta prueba de integración.
 *
 * TEMPORAL: este registro y su selector son una herramienta de evaluación
 * visual, no una funcionalidad para usuarios finales. Pip es la criatura
 * inicial de la prueba (recomendación del README de Claude), sin que eso
 * sea una elección de mascota definitiva.
 *
 * Proporciones (README de Claude): en las cuatro, la cabeza sin el adorno
 * superior es el 50-51 % de la altura total (con adorno: Nimbo 58 %, Pip
 * 63 %, Lumi 59 %, Mo 51 %). Ningún modelo fue diseñado como etapa de un
 * sistema de crecimiento: son cuatro conceptos alternativos con
 * proporciones infantiles/chibi parecidas. Mo es el de menor proporción
 * total cabeza/altura; no se les asigna ninguna edad ni etapa.
 */
export interface ClaudeCreature {
  id: string;
  label: string;
  url: string;
  /** Miniatura para el selector principal (solo las criaturas destacadas). */
  avatar?: string;
  /**
   * Morphs faciales canónicos que el GLB declara (ver `CLAUDE_RIG_MORPHS`).
   * Lista vacía = el modelo no trae morph targets y solo puede animarse con
   * el movimiento procedural de la raíz (respiración, salto, inclinación).
   * El canvas intersecta esta declaración con los `targetNames` reales del
   * GLB: si un modelo no anuncia un morph, nunca se le aplica.
   */
  morphs: readonly string[];
}

/**
 * Vocabulario canónico de morphs (contrato en docs/architecture/pet-gestures.md).
 * Los nombres existentes son los de las cuatro criaturas de Claude; los nuevos
 * (`lid_raise`, `brow_*`) solo los declararán los modelos que los implementen
 * (p. ej. el futuro rig de Pip V4). No inventar nombres fuera de esta lista.
 */
export const CLAUDE_RIG_MORPHS = [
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
  // cejas
  "brow_up",
  "brow_inner_up",
  "brow_down",
  // mirada (dirección de los ojos; solo rigs que la implementen)
  "gaze_left",
  "gaze_right",
  "gaze_up",
  "gaze_down",
  // cuerpo
  "perk",
  "droop",
] as const;

/** Morphs que traen las cuatro criaturas de Claude ronda 01 (13 targets). */
export const CLAUDE_01_MORPHS: readonly string[] = [
  "blink",
  "half",
  "sleepy",
  "sad",
  "smile",
  "joy",
  "o",
  "open_happy",
  "frown",
  "wavy",
  "tiny",
  "perk",
  "droop",
];

/**
 * Morphs del rig facial de Pip V4 (`pip_baby_v4_rig.glb`, generado por
 * `art/mascot-design/pip-baby-v4/add_pip_baby_v4_rig.py`): párpados, cejas,
 * boca y mirada. `perk`/`droop` de cuerpo aún no existen (se omiten solos).
 */
export const PIP_V4_RIG_MORPHS: readonly string[] = [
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
  "gaze_left",
  "gaze_right",
  "gaze_up",
  "gaze_down",
];

export const CLAUDE_CREATURES: readonly ClaudeCreature[] = [
  // Pip V4 (art/mascot-design/pip-baby-v4): reconstrucción artística completa
  // de ejemplo.png (cabeza orgánica con mofletes, ojos con párpado carnoso,
  // hocico con nariz y boca abierta, orejas cóncavas, antena con orbe emisivo
  // y bufanda de punto con textura). `pip-baby-v4-rig.glb` conserva la malla
  // de `pip-baby-v4.glb` y añade el rig facial de párpados, cejas, boca y
  // mirada (18 morphs canónicos).
  {
    id: "pip-v4",
    label: "Pip V4",
    // ?v=2: cache-busting tras añadir boca/mirada (mismo nombre de archivo).
    url: "/pet/pip-baby-v4-rig.glb?v=2",
    avatar: "/pet/avatars/pip-v4.png?v=2",
    morphs: PIP_V4_RIG_MORPHS,
  },
  // Pip V3 (art/mascot-design/versiones-anteriores/pip-baby-v3): primera pasada medida sobre
  // ejemplo.png (proporciones y paleta extraídas por análisis de imagen).
  { id: "pip-v3", label: "Pip V3", url: "/pet/pip-baby-v3.glb", morphs: [] },
  { id: "pip-v2", label: "Pip V2", url: "/pet/pip-baby-v2.glb", morphs: [] },
  {
    id: "nimbo",
    label: "Nimbo",
    url: "/pet/claude/01_LITTLE_CLOUD.glb",
    avatar: "/pet/avatars/nimbo.png?v=2",
    morphs: CLAUDE_01_MORPHS,
  },
  {
    id: "pip",
    label: "Pip",
    url: "/pet/claude/02_LITTLE_WONDER.glb",
    morphs: CLAUDE_01_MORPHS,
  },
  {
    id: "lumi",
    label: "Lumi",
    url: "/pet/claude/03_SOFT_SPIRIT.glb",
    avatar: "/pet/avatars/lumi.png?v=2",
    morphs: CLAUDE_01_MORPHS,
  },
  {
    id: "mo",
    label: "Mo",
    url: "/pet/claude/04_TINY_BEING.glb",
    avatar: "/pet/avatars/mo.png?v=2",
    morphs: CLAUDE_01_MORPHS,
  },
];

export const DEFAULT_CLAUDE_CREATURE_ID = "pip-v4";

export function creatureById(id: string): ClaudeCreature {
  return CLAUDE_CREATURES.find((c) => c.id === id) ?? CLAUDE_CREATURES[0];
}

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
 * un gesto no requiere tocar el canvas; una criatura sin los morphs que pide
 * simplemente aplica la parte que sí declara (degradación por capacidades).
 */
export interface GestureSpec {
  face: Readonly<Record<string, number>>;
  body: BodyGesture;
}

/**
 * Biblioteca de gestos por estado. Los pesos faciales son los mismos que
 * antes vivían en `EXPRESSION_FOR_ACTION` (que se conserva derivado para
 * compatibilidad): boca `smile/open_happy/o/frown/wavy/tiny`, párpado
 * superior `sleepy/half/sad`, párpado inferior `smile/joy`, cuerpo `perk/droop`.
 * `blink` no vive aquí: lo superpone el temporizador del canvas.
 */
export const GESTURES: Record<PetAction, GestureSpec> = {
  idle: { face: { smile: 0.25 }, body: {} },
  listening: { face: { perk: 0.7, o: 0.6, smile: 0.15 }, body: {} },
  thinking: {
    face: { half: 0.55, wavy: 0.7, droop: 0.25, gaze_up: 0.5, gaze_left: 0.3 },
    body: {},
  },
  happy: {
    face: { open_happy: 0.85, smile: 0.4, joy: 0.8, perk: 0.4 },
    body: { hop: 0.045 },
  },
  learn: {
    face: { open_happy: 1, smile: 0.4, joy: 0.9, perk: 0.8 },
    body: { hop: 0.045 },
  },
  curious: {
    face: { o: 0.75, perk: 0.6, smile: 0.2, gaze_up: 0.25 },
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
      o: 0.3,
      droop: 0.2,
      gaze_right: 0.35,
      gaze_down: 0.1,
    },
    body: { tilt: 0.035 },
  },
  error: {
    face: { frown: 0.8, sad: 0.7, droop: 0.7, tiny: 0.3, gaze_down: 0.25 },
    body: {},
  },
};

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
export type ReactionId = "surprise";

export interface ReactionSpec extends GestureSpec {
  /** Duración total de la reacción en milisegundos. */
  durationMs: number;
}

/**
 * Catálogo de reacciones. `surprise` usa morphs de cejas/párpado que solo
 * existirán cuando el rig de Pip V4 los declare; en las Claude ronda 01 solo
 * se aplica `o` (el resto se ignora por capacidades).
 */
export const REACTIONS: Record<ReactionId, ReactionSpec> = {
  surprise: {
    face: { brow_up: 1, lid_raise: 0.7, o: 0.9 },
    body: { hop: 0.035 },
    durationMs: 450,
  },
};

/**
 * Qué reacción dispara cada estado al entrar (un resultado de aprendizaje
 * aceptado sorprende antes de asentarse en `learn`). Determinista: nunca lo
 * decide la IA.
 */
export const REACTION_FOR_ACTION: Partial<Record<PetAction, ReactionId>> = {
  learn: "surprise",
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
