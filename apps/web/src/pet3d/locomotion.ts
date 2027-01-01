import { CLIPS, type LocomotionClipName } from "./performance.js";

/**
 * Dirección de animación para la locomoción de Meli (pura, testeable).
 *
 * Recibe la señal de `RoamController` (rumbo, velocidad, si está de pie o
 * girando) y decide qué clip del GLB reproducir: paso, trote o giro en el
 * sitio. El desplazamiento real lo hace la capa DOM; aquí solo se sincroniza
 * la animación y su velocidad.
 *
 * El reposo en casa es de pie (`resting`): reproduce el clip base de la
 * acción sin sustituirlo. Al llegar a casa se hace una breve pausa con
 * `stand_idle` antes de volver a `resting`; nunca se encadena una pose
 * sentada que no corresponde al clip base.
 */

export interface LocomotionSignal {
  /** De pie / caminando / girando / de pausa; false = en casa. */
  active: boolean;
  /**
   * Legado del antiguo arranque desde sentada; `RoamController` aún lo
   * escribe, pero el director ya no lo usa (el reposo es de pie).
   */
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
  | "resting"
  | "standing"
  | "walk"
  | "trot"
  | "turn_left"
  | "turn_right";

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

export const LOCOMOTION_WALK_THRESHOLD = 0.30;
/** Pausa de `stand_idle` al llegar a casa antes de volver al reposo de pie. */
export const ARRIVAL_SETTLE_SECONDS = 0.5;

export type GaitClipName = "walk_loop" | "trot_loop";

/**
 * Avance de zancada por segundo y por ancho de actor (factor compartido).
 * Medidos en V5.1 sobre el GLB: en `walk_loop` cada pata en apoyo recorre
 * ≈0,164 m por paso (dos pasos/s → 61,9 px/s con altura de referencia 415 px
 * y TARGET_HEIGHT 2,2); en `trot_loop` ≈0,151 m por paso (dos pasos/0,6 s →
 * 94,9 px/s). Así el timeScale 1 coincide con la velocidad real de la pata y
 * desaparece el patinaje.
 */
export const WALK_STRIDE_FACTOR = 0.129;
export const TROT_STRIDE_FACTOR = 0.198;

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
  if (!(fromDuration > 0)) return 0;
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
  // Zancada medida de walk_loop (2 pasos de ≈0,164 m en 1,0 s) ≈ 0,129 w/s.
  // El tope 2,5 cubre el umbral de trote (0,30 w/s) sin patinaje.
  return clamp(speed / (w * WALK_STRIDE_FACTOR), 0.7, 2.5);
}

export function trotTimeScale(speed: number, actorWidth: number): number {
  const w = Math.max(actorWidth, 80);
  // Zancada medida de trot_loop (2 pasos de ≈0,151 m en 0,6 s) ≈ 0,198 w/s.
  return clamp(speed / (w * TROT_STRIDE_FACTOR), 0.8, 3.0);
}

/** La raíz DOM hace el recorrido; aquí solo se decide el clip. */
export class LocomotionDirector {
  private phase: LocomotionPhase = "resting";
  private timer = 0;

  reset(): void {
    this.phase = "resting";
    this.timer = 0;
  }

  get currentPhase(): LocomotionPhase {
    return this.phase;
  }

  private restingPose(): LocomotionPose {
    return {
      phase: "resting",
      clip: null,
      overrideBase: false,
      yaw: 0,
      timeScale: 1,
    };
  }

