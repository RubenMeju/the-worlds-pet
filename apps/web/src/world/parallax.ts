import { useEffect } from "react";

/**
 * Paralaje de puntero para el mundo de fondo (Sprint 1, dirección de arte).
 *
 * Escribe dos custom properties en <html> (--par-x / --par-y, en px) que las
 * capas del mundo consumen dentro de sus transforms y keyframes con un
 * multiplicador por profundidad: las colinas se mueven más que las estrellas,
 * la Tierra más que la nebulosa. Así el mundo gana profundidad sin pelearse
 * con las animaciones existentes (las vars se resuelven dentro de los
 * keyframes) y sin JS por frame cuando el puntero está quieto.
 *
 * Complementa el parallax de cámara que ya hace el canvas 3D. Se desactiva
 * con puntero grueso (táctil) o prefers-reduced-motion.
 */

export const PARALLAX_MAX_X_PX = 10;
export const PARALLAX_MAX_Y_PX = 6;

const SETTLE_EPSILON_PX = 0.05;
const EASE = 0.055;

/** ¿El entorno puede disfrutar del paralaje? (puntero fino y sin reduced-motion) */
export function parallaxEnabled(targetWindow: Window): boolean {
  return (
    targetWindow.matchMedia("(pointer: fine)").matches &&
    !targetWindow.matchMedia("(prefers-reduced-motion: reduce)").matches
  );
}

/** Offset objetivo (px) a partir de la posición del puntero y del viewport. */
export function pointerToOffset(
  clientX: number,
  clientY: number,
  width: number,
  height: number,
): { x: number; y: number } {
  const nx = width > 0 ? (clientX / width) * 2 - 1 : 0;
  const ny = height > 0 ? (clientY / height) * 2 - 1 : 0;
  return { x: nx * PARALLAX_MAX_X_PX, y: ny * PARALLAX_MAX_Y_PX };
}

/** Activa el paralaje del mundo para toda la app (montarlo una sola vez). */
export function usePointerParallax(): void {
  useEffect(() => {
    if (typeof window === "undefined" || !parallaxEnabled(window)) return;
    const root = document.documentElement;
    let targetX = 0;
    let targetY = 0;
    let currentX = 0;
    let currentY = 0;
    let rafId: number | null = null;

    const step = (): void => {
      rafId = null;
      if (document.hidden) return;
      currentX += (targetX - currentX) * EASE;
      currentY += (targetY - currentY) * EASE;
      root.style.setProperty("--par-x", `${currentX.toFixed(2)}px`);
      root.style.setProperty("--par-y", `${currentY.toFixed(2)}px`);
      if (
        Math.abs(targetX - currentX) > SETTLE_EPSILON_PX ||
        Math.abs(targetY - currentY) > SETTLE_EPSILON_PX
      ) {
        rafId = requestAnimationFrame(step);
      }
    };

    const onPointerMove = (event: PointerEvent): void => {
      const next = pointerToOffset(
        event.clientX,
        event.clientY,
        window.innerWidth,
        window.innerHeight,
      );
      targetX = next.x;
      targetY = next.y;
      if (rafId == null) rafId = requestAnimationFrame(step);
    };

    window.addEventListener("pointermove", onPointerMove, { passive: true });
    return () => {
      window.removeEventListener("pointermove", onPointerMove);
      if (rafId != null) cancelAnimationFrame(rafId);
      root.style.removeProperty("--par-x");
      root.style.removeProperty("--par-y");
    };
  }, []);
}
