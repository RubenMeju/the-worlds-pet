/**
 * Motor puro de pesos faciales (sin three.js ni DOM) para poder testearlo.
 *
 * Reglas de composición:
 * 1. Los pesos base (pose del estado / reacción) se interpolaron de forma
 *    exponencial con `smoothWeights`.
 * 2. El parpadeo es una capa superpuesta: se atenúa según cuánto ojo ya está
 *    cerrado (`half`, `sleepy`) o entrecerrado de alegría (`joy`), para no
 *    sumar dos deformaciones de párpado a la vez.
 * 3. Los morphs de apertura de boca se normalizan si su suma pasa de 1.
 * 4. Todo peso queda acotado a [0, 1].
 */

import {
  GESTURES,
  VISEME_MORPHS,
  type BodyGesture,
  type FacialAsymmetry,
  type PersonalityBands,
  type TraitBand,
} from "./expressions.js";
import type { PetAction } from "./PetViewport.js";

export type MorphWeights = Readonly<Record<string, number>>;

const clamp01 = (value: number): number => Math.min(1, Math.max(0, value));
const clampRange = (value: number, min: number, max: number): number =>
  Math.min(max, Math.max(min, value));

/** Contexto opcional para modular un gesto; ausente = neutro exacto. */
export interface GestureContext {
  personality?: PersonalityBands;
  /** Escala explícita de intensidad (1 = neutro), acotada a [0.6, 1.25]. */
  intensity?: number;
}

export interface ResolvedGesture {
  face: Record<string, number>;
  body: BodyGesture;
  /** Escala de duración/amplitud de la reacción transitoria (1 = neutro). */
  reactionScale: number;
}

const bandFactor = (band: TraitBand | undefined, low: number, high: number): number =>
  band === "high" ? high : band === "low" ? low : 1;

/**
 * Firma preparada para el cerebro/personalidad: resuelve el gesto de un
 * estado con intensidad y bandas de personalidad opcionales.
 *
 * Reglas (acotadas, nunca desbloquean gestos que el modelo no tenga):
 * - Sin contexto (o bandas medium) devuelve la pose base con factores 1.
 * - curiosidad alta/low: modula `curious`, `confused`, `thinking` y la escala
 *   de la reacción `surprise`.
 * - humor alto/low: modula `happy`/`learn` (cara y salto).
 * - sociabilidad alta/low: modula `listening`.
 * - `intensity` escala cara y cuerpo en todos los estados.
 */
/**
 * Deriva ambiental de la mirada: en `idle`/`listening` los ojos pasean muy
 * despacio (máx. ~4,5° horizontales y ~2,2° verticales con los morphs gaze_*
 * de ±13°/±10°). `amount` 0..1; sin gaze en la criatura el resultado se
 * filtra después por capacidades. Pura y determinista en `t`.
 */
export function ambientGaze(base: MorphWeights, t: number, amount: number): Record<string, number> {
  const out: Record<string, number> = { ...base };
  const a = clamp01(amount);
  if (a === 0) return out;
  // Amplitud mayor (máx. ~8° horiz. / ~3,5° vert. con morphs de ±13°/±10°)
  // y forma con pausa en los extremos: pow(·, 0,7) se acelera al salir del
  // centro y se detiene cerca del pico, como una mirada que se posa.
  const dwell = (s: number): number => (s >= 0 ? Math.pow(s, 0.7) : -Math.pow(-s, 0.7));
  const yaw = dwell(Math.sin(t * 0.42)) * 0.62 * a;
  const pitch = dwell(Math.sin(t * 0.31 + 1.1)) * 0.35 * a;
  if (yaw >= 0) out.gaze_left = clamp01((base.gaze_left ?? 0) + yaw);
  else out.gaze_right = clamp01((base.gaze_right ?? 0) - yaw);
  if (pitch >= 0) out.gaze_up = clamp01((base.gaze_up ?? 0) + pitch);
  else out.gaze_down = clamp01((base.gaze_down ?? 0) - pitch);
  return out;
}

