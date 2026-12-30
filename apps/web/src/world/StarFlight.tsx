import { useEffect, useRef } from "react";

export interface FlightPoint {
  x: number;
  y: number;
}

interface StarFlightProps {
  from: FlightPoint;
  to: FlightPoint;
  durationMs?: number;
  onDone?: () => void;
}

const easeOutCubic = (t: number): number => 1 - (1 - t) ** 3;

/**
 * Vuelo del mensaje (Sprint 3, dirección de arte).
 *
 * Una estrellita sale del compositor y viaja hasta Meli por una curva
 * Bézier con cúspide: tus palabras son luz que llega hasta ella. Al
 * aterrizar coincide con el anillo de «pensando», así que la estrella
 * parece convertirse en el pensamiento de Meli. Puro rAF, sin librerías,
 * y se omite por completo con prefers-reduced-motion (decide el llamador).
 */
export function StarFlight({ from, to, durationMs = 700, onDone }: StarFlightProps) {
  const starRef = useRef<HTMLSpanElement>(null);
  const onDoneRef = useRef(onDone);
  onDoneRef.current = onDone;

  useEffect(() => {
    const el = starRef.current;
    if (!el) return;
    const start = performance.now();
    let raf = 0;

    // Punto de control de la Bézier: cúspide del arco sobre la recta
    // from→to, siempre por el lado superior de la pantalla.
    const dx = to.x - from.x;
    const dy = to.y - from.y;
    const len = Math.hypot(dx, dy) || 1;
    let nx = -dy / len;
    let ny = dx / len;
    if (ny > 0) {
      nx = -nx;
      ny = -ny;
    }
    const lift = Math.min(170, len * 0.35);
    const controlX = (from.x + to.x) / 2 + nx * lift;
    const controlY = (from.y + to.y) / 2 + ny * lift;

    const step = (now: number): void => {
      const t = Math.min(1, (now - start) / durationMs);
      const e = easeOutCubic(t);
      const inv = 1 - e;
      const x = inv * inv * from.x + 2 * inv * e * controlX + e * e * to.x;
      const y = inv * inv * from.y + 2 * inv * e * controlY + e * e * to.y;
      el.style.transform = `translate3d(${x.toFixed(1)}px, ${y.toFixed(1)}px, 0)`;
      if (t < 1) {
        raf = requestAnimationFrame(step);
      } else {
        onDoneRef.current?.();
      }
    };
    raf = requestAnimationFrame(step);
    return () => cancelAnimationFrame(raf);
  }, [from.x, from.y, to.x, to.y, durationMs]);

  return <span ref={starRef} className="star-flight" aria-hidden="true" />;
}
