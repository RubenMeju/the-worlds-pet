import { CLIPS, type LocomotionClipName } from "./performance.js";

/**
 * Dirección de animación para la locomoción de Meli (pura, testeable).
 *
 * Recibe la señal de `RoamController` (rumbo, velocidad, si está de pie o
 * girando) y decide qué clip del GLB reproducir: levantarse, caminar, trotar,
 * girar en el sitio, esperar de pie o sentarse. El desplazamiento real lo
 * hace la capa DOM; aquí solo se sincroniza la animación y su velocidad.
 */

export interface LocomotionSignal {
  /** De pie / caminando / girando / de pausa; false = sentada en casa. */
  active: boolean;
  /** Durante el arranque desde sentada (`sit_to_stand`). */
  standingUp: boolean;
  /** Rumbo del modelo en radianes (0 = mira a cámara). */
  heading: number;
  /** Velocidad de traslación en pantalla (px/s). */
  speed: number;
  /** Velocidad real en pantalla (px/s; X derecha, Y abajo) para secundaria. */
  vx?: number;
  vy?: number;
  /** Girando en el sitio (sin traslación). */
  turning: boolean;
  turnDir: -1 | 0 | 1;
  actorWidth: number;
  actorHeight: number;
}

export interface LocomotionRef {
  current: LocomotionSignal;
}

export const ZERO_LOCOMOTION: LocomotionSignal = {
  active: false,
  standingUp: false,
  heading: 0,
  speed: 0,
  vx: 0,
  vy: 0,
  turning: false,
  turnDir: 0,
  actorWidth: 480,
  actorHeight: 415,
};

export type LocomotionPhase =
  | "sitting"
  | "standing_up"
  | "standing"
  | "walk"
  | "trot"
  | "turn_left"
  | "turn_right"
  | "sitting_down";

export interface LocomotionPose {
  phase: LocomotionPhase;
  clip: LocomotionClipName | null;
  /** El clip de locomoción sustituye al clip base de la acción actual. */
  overrideBase: boolean;
  /** Orientación del modelo (rad). */
  yaw: number;
  /** Escala temporal del clip de marcha para sincronizar zancada/velocidad. */
  timeScale: number;
}

export const LOCOMOTION_WALK_THRESHOLD = 0.42;

export type GaitClipName = "walk_loop" | "trot_loop";

export function isGaitClip(name: string | null | undefined): name is GaitClipName {
  return name === "walk_loop" || name === "trot_loop";
}

/** Tiempo del clip destino para conservar la fase normalizada de los pasos. */
export function phaseMatchedTime(
  fromClip: GaitClipName,
  fromTime: number,
  toClip: GaitClipName,
): number {
  const fromDuration = CLIPS[fromClip].durationMs / 1000;
  const toDuration = CLIPS[toClip].durationMs / 1000;
  if (!(fromDuration > 0) || !(toDuration > 0)) return 0;
  const wrapped = ((fromTime % fromDuration) + fromDuration) % fromDuration;
  const phase = wrapped / fromDuration;
  return phase * toDuration;
}

function clamp(value: number, min: number, max: number): number {
  return Math.min(max, Math.max(min, value));
}

function wrapAngle(angle: number): number {
  let a = angle % (Math.PI * 2);
  if (a > Math.PI) a -= Math.PI * 2;
  if (a < -Math.PI) a += Math.PI * 2;
  return a;
}

export function walkTimeScale(speed: number, actorWidth: number): number {
  const w = Math.max(actorWidth, 80);
  // Zancada del clip walk_loop (2 pasos de 0,22 unidades de modelo) ≈ 0,255 w/s.
  return clamp(speed / (w * 0.255), 0.7, 1.6);
}

export function trotTimeScale(speed: number, actorWidth: number): number {
  const w = Math.max(actorWidth, 80);
  // Zancada del clip trot_loop (0,60 s, 2 pasos de 0,27 unidades) ≈ 0,52 w/s.
  return clamp(speed / (w * 0.52), 0.8, 1.7);
}

export class LocomotionDirector {
  private phase: LocomotionPhase = "sitting";
  private timer = 0;

  reset(): void {
    this.phase = "sitting";
    this.timer = 0;
  }

  get currentPhase(): LocomotionPhase {
    return this.phase;
  }

  update(
    signal: LocomotionSignal | null | undefined,
    reducedMotion: boolean,
    dt: number,
  ): LocomotionPose {
    const step = clamp(Number.isFinite(dt) ? dt : 0, 0, 0.05);

    if (reducedMotion) {
      this.reset();
      return {
        phase: "sitting",
        clip: null,
        overrideBase: false,
        yaw: 0,
        timeScale: 1,
      };
    }

    const active = Boolean(signal?.active);
    if (!active) {
      if (this.phase === "sitting" || this.phase === "sitting_down") {
        if (this.phase === "sitting") {
          return {
            phase: "sitting",
            clip: null,
            overrideBase: false,
            yaw: 0,
            timeScale: 1,
          };
        }
      }
      if (this.phase !== "sitting_down") {
        this.phase = "sitting_down";
        this.timer = 0;
      }
      this.timer += step;
      const downDuration = CLIPS.stand_to_sit.durationMs / 1000;
      if (this.timer >= downDuration) {
        this.phase = "sitting";
        this.timer = 0;
        return {
          phase: "sitting",
          clip: null,
          overrideBase: false,
          yaw: 0,
          timeScale: 1,
        };
      }
      return {
        phase: "sitting_down",
        clip: "stand_to_sit",
        overrideBase: true,
        yaw: 0,
        timeScale: 1,
      };
    }

    const yaw = wrapAngle(signal?.heading ?? 0);

    if (this.phase === "sitting" || this.phase === "sitting_down") {
      this.phase = "standing_up";
      this.timer = 0;
    }

    if (this.phase === "standing_up") {
      this.timer += step;
      const upDuration = CLIPS.sit_to_stand.durationMs / 1000;
      if (this.timer < upDuration || signal?.standingUp) {
        return {
          phase: "standing_up",
          clip: "sit_to_stand",
          overrideBase: true,
          yaw,
          timeScale: 1,
        };
      }
      this.phase = "standing";
      this.timer = 0;
    }

    const speed = Math.max(0, signal?.speed ?? 0);
    const actorWidth =
      Number.isFinite(signal?.actorWidth) && (signal?.actorWidth ?? 0) > 80
        ? (signal!.actorWidth as number)
        : 480;

    if (speed < 12 && signal?.turning) {
      const turningRight = (signal.turnDir ?? 1) >= 0;
      this.phase = turningRight ? "turn_right" : "turn_left";
      return {
        phase: this.phase,
        clip: turningRight ? "turn_right" : "turn_left",
        overrideBase: true,
        yaw,
        timeScale: 1,
      };
    }

    if (speed >= 14) {
      if (speed >= actorWidth * LOCOMOTION_WALK_THRESHOLD) {
        this.phase = "trot";
        return {
          phase: "trot",
          clip: "trot_loop",
          overrideBase: true,
          yaw,
          timeScale: trotTimeScale(speed, actorWidth),
        };
      }
      this.phase = "walk";
      return {
        phase: "walk",
        clip: "walk_loop",
        overrideBase: true,
        yaw,
        timeScale: walkTimeScale(speed, actorWidth),
      };
    }

    this.phase = "standing";
    return {
      phase: "standing",
      clip: "stand_idle",
      overrideBase: true,
      yaw,
      timeScale: 1,
    };
  }
}
