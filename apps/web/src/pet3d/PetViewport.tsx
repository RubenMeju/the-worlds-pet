export interface PetViewportProps {
  name: string;
  mood: string;
  energy: number;
  placeholderNote: string;
}

/**
 * Punto de montaje de la representación visual de la mascota (§11).
 * Fase 1: placeholder mínimo (formas CSS). La escena 3D real (Three.js /
 * React Three Fiber) se integra aquí en la Fase 3, sin tocar el estado
 * interno ni la lógica del juego: solo cambian los props que recibe.
 */
export function PetViewport({ name, mood, energy, placeholderNote }: PetViewportProps) {
  return (
    <section className="pet-stage" aria-label={name}>
      <div className="pet-body" aria-hidden="true">
        <span className="pet-eye" />
        <span className="pet-eye" />
      </div>
      <p className="pet-name">{name}</p>
      <p className="pet-note">{placeholderNote}</p>
      <p className="pet-state">
        {mood} · {energy}%
      </p>
    </section>
  );
}
