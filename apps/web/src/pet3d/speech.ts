import type { VisemeId } from "./expressions.js";

/**
 * Reloj de habla estimado desde el texto (S1, PROJECT_SPEC §11).
 *
 * Puro y determinista: no depende de DOM, Three.js ni del reloj real. Da la
 * duración aproximada de una frase, el número de caracteres ya "pronunciados"
 * (para el revelado progresivo del transcript) y un nivel 0..1 para la capa
 * de boca de Meli cuando no hay audio TTS real (modo texto o voz caída).
 *
 * El ritmo es una estimación silábica consciente de Unicode: se recorren
 * code points (no bytes ni unidades UTF-16) y se añaden pausas en puntuación.
 */

export interface SpeechProgress {
  /** Code points ya "pronunciados" (para `visibleText`). */
  revealed: number;
  /** Total de code points del texto. */
  total: number;
  /** true cuando la duración estimada ha terminado. */
  done: boolean;
  /** Nivel 0..1 para `speechMouth` (0 antes de hablar, en pausas y al final). */
  level: number;
}

const CHAR_MS = 55;
const SPACE_MS = 18;
const SHORT_PAUSE_MS = 150;
const LONG_PAUSE_MS = 280;
const MIN_DURATION_MS = 450;
const SPEECH_HZ = 4.3;
const ATTACK_MS = 110;
const RELEASE_MS = 140;

const LONG_PAUSE_CHARS = new Set([".", "!", "?", "…", "。", "！", "？", "؟"]);
const SHORT_PAUSE_CHARS = new Set([",", ";", ":", "—", "–", "،", "؛"]);

interface SpeechStep {
  char: string;
  startMs: number;
  endMs: number;
  revealAtMs: number;
  speech: boolean;
}

interface SpeechTimeline {
  steps: SpeechStep[];
  totalMs: number;
}

function pauseAfter(char: string): number {
  if (LONG_PAUSE_CHARS.has(char)) return LONG_PAUSE_MS;
  if (SHORT_PAUSE_CHARS.has(char)) return SHORT_PAUSE_MS;
  return 0;
}

function isWhitespace(char: string): boolean {
  return /\s/.test(char);
}

function buildTimeline(text: string): SpeechTimeline {
  const chars = Array.from(text);
  if (chars.length === 0) return { steps: [], totalMs: 0 };
  let cursor = 0;
  const steps: SpeechStep[] = [];
  for (const char of chars) {
    const whitespace = isWhitespace(char);
    const pause = pauseAfter(char);
    const spoken = !whitespace && pause === 0;
    const duration = spoken ? CHAR_MS : whitespace ? SPACE_MS : 0;
    const startMs = cursor;
    const endMs = cursor + duration;
    steps.push({
      char,
      startMs,
      endMs,
      revealAtMs: endMs,
      speech: spoken,
    });
    cursor = endMs + pause;
  }
  return { steps, totalMs: Math.max(cursor, MIN_DURATION_MS) };
}

/**
 * Trocea un texto para síntesis de voz (máx. `maxChars` por trozo, el límite
 * del endpoint) sin cortar palabras: por frases y, si una frase es enorme,
 * por el último espacio antes del límite. Puro y testeable.
 */
