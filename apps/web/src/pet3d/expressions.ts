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
}

export const CLAUDE_CREATURES: readonly ClaudeCreature[] = [
  // Pip V4 (art/mascot-design/pip-baby-v4): reconstrucción artística completa
  // de ejemplo.png (cabeza orgánica con mofletes, ojos con párpado carnoso,
  // hocico con nariz y boca abierta, orejas cóncavas, antena con orbe emisivo
  // y bufanda de punto con textura). Sin morph targets: la vida en el canvas
  // viene de respiración/rebote de raíz.
  { id: "pip-v4", label: "Pip V4", url: "/pet/pip-baby-v4.glb" },
  // Pip V3 (art/mascot-design/versiones-anteriores/pip-baby-v3): primera pasada medida sobre
  // ejemplo.png (proporciones y paleta extraídas por análisis de imagen).
  { id: "pip-v3", label: "Pip V3", url: "/pet/pip-baby-v3.glb" },
  { id: "pip-v2", label: "Pip V2", url: "/pet/pip-baby-v2.glb" },
  { id: "nimbo", label: "Nimbo", url: "/pet/claude/01_LITTLE_CLOUD.glb" },
  { id: "pip", label: "Pip", url: "/pet/claude/02_LITTLE_WONDER.glb" },
  { id: "lumi", label: "Lumi", url: "/pet/claude/03_SOFT_SPIRIT.glb" },
  { id: "mo", label: "Mo", url: "/pet/claude/04_TINY_BEING.glb" },
];

export const DEFAULT_CLAUDE_CREATURE_ID = "pip-v4";

export function creatureById(id: string): ClaudeCreature {
  return CLAUDE_CREATURES.find((c) => c.id === id) ?? CLAUDE_CREATURES[0];
}

/**
 * Pesos objetivo por morph target (mismos nombres en las cuatro criaturas:
 * boca `smile/open_happy/o/frown/wavy/tiny`, párpado superior
 * `sleepy/half/sad`, párpado inferior `smile/joy`, cuerpo `perk/droop`).
 * Un peso se aplica a toda malla que declare ese morph, así la boca y el
 * párpado inferior comparten `smile`/`joy` igual que en los renders.
 * `blink` no vive aquí: lo genera el temporizador de parpadeo del canvas.
 */
export const EXPRESSION_FOR_ACTION: Record<PetAction, Readonly<Record<string, number>>> = {
  idle: { smile: 0.25 },
  listening: { perk: 0.7, o: 0.6, smile: 0.15 },
  thinking: { half: 0.55, wavy: 0.7, droop: 0.25 },
  happy: { open_happy: 0.85, smile: 0.4, joy: 0.8, perk: 0.4 },
  learn: { open_happy: 1, smile: 0.4, joy: 0.9, perk: 0.8 },
  curious: { o: 0.75, perk: 0.6, smile: 0.2 },
  error: { frown: 0.8, sad: 0.7, droop: 0.7, tiny: 0.3 },
};