export function resolveGesture(action: PetAction, context: GestureContext = {}): ResolvedGesture {
  const base = GESTURES[action] ?? GESTURES.idle;
  const p = context.personality ?? {};
  const intensity = clampRange(context.intensity ?? 1, 0.6, 1.25);
  let faceScale = intensity;
  let bodyScale = intensity;

  if (action === "curious" || action === "confused" || action === "thinking") {
    const curiosity = bandFactor(p.curiosity, 0.85, 1.15);
    faceScale *= curiosity;
    if (action !== "thinking") bodyScale *= curiosity;
  }
  if (action === "happy" || action === "learn") {
    const humor = bandFactor(p.humor, 0.9, 1.1);
    faceScale *= humor;
    bodyScale *= bandFactor(p.humor, 0.9, 1.15);
  }
  if (action === "listening") {
    faceScale *= bandFactor(p.sociability, 0.9, 1.1);
  }
  const reactionScale = bandFactor(p.curiosity, 0.85, 1.15);

  const face: Record<string, number> = {};
  for (const [name, value] of Object.entries(base.face)) {
    face[name] = clamp01(value * faceScale);
  }
  const body: BodyGesture = {};
  if (base.body.tilt !== undefined) body.tilt = base.body.tilt * bodyScale;
  if (base.body.hop !== undefined) body.hop = base.body.hop * bodyScale;
  return { face, body, reactionScale };
}

/** Morphs que cierran el ojo y por tanto reducen la amplitud del parpadeo. */
const EYE_OCCLUDERS = ["half", "sleepy", "joy"] as const;

/** Morphs de apertura de boca que se normalizan en conjunto. */
const MOUTH_OPENING = ["o", "open_happy", "tiny", "yawn"] as const;

export interface SpeechMouthOptions {
  /** Con movimiento reducido no se añade aleteo: devuelve la pose base. */
  reducedMotion?: boolean;
  /** Amplitud global 0..1 (por defecto 1). */
  amplitude?: number;
}

/**
 * Capa de habla (S1): mezcla la apertura de boca sobre la pose base SIN
 * sustituir la boca del gesto (la sonrisa de `happy` y `open_happy` sobreviven;
 * `frown`/`smile` se conservan). Usa los morphs de apertura que Pip V4 ya
 * declara (`o`, `tiny`, `wavy`) y no toca párpados, cejas ni mirada.
 * `composeMorphWeights` sigue normalizando la suma de apertura después.
 */
export function speechMouth(
  base: MorphWeights,
  level: number,
  options: SpeechMouthOptions = {},
): Record<string, number> {
  const out: Record<string, number> = { ...base };
  if (options.reducedMotion) return out;
  const amplitude = clampRange(options.amplitude ?? 1, 0, 1);
  const amount = clamp01(level) * amplitude;
  if (amount <= 0) return out;

  const baseO = clamp01(out.o ?? 0);
  const baseTiny = clamp01(out.tiny ?? 0);
  out.o = clamp01(baseO * (1 - 0.35 * amount) + 0.72 * amount);
  out.tiny = clamp01(baseTiny * (1 - 0.5 * amount) + 0.18 * amount * (1 - amount));
  if (out.wavy !== undefined) {
    out.wavy = clamp01(out.wavy * (1 - 0.6 * amount));
  }
  return out;
}

/**
 * Capa de habla v2: añade la forma de la vocal actual (apertura/redondeo)
 * sobre la mezcla de `speechMouth`, sin tocar ojos/cejas/mirada.
 */
export function speechMouthFrame(
  base: MorphWeights,
  shape: { level: number; openness: number; roundness: number },
  options: SpeechMouthOptions = {},
): Record<string, number> {
  const out = speechMouth(base, shape.level, options);
  if (options.reducedMotion) return out;
  const level = clamp01(shape.level);
  if (level <= 0) return out;
  out.open_happy = clamp01((out.open_happy ?? 0) + 0.34 * clamp01(shape.openness));
  out.o = clamp01((out.o ?? 0) + 0.22 * clamp01(shape.roundness));
  if (out.wavy !== undefined) out.wavy = clamp01(out.wavy * (1 - 0.25 * level));
  return out;
}

/**
 * Interpola `current` hacia `target` con factor `1 - e^(-rate·dt)` y pone a
 * cero los pesos que ya no están en el objetivo. Muta `current`.
 */
