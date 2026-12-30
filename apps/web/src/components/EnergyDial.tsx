/**
 * Dial de energía de Meli (Sprint 2, dirección de arte).
 *
 * Sustituye el «· 64%» (lenguaje de máquina) por un medidor en arco: la
 * mascota enseña su energía como un pequeño cielo que se llena. El color
 * cuenta la historia: cian pleno con energía alta, oro al ponerse tibia,
 * coral cuando está agotada. El valor exacto queda en el aria-label.
 */

interface EnergyDialProps {
  /** Energía 0..100 según el backend. */
  value: number;
  /** Texto completo para lectores de pantalla, p. ej. «Energía: 64%». */
  label: string;
}

const RADIUS = 8;
const ARC_LENGTH = Math.PI * RADIUS;

function dialColor(value: number): string {
  if (value > 60) return "#7ee0ff";
  if (value > 30) return "#ffd66b";
  return "#ff8a80";
}

export function EnergyDial({ value, label }: EnergyDialProps) {
  const clamped = Number.isFinite(value)
    ? Math.min(100, Math.max(0, value))
    : 0;
  const dashOffset = ARC_LENGTH * (1 - clamped / 100);
  return (
    <svg
      className="energy-dial"
      viewBox="0 0 20 12"
      role="img"
      aria-label={label}
      focusable="false"
    >
      <path
        d="M2 11a8 8 0 0 1 16 0"
        fill="none"
        stroke="rgb(255 255 255 / 0.22)"
        strokeWidth="2.6"
        strokeLinecap="round"
      />
      <path
        className="energy-dial-value"
        d="M2 11a8 8 0 0 1 16 0"
        fill="none"
        stroke={dialColor(clamped)}
        strokeWidth="2.6"
        strokeLinecap="round"
        strokeDasharray={ARC_LENGTH.toFixed(2)}
        strokeDashoffset={dashOffset.toFixed(2)}
      />
    </svg>
  );
}
