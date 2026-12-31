/**
 * Acciones visibles de Meli (`PetAction`): la IA elige resultados y el
 * director los mapea a uno de estos estados deterministas. Fuente única del
 * union type y de la lista que usa el selector de depuración.
 */
export const PET_ACTIONS = [
  "idle",
  "listening",
  "thinking",
  "speaking",
  "happy",
  "learn",
  "curious",
  "confused",
  "eat",
  "play",
  "affection",
  "sleep",
  "error",
] as const;

export type PetAction = (typeof PET_ACTIONS)[number];