export function smoothWeights(
  current: Record<string, number>,
  target: MorphWeights,
  dt: number,
  rate = 7,
): void {
  const k = 1 - Math.exp(-dt * rate);
  const names = new Set([...Object.keys(current), ...Object.keys(target)]);
  const safeK = clamp01(k);
  for (const name of names) {
    const goal = target[name] ?? 0;
    current[name] = (current[name] ?? 0) + (goal - (current[name] ?? 0)) * safeK;
  }
}

/**
 * Mezcla dos poses: `base` al 100 % cuando `amount = 0`, `overlay` al 100 %
 * cuando `amount = 1`. Las claves ausentes del overlay se desvanecen a cero
 * (no se quedan pegadas del estado anterior). Todo acotado a [0, 1].
 */
export function blendPose(base: MorphWeights, overlay: MorphWeights, amount: number): Record<string, number> {
  const a = clamp01(amount);
  const names = new Set([...Object.keys(base), ...Object.keys(overlay)]);
  const out: Record<string, number> = {};
  for (const name of names) {
    const from = base[name] ?? 0;
    const to = overlay[name] ?? 0;
    out[name] = clamp01(from + (to - from) * a);
  }
  return out;
}

/**
 * Envolvente de una reacción transitoria: 0 antes/después y pico suave en la
 * mitad de `durationMs`. Con duración no positiva devuelve 0.
 */
export function reactionEnvelope(elapsedMs: number, durationMs: number): number {
  if (durationMs <= 0 || elapsedMs < 0 || elapsedMs > durationMs) return 0;
  return Math.sin((elapsedMs / durationMs) * Math.PI);
}

/**
 * Aplica la capa de parpadeo y las reglas de composición sobre la pose base.
 * `blink` es el pulso 0..1 del temporizador (0 si no toca parpadear).
 */
export function composeMorphWeights(base: MorphWeights, blink: number): Record<string, number> {
  let occluded = 0;
  for (const name of EYE_OCCLUDERS) {
    occluded = Math.max(occluded, clamp01(base[name] ?? 0));
  }
  const effectiveBlink = clamp01(blink) * (1 - occluded);

  let mouthOpening = 0;
  for (const name of MOUTH_OPENING) mouthOpening += clamp01(base[name] ?? 0);
  const mouthScale = mouthOpening > 1 ? 1 / mouthOpening : 1;

  const out: Record<string, number> = {};
  for (const name of Object.keys(base)) {
    const value = clamp01(base[name] ?? 0);
    if (name === "blink") {
      out[name] = Math.max(value, effectiveBlink);
    } else if ((MOUTH_OPENING as readonly string[]).includes(name)) {
      out[name] = clamp01(value * mouthScale);
    } else {
      out[name] = value;
    }
  }
  out.blink = Math.max(out.blink ?? 0, effectiveBlink);
  return out;
}

/**
 * Reduce una pose a los morphs que la criatura declara (capacidad del GLB).
 * Los pesos que el modelo no tiene no llegan a `morphTargetInfluences`.
 */
// ---------------------------------------------------------------------------
// Resolvedor facial con reglas de colisión (Fase 3)
// ---------------------------------------------------------------------------

const BASE_MOUTH_OPEN = ["o", "open_happy", "tiny", "yawn"] as const;
const VISEME_KEYS: readonly string[] = VISEME_MORPHS;
const GAZE_KEYS = ["gaze_left", "gaze_right", "gaze_up", "gaze_down"] as const;

export interface FacialPoseOptions {
  /** Pesos de visemas (capa de habla). Sustituyen parcialmente la boca base. */
  visemes?: MorphWeights;
  /** Pulso de parpadeo 0..1 superpuesto. */
  blink?: number;
}

/**
 * Compone una pose facial final aplicando reglas explícitas de convivencia
 * entre morphs (sin cambiar los pesos base de `GESTURES`):
 * - párpados: los cierres (`half/sleepy/sad`) se normalizan a suma ≤ 1;
 * - cejas: `brow_up` y `brow_down` se cancelan; la suma de subidas ≤ 1;
 * - boca: `smile`/`frown` se cancelan; aperturas + visemas se normalizan ≤ 1;
 *   los visemas tienen prioridad y desvanecen las aperturas base y `wavy`;
 * - `jaw_open` se deriva de la apertura (yawn/open_happy/visemas);
 * - cuerpo: `perk`/`droop` se cancelan y normalizan;
 * - mirada: se cancelan direcciones opuestas y la magnitud total ≤ 1;
 * - parpadeo: se atenúa con el cierre existente y `joy`.
 */
