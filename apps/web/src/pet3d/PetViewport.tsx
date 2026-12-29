export type PetAction =
  | "idle"
  | "listening"
  | "thinking"
  | "happy"
  | "learn"
  | "curious"
  | "error";

export interface PetViewportProps {
  name: string;
  mood: string;
  energy: number;
  action: PetAction;
  placeholderNote: string;
}

/**
 * Punto de montaje de la representación visual de la mascota (§11).
 * Fase 2: placeholder CSS expresivo por props. La acción la deriva
 * `App` del resultado real de la interacción; este componente solo
 * pinta (la escena 3D de la Fase 3 sustituirá el interior, no el contrato).
 */
export function PetViewport({
  name,
  mood,
  energy,
  action,
  placeholderNote,
}: PetViewportProps) {
  return (
    <section className="pet-stage" aria-label={name} data-action={action}>
      <div className="pet-body" aria-hidden="true">
        <span className="pet-eye" />
        <span className="pet-eye" />
        <span className="pet-cheek pet-cheek-left" />
        <span className="pet-cheek pet-cheek-right" />
        <span className="pet-mouth" />
      </div>
      <p className="pet-name">{name}</p>
      <p className="pet-note">{placeholderNote}</p>
      <p className="pet-state">
        {mood} · {energy}%
      </p>
    </section>
  );
}