  update(
    signal: LocomotionSignal | null | undefined,
    reducedMotion: boolean,
    dt: number,
  ): LocomotionPose {
    const step = clamp(Number.isFinite(dt) ? dt : 0, 0, 0.05);

    if (reducedMotion) {
      this.reset();
      return this.restingPose();
    }

    const active = Boolean(signal?.active);
    if (!active) {
      if (this.phase === "resting") return this.restingPose();
      if (this.phase !== "standing") {
        // Se acaba de llegar a casa: una pausa breve de pie y luego reposo.
        this.phase = "standing";
        this.timer = 0;
      }
      this.timer += step;
      if (this.timer >= ARRIVAL_SETTLE_SECONDS) {
        this.phase = "resting";
        this.timer = 0;
        return this.restingPose();
      }
      return {
        phase: "standing",
        clip: "stand_idle",
        overrideBase: true,
        yaw: 0,
        timeScale: 1,
      };
    }

    const yaw = wrapAngle(signal?.heading ?? 0);
    if (this.phase === "resting") {
      // Sale de casa de pie: directo a la marcha/stand, sin sentarse.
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

/** Cota de inclinación lateral al girar caminando (rad). */
export const GAIT_LEAN_MAX = 0.08;

/**
 * Inclinación objetivo del cuerpo al girar en marcha: proporcional a la
 * velocidad angular y solo con velocidad (parado el giro es un clip propio).
 */
export function leanTarget(yawRateRad: number, speedPx: number): number {
  if (speedPx <= 0) return 0;
  const speedFactor = clamp(speedPx / 120, 0, 1);
  const out = clamp(-yawRateRad * 0.09 * speedFactor, -GAIT_LEAN_MAX, GAIT_LEAN_MAX);
  return out === 0 ? 0 : out;
}

export interface StrideSyncResult {
  /** Escala temporal suavizada que se aplica al clip de marcha. */
  timeScale: number;
  /** Desfase acumulado (px) entre desplazamiento real y avance del clip. */
  driftPx: number;
}

/**
 * Suaviza el `timeScale` de la marcha para que los arranques/paradas no
 * cambien de velocidad de golpe y acota el desfase acumulado entre el
 * desplazamiento real y el avance del clip (evita patinado persistente).
 */
export class StrideSync {
  private smooth = 1;
  private drift = 0;
  private lastGait: GaitClipName | null = null;

  reset(): void {
    this.smooth = 1;
    this.drift = 0;
    this.lastGait = null;
  }

  update(
    dtRaw: number,
    speedPx: number,
    gait: GaitClipName,
    actorWidth: number,
  ): StrideSyncResult {
    const dt = clamp(Number.isFinite(dtRaw) ? dtRaw : 0, 0, 0.05);
    const speed = Math.max(0, Number.isFinite(speedPx) ? speedPx : 0);
    const actorW = Math.max(actorWidth, 80);
    const strideSpeed =
      (gait === "walk_loop" ? WALK_STRIDE_FACTOR : TROT_STRIDE_FACTOR) * actorW;
    const base =
      gait === "walk_loop"
        ? walkTimeScale(speed, actorWidth)
        : trotTimeScale(speed, actorWidth);
    if (this.lastGait !== gait) {
      // Al cambiar paso ↔ trote se parte de la escala ideal del clip nuevo
      // (no de la suavizada del anterior) para no generar desfase artificial.
      if (this.lastGait !== null) this.smooth = base;
      this.lastGait = gait;
      this.drift = 0;
    }
    // Suavizado exponencial (~120 ms) hacia la escala ideal de la zancada.
    const k = 1 - Math.exp(-dt / 0.12);
    this.smooth += (base - this.smooth) * k;
    // Desfase: distancia real movida menos la que representa el clip. Se
    // satura para que una velocidad por debajo del mínimo del clip no lo haga
    // crecer sin fin; el término de corrección lo drena al volver al rango.
    this.drift += (speed - this.smooth * strideSpeed) * dt;
    const driftCap = strideSpeed * 0.9;
    this.drift = clamp(this.drift, -driftCap, driftCap);
    let out = this.smooth;
    const maxDrift = strideSpeed * 0.2;
    if (Math.abs(this.drift) > maxDrift) {
      out += clamp(-this.drift / (strideSpeed * 0.5), -0.12, 0.12);
    }
    out = clamp(out, 0.7, 3.0);
    return { timeScale: out, driftPx: this.drift };
  }
}
