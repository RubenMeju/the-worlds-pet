/**
 * Iconos de los cuidados de Meli (Sprint 2, dirección de arte).
 *
 * Dibujados en el lenguaje redondeado del mundo — colores de la paleta,
 * formas chunky y trazos suaves— para sustituir los emoji del sistema,
 * que rompían el estilo pintado a mano de la escena.
 */

export function AppleIcon() {
  return (
    <svg viewBox="0 0 24 24" aria-hidden="true" focusable="false">
      <path
        d="M12 7.5c-1.2-1.8-3.9-2.2-5.6-.6-2.2 2-2 5.7.4 8.4 1.4 1.6 3.2 2.8 4.8 2.8.2 0 .3 0 .4-.1.2 0 .3.1.5.1 1.6 0 3.4-1.2 4.8-2.8 2.4-2.7 2.6-6.4.4-8.4-1.7-1.6-4.4-1.2-5.7.6Z"
        fill="#ffb4ab"
        stroke="#ff8a80"
        strokeWidth="1.4"
        strokeLinejoin="round"
      />
      <path
        d="M12 7c0-1.6.8-2.9 2.3-3.6"
        fill="none"
        stroke="#8fd98f"
        strokeWidth="1.8"
        strokeLinecap="round"
      />
      <path d="M14.7 4.6c1.9-1 3.8-.3 4.3 1.4-1.7.8-3.6.2-4.3-1.4Z" fill="#ffd49a" />
      <ellipse cx="9.4" cy="11.6" rx="1.5" ry="2.3" fill="#ffe0db" opacity="0.85" />
    </svg>
  );
}

export function CaresIcon() {
  return (
    <svg viewBox="0 0 24 24" aria-hidden="true" focusable="false">
      <path
        d="M12 20.3C10.9 19.5 4 14.9 3 10.7 2.3 7.8 4.3 5 7.2 5c1.9 0 3.7 1.1 4.8 2.9C13.1 6.1 14.9 5 16.8 5c2.9 0 4.9 2.8 4.2 5.7-1 4.2-7.9 8.8-9 9.6Z"
        fill="#ffd0c4"
        stroke="#ffb759"
        strokeWidth="1.4"
        strokeLinejoin="round"
      />
      <path
        d="M7 8.4c.6-1 1.6-1.6 2.7-1.7"
        fill="none"
        stroke="#ffffff"
        strokeWidth="1.6"
        strokeLinecap="round"
        opacity="0.8"
      />
    </svg>
  );
}

export function PlayIcon() {
  return (
    <svg viewBox="0 0 24 24" aria-hidden="true" focusable="false">
      <circle cx="12" cy="12" r="8.2" fill="#a8e2ff" stroke="#3d8bff" strokeWidth="1.4" />
      <path
        d="M4.7 8.9c4.7 2.3 10 2.3 14.6 0M4.7 15.1c4.7-2.3 10-2.3 14.6 0"
        fill="none"
        stroke="#3d8bff"
        strokeWidth="1.3"
        strokeLinecap="round"
        opacity="0.6"
      />
      <path
        d="M12 3.8c-2.4 2.7-2.4 13.7 0 16.4"
        fill="none"
        stroke="#3d8bff"
        strokeWidth="1.3"
        strokeLinecap="round"
        opacity="0.6"
      />
      <circle cx="9.1" cy="9.3" r="1.4" fill="#ffffff" opacity="0.8" />
    </svg>
  );
}

/** Luna creciente de la píldora de descanso: blanca sobre el círculo azul. */
export function CrescentMoonIcon() {
  return (
    <svg viewBox="0 0 24 24" aria-hidden="true" focusable="false">
      <path
        d="M15.9 4.6a7.4 7.4 0 1 0 3.7 12.7A8.5 8.5 0 0 1 15.9 4.6Z"
        fill="#ffffff"
      />
    </svg>
  );
}

/** Corazón rosa de la píldora de descanso (dibujado, no emoji). */
export function SleepHeartIcon() {
  return (
    <svg viewBox="0 0 24 24" aria-hidden="true" focusable="false">
      <path
        d="M12 20.2C10.9 19.4 4 14.9 3 10.8 2.3 7.9 4.3 5.1 7.2 5.1c1.9 0 3.7 1.1 4.8 2.9 1.1-1.8 2.9-2.9 4.8-2.9 2.9 0 4.9 2.8 4.2 5.7-1 4.1-7.9 8.6-9 9.4Z"
        fill="#ff9fc8"
      />
      <path
        d="M7.4 8.2c.5-.9 1.3-1.4 2.3-1.5"
        fill="none"
        stroke="#ffe3f0"
        strokeWidth="1.4"
        strokeLinecap="round"
        opacity="0.85"
      />
    </svg>
  );
}
