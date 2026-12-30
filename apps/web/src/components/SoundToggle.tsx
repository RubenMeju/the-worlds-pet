interface SoundToggleProps {
  enabled: boolean;
  /** Acción que dispara el botón (i18n): silenciar o activar. */
  title: string;
  /** Estado para lectores de pantalla. */
  stateLabel: string;
  onToggle: () => void;
}

/**
 * Interruptor del sonido del mundo (Sprint 4). Off por defecto; el primer
 * clic (un gesto) permite crear/retomar el AudioContext. Vive en la barra
 * de la cabecera con el tratamiento ghost de los demás botones.
 */
export function SoundToggle({ enabled, title, stateLabel, onToggle }: SoundToggleProps) {
  return (
    <button
      type="button"
      className="sound-toggle"
      aria-pressed={enabled}
      title={title}
      onClick={onToggle}
    >
      <svg viewBox="0 0 24 24" aria-hidden="true" focusable="false">
        <path d="M4 9.5v5h3.2L12 19V5L7.2 9.5H4Z" fill="currentColor" />
        {enabled ? (
          <path
            d="M15.5 8.6a5 5 0 0 1 0 6.8M18 6.2a8.4 8.4 0 0 1 0 11.6"
            fill="none"
            stroke="currentColor"
            strokeWidth="1.8"
            strokeLinecap="round"
          />
        ) : (
          <path
            d="M15.5 9.5l5 5m0-5l-5 5"
            fill="none"
            stroke="currentColor"
            strokeWidth="1.8"
            strokeLinecap="round"
          />
        )}
      </svg>
      <span className="sr-only">{stateLabel}</span>
    </button>
  );
}
