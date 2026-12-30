import { useEffect, useState } from "react";
import { createPortal } from "react-dom";
import { listConstellation } from "../api/client.js";
import type { ConstellationStar } from "../api/types.js";
import { starPosition, starScale, starTwinkleMs } from "./constellation.js";

interface ConstellationLayerProps {
  apiUrl: string;
  /** Idioma de la interfaz: cada término, en la lengua del visitante. */
  lang: string;
  /** Etiqueta accesible del cielo. */
  label: string;
  /** Estrellas enfocables por teclado (las más recientes). */
  focusableCount?: number;
}

/**
 * Constelación de memoria (Sprint 5): cada concepto accepted por la
 * comunidad es una estrella en el cielo de TODAS las personas. La posición
 * es determinista por UUID (cielo idéntico para el mundo entero), el
 * brillo va con la confianza y el término se muestra en tu idioma.
 *
 * La capa vive entre el mundo y el cristal de la interfaz: los paneles la
 * desenfocan como un cielo real tras una ventana. Solo las ~12 estrellas
 * más recientes entran en el orden de tabulación; el resto es decoración
 * clicable. Si la petición falla, simplemente es noche: nada rompe.
 */
export function ConstellationLayer({
  apiUrl,
  lang,
  label,
  focusableCount = 12,
}: ConstellationLayerProps) {
  const [stars, setStars] = useState<ConstellationStar[] | null>(null);
  const [openId, setOpenId] = useState<string | null>(null);

  useEffect(() => {
    let cancelled = false;
    setStars(null);
    listConstellation(apiUrl, lang)
      .then((response) => {
        if (!cancelled) setStars(response.stars);
      })
      .catch(() => {
        // El cielo es un regalo, no una promesa: ante fallo, noche normal.
      });
    return () => {
      cancelled = true;
    };
  }, [apiUrl, lang]);

  useEffect(() => {
    if (openId == null) return;
    const onKey = (event: KeyboardEvent): void => {
      if (event.key === "Escape") setOpenId(null);
    };
    window.addEventListener("keydown", onKey);
    return () => window.removeEventListener("keydown", onKey);
  }, [openId]);

  if (!stars || stars.length === 0) return null;
  const open = stars.find((star) => star.id === openId) ?? null;
  // El tooltip viaja por portal a <body>: la capa vive BAJO el cristal de
  // los paneles (así las estrellas se desenfocan tras ellos) y el tooltip
  // tiene que leerse por encima de todo.
  const tip = open ? (
    <div
      className="constellation-tip"
      role="status"
      style={{
        left: `min(max(${starPosition(open.id).x}%, 10rem), calc(100vw - 10rem))`,
        top: `${starPosition(open.id).y}%`,
      }}
    >
      <strong className="constellation-term">{open.term}</strong>
      {open.description && (
        <span className="constellation-desc">{open.description}</span>
      )}
    </div>
  ) : null;

  return (
    <div className="constellation-layer" role="group" aria-label={label}>
      {stars.map((star, index) => {
        const pos = starPosition(star.id);
        const interactive = index < focusableCount;
        const style = {
          left: `${pos.x}%`,
          top: `${pos.y}%`,
          ["--tw" as string]: `${starTwinkleMs(star.id)}ms`,
          ["--s" as string]: starScale(star.confidence),
        };
        const toggle = (): void =>
          setOpenId((current) => (current === star.id ? null : star.id));
        return interactive ? (
          <button
            key={star.id}
            type="button"
            className="constellation-star"
            style={style}
            aria-label={star.term}
            title={star.term}
            aria-expanded={openId === star.id}
            onClick={toggle}
          >
            <i aria-hidden="true" />
          </button>
        ) : (
          <span
            key={star.id}
            className="constellation-star"
            style={style}
            title={star.term}
            onClick={toggle}
          >
            <i aria-hidden="true" />
          </span>
        );
      })}
      {tip && typeof document !== "undefined"
        ? createPortal(tip, document.body)
        : tip}
    </div>
  );
}
