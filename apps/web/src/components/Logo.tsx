/**
 * Marca de The World's Pet: patita multicolor (como en ejemplo.png),
 * construida porque cada huella la deja una persona distinta.
 */
export function Logo({ size = 46 }: { size?: number }) {
  return (
    <svg
      className="logo-mark"
      width={size}
      height={size}
      viewBox="0 0 64 64"
      role="img"
      aria-label="The World's Pet"
    >
      <circle cx="14" cy="26" r="7.5" fill="#ffb759" />
      <circle cx="25" cy="15" r="7.5" fill="#7ee0ff" />
      <circle cx="39" cy="15" r="7.5" fill="#ff8a80" />
      <circle cx="50" cy="26" r="7.5" fill="#8be09b" />
      <path
        d="M32 30c8.8 0 17 7.1 17 14.2 0 5-3.9 8.3-8.6 8.3-2.9 0-5.2-1.1-8.4-1.1s-5.5 1.1-8.4 1.1c-4.7 0-8.6-3.3-8.6-8.3C15 37.1 23.2 30 32 30Z"
        fill="#b39dff"
      />
    </svg>
  );
}