export function resolveFacialPose(
  base: MorphWeights,
  options: FacialPoseOptions = {},
): Record<string, number> {
  const out: Record<string, number> = {};
  for (const [name, value] of Object.entries(base)) {
    if (typeof value === "number" && Number.isFinite(value)) out[name] = clamp01(value);
  }

  // Cejas: polaridad up/down y tope de subida.
  const up = out.brow_up ?? 0;
  const down = out.brow_down ?? 0;
  const browCancel = Math.min(up, down);
  if (browCancel > 0) {
    out.brow_up = up - browCancel;
    out.brow_down = down - browCancel;
  }
  const browLift = (out.brow_up ?? 0) + (out.brow_inner_up ?? 0);
  if (browLift > 1) {
    const k = 1 / browLift;
    if (out.brow_up) out.brow_up *= k;
    if (out.brow_inner_up) out.brow_inner_up *= k;
  }

  // Boca base: sonrisa vs ceño.
  const smile = out.smile ?? 0;
  const frown = out.frown ?? 0;
  const mouthCancel = Math.min(smile, frown);
  if (mouthCancel > 0) {
    out.smile = smile - mouthCancel;
    out.frown = frown - mouthCancel;
  }

  // Cuerpo: perk vs droop.
  const perk = out.perk ?? 0;
  const droop = out.droop ?? 0;
  const bodyCancel = Math.min(perk, droop);
  if (bodyCancel > 0) {
    out.perk = perk - bodyCancel;
    out.droop = droop - bodyCancel;
  }
  const bodySum = (out.perk ?? 0) + (out.droop ?? 0);
  if (bodySum > 1) {
    if (out.perk) out.perk /= bodySum;
    if (out.droop) out.droop /= bodySum;
  }

  // Visemas: capa de habla con prioridad sobre la apertura base.
  const visemeSource = options.visemes ?? base;
  let visemeTotal = 0;
  for (const name of VISEME_KEYS) {
    const value = clamp01(visemeSource[name] ?? 0);
    out[name] = value;
    visemeTotal += value;
  }
  if (visemeTotal > 1) {
    const k = 1 / visemeTotal;
    for (const name of VISEME_KEYS) if (out[name]) out[name] *= k;
    visemeTotal = 1;
  }
  if (visemeTotal > 0) {
    const fade = 1 - 0.85 * visemeTotal;
    for (const name of [...BASE_MOUTH_OPEN, "wavy"]) {
      if (out[name]) out[name] *= fade;
    }
  }

  // Presupuesto de apertura de boca (morphs de apertura + visemas).
  let openSum = visemeTotal;
  for (const name of BASE_MOUTH_OPEN) openSum += out[name] ?? 0;
  if (openSum > 1) {
    const k = 1 / openSum;
    for (const name of BASE_MOUTH_OPEN) if (out[name]) out[name] *= k;
    for (const name of VISEME_KEYS) if (out[name]) out[name] *= k;
    visemeTotal *= k;
  }

  // Mandíbula derivada de la apertura (sin inventar claves fuera del rig).
  const explicitJaw = out.jaw_open ?? 0;
  const autoJaw = clamp01(
    0.5 * (out.yawn ?? 0) +
      0.28 * (out.open_happy ?? 0) +
      0.12 * (out.o ?? 0) +
      0.12 * visemeTotal +
      0.2 * (out.viseme_a ?? 0) +
      0.08 * (out.viseme_o ?? 0) +
      0.04 * (out.viseme_e ?? 0) +
      0.03 * (out.viseme_fv ?? 0) +
      0.02 * (out.viseme_u ?? 0),
  );
  out.jaw_open = clamp01(Math.max(explicitJaw, autoJaw));

  // Párpados: suma de cierres ≤ 1; lid_raise cede si hay cierre.
  const closeSum =
    (out.half ?? 0) + (out.sleepy ?? 0) + (out.sad ?? 0);
  if (closeSum > 1) {
    const k = 1 / closeSum;
    if (out.half) out.half *= k;
    if (out.sleepy) out.sleepy *= k;
    if (out.sad) out.sad *= k;
  }
  const closure = Math.min(1, closeSum);
  if (out.lid_raise) out.lid_raise = clamp01(out.lid_raise * (1 - 0.8 * closure));

  // Parpadeo superpuesto con oclusión.
  const occluded = Math.max(closure, out.joy ?? 0, out.half ?? 0, out.sleepy ?? 0);
  const pulse = clamp01(options.blink ?? 0);
  const baseBlink = clamp01(out.blink ?? 0);
  out.blink = Math.max(baseBlink, pulse * (1 - occluded));

  // Mirada: cancelar opuestos y limitar magnitud total a 1.
  const left = out.gaze_left ?? 0;
  const right = out.gaze_right ?? 0;
  const hCancel = Math.min(left, right);
  if (hCancel > 0) {
    out.gaze_left = left - hCancel;
    out.gaze_right = right - hCancel;
  }
  const gUp = out.gaze_up ?? 0;
  const gDown = out.gaze_down ?? 0;
  const vCancel = Math.min(gUp, gDown);
  if (vCancel > 0) {
    out.gaze_up = gUp - vCancel;
    out.gaze_down = gDown - vCancel;
  }
  let gazeSum = 0;
  for (const name of GAZE_KEYS) gazeSum += out[name] ?? 0;
  if (gazeSum > 1) {
    const k = 1 / gazeSum;
    for (const name of GAZE_KEYS) if (out[name]) out[name] *= k;
  }

  // Acotado final.
  for (const name of Object.keys(out)) out[name] = clamp01(out[name]);
  return out;
}

