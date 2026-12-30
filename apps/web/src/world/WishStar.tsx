interface WishStarProps {
  /** Etiqueta accesible (i18n). */
  label: string;
  onClick: () => void;
}

/**
 * Estrella de deseo del mundo (Sprint 1): una estrella lenta y pulsable que
 * solo vive en el ocaso y la noche (la visibilidad la gatea el CSS con
 * [data-phase]). Al pulsarla, Meli reacciona con curiosidad y suelta una
 * nota transitoria — un pequeño momento de descubrimiento gratuito.
 */
export function WishStar({ label, onClick }: WishStarProps) {
  return (
    <button
      type="button"
      className="wish-star"
      aria-label={label}
      title={label}
      onClick={onClick}
    >
      <svg
        className="wish-star-icon"
        viewBox="0 0 24 24"
        aria-hidden="true"
        focusable="false"
      >
        <path d="M12 1.6c.8 5.6 4.8 9.6 10.4 10.4-5.6.8-9.6 4.8-10.4 10.4C11.2 16.8 7.2 12.8 1.6 12 7.2 11.2 11.2 7.2 12 1.6Z" />
      </svg>
    </button>
  );
}