export function chunkSpeechText(text: string, maxChars = 500): string[] {
  const clean = text.replace(/\s+/gu, " ").trim();
  if (!clean) return [];
  const limit = Math.max(1, maxChars);
  const sentences =
    clean.match(/[^.!?…]+[.!?…]+["»”)]?\s*|[^.!?…]+$/gu) ?? [clean];
  const chunks: string[] = [];
  let current = "";
  const pushLong = (sentence: string) => {
    let rest = sentence;
    while (rest.length > limit) {
      const cut = rest.lastIndexOf(" ", limit);
      const at = cut > 0 ? cut : limit;
      chunks.push(rest.slice(0, at).trim());
      rest = rest.slice(at).trim();
    }
    return rest;
  };
  for (const raw of sentences) {
    const sentence = raw.trim();
    if (!sentence) continue;
    if (sentence.length > limit) {
      if (current) {
        chunks.push(current);
        current = "";
      }
      current = pushLong(sentence);
      continue;
    }
    const candidate = current ? `${current} ${sentence}` : sentence;
    if (candidate.length <= limit) {
      current = candidate;
    } else {
      chunks.push(current);
      current = sentence;
    }
  }
  if (current) chunks.push(current);
  return chunks.filter(Boolean);
}

/** Duración estimada de la frase en milisegundos (0 si está vacía). */
export function estimateSpeechDurationMs(text: string): number {
  return buildTimeline(text).totalMs;
}

function clamp01(value: number): number {
  return Math.min(1, Math.max(0, value));
}

/** Texto ya revelado tras `revealed` code points (sin romper emoji/CJK). */
export function visibleText(text: string, revealed: number): string {
  const chars = Array.from(text);
  if (revealed <= 0) return "";
  if (revealed >= chars.length) return text;
  return chars.slice(0, revealed).join("");
}

/** Progreso del reloj de habla en `elapsedMs` desde el inicio de la frase. */
export function speechProgress(text: string, elapsedMs: number): SpeechProgress {
  const chars = Array.from(text);
  const total = chars.length;
  if (total === 0) {
    return { revealed: 0, total: 0, done: true, level: 0 };
  }
  const timeline = buildTimeline(text);
  const elapsed = Math.max(0, elapsedMs);
  const done = elapsed >= timeline.totalMs;

  let revealed = 0;
  for (const step of timeline.steps) {
    if (step.revealAtMs <= elapsed) revealed += 1;
    else break;
  }

  let level = 0;
  if (!done) {
    const current = timeline.steps.find(
      (step) => elapsed >= step.startMs && elapsed < step.endMs,
    );
    if (current && current.speech) {
      const envelope =
        Math.min(1, elapsed / ATTACK_MS) *
        Math.min(1, (timeline.totalMs - elapsed) / RELEASE_MS);
      const oscillation =
        0.35 +
        0.65 * (0.5 + 0.5 * Math.sin(2 * Math.PI * SPEECH_HZ * (elapsed / 1000)));
      level = clamp01(oscillation * clamp01(envelope));
    }
  }

  return { revealed, total, done, level };
}

/**
 * Estado mutable del audio real (TTS) que el reproductor escribe y el canvas
 * lee por frame sin re-renders: `level` RMS 0..1 o null si aún no suena;
 * `progress` 0..1 del texto consumido o null en modo estimado.
 */
export interface SpeechAudioState {
  level: number | null;
  progress: number | null;
}

/** Perfil de boca para un instante del habla (lip-sync v2, modo texto). */
export interface SpeechMouthShape {
  /** Apertura 0..1. */
  level: number;
  /** Apertura de vocales abiertas (a/e) 0..1. */
  openness: number;
  /** Redondeo de vocales redondas (o/u) 0..1. */
  roundness: number;
}

const OPEN_VOWELS = new Set(Array.from("aeiouAEIOUáéíóúàèìòùâêîôûäëïöü"));
const OPEN_A = new Set(Array.from("aeAEáéàèâêäë"));
const ROUND_O = new Set(Array.from("ouOUóúòùôûöü"));

function vowelShape(char: string): { open: number; round: number } {
  if (OPEN_A.has(char)) return { open: 1, round: 0 };
  if (ROUND_O.has(char)) return { open: 0.25, round: 1 };
  if (OPEN_VOWELS.has(char)) return { open: 0.4, round: 0.2 };
  const cp = char.codePointAt(0) ?? 0;
  // Scripts no latinos (CJK, árabe, cirílico, índicas…): variación genérica
  // determinista por code point, sin asumir alfabeto ni espacios.
  if (cp > 0x024f) return { open: 0.45 + ((cp % 5) * 0.1), round: (cp % 3) * 0.25 };
  return { open: 0.25, round: 0.15 };
}

/**
 * Forma de boca sincronizada con el texto real: sílabas, pausas y vocales.
 * Pura y determinista. `elapsedMs` desde el inicio de la frase.
 */
export function speechMouthShape(text: string, elapsedMs: number): SpeechMouthShape {
  const zeros: SpeechMouthShape = { level: 0, openness: 0, roundness: 0 };
  if (!text) return zeros;
  const timeline = buildTimeline(text);
  const elapsed = Math.max(0, elapsedMs);
  if (elapsed >= timeline.totalMs) return zeros;
  const current = timeline.steps.find(
    (step) => elapsed >= step.startMs && elapsed < step.endMs,
  );
  if (!current || !current.speech) return zeros;
  const envelope =
    Math.min(1, elapsed / ATTACK_MS) *
    Math.min(1, (timeline.totalMs - elapsed) / RELEASE_MS);
  const index = timeline.steps.indexOf(current);
  const shape = vowelShape(current.char);
  const phase = (Array.from(current.char).reduce((a, c) => a + (c.codePointAt(0) ?? 0), 0) % 7) * 0.45;
  const syllable =
    0.32 +
    0.68 * (0.5 + 0.5 * Math.sin(2 * Math.PI * SPEECH_HZ * (elapsed / 1000) + phase + index * 0.01));
  const level = clamp01(syllable * clamp01(envelope) * (0.55 + 0.45 * Math.max(shape.open, shape.round)));
  return {
    level,
    openness: clamp01(shape.open * level),
    roundness: clamp01(shape.round * level),
  };
}

/**
 * Nivel oscilante 0..1 para la capa de boca durante `speaking` (modo texto o
 * sin audio). `tSeconds` es el tiempo desde que empezó la acción. Con
 * `reducedMotion` el nivel es 0 (sin aleteo; la pose se conserva).
 */
export function speechLevelAt(tSeconds: number, reducedMotion = false): number {
  if (reducedMotion) return 0;
  const wave = 0.5 + 0.5 * Math.sin(2 * Math.PI * SPEECH_HZ * tSeconds);
  return clamp01(0.25 + 0.75 * wave);
}


// ---------------------------------------------------------------------------
// Visemas (Fase 3): mapeo determinista texto → forma de boca
// ---------------------------------------------------------------------------

export interface SpeechViseme {
  /** Pesos 0..1 por morph de visema (normalmente uno dominante). */
  weights: Partial<Record<VisemeId, number>>;
  /** Apertura/énfasis global 0..1 (para mandíbula y nivel de voz). */
  level: number;
}

const CONSONANT_VISEME_AMOUNT = 0.38;

function normalizeLetter(char: string): string {
  return char.normalize("NFD").replace(/[\u0300-\u036f]/g, "").toLowerCase();
}

function visemeForChar(char: string): { id: VisemeId; amount: number } | null {
  const c = normalizeLetter(char);
  if (!c) return null;
  if (/\s/.test(c)) return null;
  if (/[.,;:!?…—–\-"'()\[\]{}¿¡]/u.test(c)) return null;
  switch (c) {
    case "a":
      return { id: "viseme_a", amount: 1.0 };
    case "e":
      return { id: "viseme_e", amount: 0.95 };
    case "i":
    case "y":
      return { id: "viseme_i", amount: 0.85 };
    case "o":
      return { id: "viseme_o", amount: 1.0 };
    case "u":
    case "w":
      return { id: "viseme_u", amount: 0.9 };
    case "m":
    case "b":
    case "p":
      return { id: "viseme_m", amount: 0.95 };
    case "f":
    case "v":
      return { id: "viseme_fv", amount: 0.85 };
    default:
      break;
  }
  if (/[a-z]/.test(c)) {
    // Consonantes abiertas (t, d, s, l, r, n, k…): forma neutra entreabierta.
    return { id: "viseme_e", amount: CONSONANT_VISEME_AMOUNT };
  }
  const cp = c.codePointAt(0) ?? 0;
  if (cp > 0x024f) {
    // Escrituras no latinas: forma determinista por code point.
    const cycle: VisemeId[] = [
      "viseme_a",
      "viseme_e",
      "viseme_i",
      "viseme_o",
      "viseme_u",
    ];
    return {
      id: cycle[cp % cycle.length],
      amount: 0.55 + 0.15 * (((cp >> 4) % 3) / 2),
    };
  }
  return null;
}

/**
 * Visema activo en `elapsedMs` desde el inicio de la frase (visemas reales
 * deterministas basados en la línea de tiempo silábica existente). En pausas
 * y al terminar devuelve pesos vacíos (vuelve la boca base del gesto).
 */
export function speechVisemeAt(text: string, elapsedMs: number): SpeechViseme {
  const empty: SpeechViseme = { weights: {}, level: 0 };
  if (!text) return empty;
  const timeline = buildTimeline(text);
  const elapsed = Math.max(0, elapsedMs);
  if (elapsed >= timeline.totalMs) return empty;
  const current = timeline.steps.find(
    (step) => elapsed >= step.startMs && elapsed < step.endMs,
  );
  if (!current || !current.speech) return empty;
  const viseme = visemeForChar(current.char);
  if (!viseme) return empty;
  const globalEnv =
    Math.min(1, Math.max(0, elapsed) / ATTACK_MS) *
    Math.min(1, Math.max(0, timeline.totalMs - elapsed) / RELEASE_MS);
  const local =
    (elapsed - current.startMs) / Math.max(1, current.endMs - current.startMs);
  // Forma de arco por carácter: abre y cierra suavemente sin desaparecer.
  const arc = 0.35 + 0.65 * Math.sin(Math.PI * Math.min(1, Math.max(0, local)));
  const amount = Math.min(1, Math.max(0, viseme.amount * arc * globalEnv));
  if (amount <= 0.001) return empty;
  return { weights: { [viseme.id]: amount }, level: amount };
}
