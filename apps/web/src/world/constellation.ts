/**
 * Geometría del cielo colectivo (Sprint 5, dirección de arte).
 *
 * La posición de cada estrella se deriva de un hash determinista del UUID
 * del concepto: el cielo de Meli es IDÉNTICO para todas las personas del
 * mundo — tú y alguien en otro continente miráis las mismas estrellas en
 * los mismos sitios. El brillo cuenta la confianza; el parpadeo, también,
 * varía por estrella para que el cielo no lata al unísono.
 *
 * Puro y testeable: nada de DOM ni red.
 */

/** FNV-1a de 32 bits, determinista entre sesiones y dispositivos. */
export function hashId(id: string): number {
  let h = 0x811c9dc5;
  for (let i = 0; i < id.length; i++) {
    h ^= id.charCodeAt(i);
    h = Math.imul(h, 0x01000193);
  }
  return h >>> 0;
}

export interface StarPosition {
  /** Porcentaje horizontal (3–97). */
  x: number;
  /** Porcentaje vertical, franja de cielo abierto (14–60). */
  y: number;
}

export function starPosition(id: string): StarPosition {
  const h = hashId(id);
  const x = 3 + ((h % 9400) / 9400) * 94;
  const y = 14 + (((h >>> 10) % 4600) / 4600) * 46;
  return { x, y };
}

/** Tamaño por confianza 0..1 → 0.75..1.5. */
export function starScale(confidence: number): number {
  const c = Number.isFinite(confidence)
    ? Math.min(1, Math.max(0, confidence))
    : 0.5;
  return 0.75 + c * 0.75;
}

/** Ritmo de parpadeo propio de cada estrella (2.6–6.2 s). */
export function starTwinkleMs(id: string): number {
  return 2600 + (hashId(id) % 3600);
}
