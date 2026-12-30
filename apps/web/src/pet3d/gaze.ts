import type { PersonalityBands } from "./expressions.js";

/**
 * Mirada con sacudidas (saccades) y fijaciones, pura y determinista.
 * Coordenadas normalizadas -1..1: x+ = derecha de pantalla (+X del
 * personaje, morph gaze_left), y+ = arriba (morph gaze_up). El puntero del
 * ratón se pasa también normalizado (-1..1, y- arriba).
 */

export type GazeMode = "idle" | "listening" | "speaking" | "fixed";

export interface GazeTarget {
  x: number;
  y: number;
}

const clamp = (v: number, min: number, max: number): number =>
  Math.min(max, Math.max(min, v));

export class GazeSystem {
  private x = 0;
  private y = 0;
  private targetX = 0;
  private targetY = 0;
  private nextFixationAt = 0;
  private started = false;

  constructor(private readonly rng: () => number = Math.random) {}

  reset(): void {
    this.x = 0;
    this.y = 0;
    this.targetX = 0;
    this.targetY = 0;
    this.started = false;
    this.nextFixationAt = 0;
  }

  /**
   * @param dt segundos
   * @param nowMs reloj monótono en ms
   * @param mode idle (saccades libres), listening/speaking (contacto visual
   *   con el usuario/puntero) o fixed (la mirada vive en el gesto: 0).
   */
  update(
    dt: number,
    nowMs: number,
    mode: GazeMode,
    pointer: GazeTarget,
    personality: PersonalityBands = {},
  ): GazeTarget {
    const safeDt = clamp(dt, 0, 0.05);
    if (!this.started) {
      this.started = true;
      this.nextFixationAt = nowMs + 350;
    }
    if (mode === "fixed") {
      this.targetX = 0;
      this.targetY = 0;
    } else if (mode === "listening" || mode === "speaking") {
      const follow = mode === "listening" ? 0.72 : 0.38;
      // Contacto visual con el usuario (puntero/cámara) con pequeñas
      // correcciones de fijación; sociabilidad modula cuánto sigue al cursor.
      const sociability = personality.sociability === "high" ? 0.85 : personality.sociability === "low" ? 0.55 : follow;
      this.targetX = clamp(pointer.x * sociability, -0.85, 0.85);
      this.targetY = clamp(-pointer.y * sociability * 0.8, -0.7, 0.7);
      if (nowMs >= this.nextFixationAt) {
        const jitterX = (this.rng() - 0.5) * 0.18;
        const jitterY = (this.rng() - 0.5) * 0.12;
        this.targetX = clamp(this.targetX + jitterX, -0.9, 0.9);
        this.targetY = clamp(this.targetY + jitterY, -0.75, 0.75);
        this.nextFixationAt = nowMs + 1100 + this.rng() * 1600;
      }
    } else {
      // idle: alterna fijaciones rápidas (saccades) entre el usuario, el
      // orbe y puntos del entorno; nunca barrido sinusoidal continuo.
      if (nowMs >= this.nextFixationAt) {
        const curiosity = personality.curiosity === "high" ? 0.5 : personality.curiosity === "low" ? 0.85 : 0.68;
        const followPointer = this.rng() < curiosity;
        if (followPointer) {
          this.targetX = clamp(pointer.x * 0.62, -0.7, 0.7);
          this.targetY = clamp(-pointer.y * 0.5, -0.55, 0.55);
        } else {
          const points: GazeTarget[] = [
            { x: 0.55, y: 0.12 },
            { x: -0.55, y: 0.1 },
            { x: 0.35, y: 0.4 },
            { x: -0.35, y: 0.34 },
            { x: 0.2, y: -0.25 },
            { x: -0.25, y: -0.2 },
            { x: 0, y: 0.15 },
          ];
          const pick = points[Math.floor(this.rng() * points.length) % points.length];
          this.targetX = pick.x;
          this.targetY = pick.y;
        }
        const dwell = 720 + this.rng() * 1500;
        this.nextFixationAt = nowMs + dwell;
      }
    }
    // Transición de sacudida (~90–120 ms) con asentamiento exponencial.
    const k = 1 - Math.exp(-safeDt * (mode === "idle" ? 16 : 12));
    this.x += (this.targetX - this.x) * k;
    this.y += (this.targetY - this.y) * k;
    return { x: this.x, y: this.y };
  }
}