export function restrictToCapabilities(pose: MorphWeights, available: ReadonlySet<string>): Record<string, number> {
  const out: Record<string, number> = {};
  for (const [name, value] of Object.entries(pose)) {
    if (available.has(name)) out[name] = value;
  }
  return out;
}

export type FacialSide = "L" | "R";

/** Identifica el lado anatómico de mallas como `PipV4_Brow_L` o `PipV4_EarSrc_R_Mesh`. */
export function facialSideForObjectName(name: string): FacialSide | null {
  if (/_L(?:[._]|$)/.test(name)) return "L";
  if (/_R(?:[._]|$)/.test(name)) return "R";
  return null;
}

/**
 * Aplica multiplicadores por lado a una pose ya resuelta. No cambia nombres de
 * morphs, no escribe en las mallas y devuelve siempre una copia independiente.
 */
export function applyFacialAsymmetry(
  base: MorphWeights,
  side: FacialSide | null,
  asymmetry?: FacialAsymmetry,
): Record<string, number> {
  const out: Record<string, number> = { ...base };
  if (!side || !asymmetry) return out;
  for (const [name, factors] of Object.entries(asymmetry)) {
    const factor = factors[side];
    if (factor === undefined || out[name] === undefined) continue;
    out[name] = clamp01(out[name] * factor);
  }
  return out;
}

/**
 * Temporizador de parpadeo: pulsos de ~0,22 s cada 2,6–4,8 s. La primera
 * pausa es fija (1,6 s) y el intervalo se sortea tras cada pulso. Inyectar
 * `rng` lo hace determinista en tests.
 */
export class BlinkTimer {
  private phaseStart = 1.6;
  private interval = 3.2;
  // El primer pulso ya está programado desde el arranque (1,6 s).
  private inPulse = true;
  private doubleAt: number | null = null;

  constructor(
    private readonly rng: () => number = Math.random,
    private readonly duration = 0.22,
  ) {}

  pulse(t: number): number {
    // Segundo parpadeo tras una pausa corta (25 % de las veces).
    if (this.doubleAt !== null && t >= this.doubleAt) {
      this.phaseStart = this.doubleAt;
      this.doubleAt = null;
      this.inPulse = true;
    }
    if (t - this.phaseStart >= this.interval) {
      this.phaseStart = t;
      this.interval = 2.6 + this.rng() * 2.2;
      this.inPulse = true;
    }
    const phase = (t - this.phaseStart) / this.duration;
    if (phase > 1 && this.inPulse) {
      this.inPulse = false;
      if (this.rng() > 0.75) this.doubleAt = t + 0.35;
    }
    return phase >= 0 && phase <= 1 ? Math.sin(phase * Math.PI) : 0;
  }
}
