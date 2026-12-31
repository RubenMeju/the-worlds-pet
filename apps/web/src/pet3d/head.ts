import type { PersonalityBands } from "./expressions.js";

/**
 * Controlador de cuello/cabeza (capa aditiva pura y determinista).
 *
 * Los ojos van por delante (`GazeSystem` + morphs `gaze_*`); la cabeza sigue
 * el objetivo con un muelle críticamente amortiguado, límites anatómicos por
 * eje y velocidad angular acotada. El giro se reparte en chest → neck → head
 * para que nunca parezca que el cráneo rota sobre un eje metido en la cara.
 *
 * Ángulos en grados respecto a la pose base del clip:
 *  - yaw +  = mira a la derecha de pantalla (+X del personaje)
 *  - pitch + = mira hacia arriba
 *  - roll + = ladea la coronilla hacia la derecha de pantalla (+X)
 */

export type HeadMode = "idle" | "listening" | "speaking" | "thinking" | "fixed";

export interface HeadInput {
  mode: HeadMode;
  /** Mirada normalizada (-1..1), x+ derecha, y+ arriba (salida de GazeSystem). */
  gaze: { x: number; y: number };
  personality?: PersonalityBands;
  /** Segundos del frame (se acota internamente). */
  dt: number;
  /** Reloj en segundos para la oscilación leve de reposo. */
  time: number;
}

export interface HeadAngles {
  yaw: number;
  pitch: number;
  roll: number;
}

export interface HeadBoneDeltas {
  chest: { rx: number; ry: number; rz: number };
  neck: { rx: number; ry: number; rz: number };
  head: { rx: number; ry: number; rz: number };
}

/** Límites anatómicos de la capa aditiva (la pose base del clip ya aporta lo suyo). */
export const HEAD_LIMITS = {
  maxYaw: 20,
  maxPitchUp: 10,
  maxPitchDown: 8,
  maxRoll: 6,
  maxYawRate: 85,
  maxPitchRate: 60,
  maxRollRate: 50,
} as const;

/** Reparto del giro entre pecho, cuello y cabeza (suman 1 por eje). */
export const HEAD_WEIGHTS = {
  yaw: { chest: 0.15, neck: 0.35, head: 0.5 },
  pitch: { chest: 0.1, neck: 0.35, head: 0.55 },
  roll: { chest: 0.1, neck: 0.25, head: 0.65 },
} as const;

const clamp = (v: number, min: number, max: number): number =>
  Math.min(max, Math.max(min, v));

function springStep(
  value: number,
  velocity: number,
  target: number,
  stiffness: number,
  damping: number,
  dt: number,
  maxRate: number,
  minValue: number,
  maxValue: number,
): [number, number] {
  const total = clamp(dt, 0, 0.1);
  const steps = Math.max(1, Math.ceil(total / 0.012));
  const h = total / steps;
  let v = value;
  let vel = velocity;
  for (let i = 0; i < steps; i++) {
    const accel = (target - v) * stiffness - vel * damping;
    vel = clamp(vel + accel * h, -maxRate, maxRate);
    v += vel * h;
  }
  if (v < minValue) {
    v = minValue;
    vel = Math.max(0, vel);
  } else if (v > maxValue) {
    v = maxValue;
    vel = Math.min(0, vel);
  }
  if (!Number.isFinite(v) || !Number.isFinite(vel)) return [0, 0];
  return [v, vel];
}

export class HeadController {
  private yaw = 0;
  private pitch = 0;
  private roll = 0;
  private velYaw = 0;
  private velPitch = 0;
  private velRoll = 0;

  reset(): void {
    this.yaw = 0;
    this.pitch = 0;
    this.roll = 0;
    this.velYaw = 0;
    this.velPitch = 0;
    this.velRoll = 0;
  }

  update(input: HeadInput): HeadAngles {
    const p = input.personality ?? {};
    const dt = clamp(input.dt, 0, 0.1);
    let targetYaw = 0;
    let targetPitch = 0;
    let targetRoll = 0;
    if (input.mode === "thinking") {
      // Pose de pensar reconocible: cabeza ladeada y elevada, con un vaivén
      // lento (no es una estatua ni el reposo habitual).
      targetYaw = -6 + Math.sin(input.time * 0.9) * 2.2;
      targetPitch = 7 + Math.sin(input.time * 1.4) * 1.4;
      targetRoll = -5 + Math.sin(input.time * 1.1 + 0.6) * 1.8;
    } else if (input.mode !== "fixed") {
      const sociability = p.sociability === "high" ? 1.12 : p.sociability === "low" ? 0.8 : 1;
      const curiosity = p.curiosity === "high" ? 1.2 : p.curiosity === "low" ? 0.8 : 1;
      const follow = input.mode === "listening" ? 1 : input.mode === "idle" ? 0.9 : 0.62;
      const gx = clamp(input.gaze.x, -1, 1);
      const gy = clamp(input.gaze.y, -1, 1);
      targetYaw = gx * HEAD_LIMITS.maxYaw * follow * sociability;
      targetPitch =
        gy >= 0
          ? gy * HEAD_LIMITS.maxPitchUp * 0.85 * follow
          : gy * HEAD_LIMITS.maxPitchDown * 0.85 * follow;
      // La cabeza acompaña el giro con un ladeo muy leve; en idle añade un
      // balanceo casi imperceptible para que no sea una estatua.
      const idleRoll = input.mode === "idle" ? Math.sin(input.time * 0.55) * 0.45 : 0;
      targetRoll =
        targetYaw * 0.16 * curiosity +
        idleRoll +
        (input.mode === "speaking" ? Math.sin(input.time * 1.9) * 0.35 : 0);
    }
    targetYaw = clamp(targetYaw, -HEAD_LIMITS.maxYaw, HEAD_LIMITS.maxYaw);
    targetPitch = clamp(targetPitch, -HEAD_LIMITS.maxPitchDown, HEAD_LIMITS.maxPitchUp);
    targetRoll = clamp(targetRoll, -HEAD_LIMITS.maxRoll, HEAD_LIMITS.maxRoll);

    // Muelle críticamente amortiguado (~0,15 s de asentamiento).
    const stiffness = 70;
    const damping = 15.5;
    [this.yaw, this.velYaw] = springStep(
      this.yaw,
      this.velYaw,
      targetYaw,
      stiffness,
      damping,
      dt,
      HEAD_LIMITS.maxYawRate,
      -HEAD_LIMITS.maxYaw,
      HEAD_LIMITS.maxYaw,
    );
    [this.pitch, this.velPitch] = springStep(
      this.pitch,
      this.velPitch,
      targetPitch,
      stiffness,
      damping,
      dt,
      HEAD_LIMITS.maxPitchRate,
      -HEAD_LIMITS.maxPitchDown,
      HEAD_LIMITS.maxPitchUp,
    );
    [this.roll, this.velRoll] = springStep(
      this.roll,
      this.velRoll,
      targetRoll,
      stiffness,
      damping,
      dt,
      HEAD_LIMITS.maxRollRate,
      -HEAD_LIMITS.maxRoll,
      HEAD_LIMITS.maxRoll,
    );
    return { yaw: this.yaw, pitch: this.pitch, roll: this.roll };
  }

  get angles(): HeadAngles {
    return { yaw: this.yaw, pitch: this.pitch, roll: this.roll };
  }
}

/**
 * Convierte ángulos (grados, ejes anatómicos) en deltas de rotación Three.js
 * (radianes, espacio armadura): rx = -pitch (mirar arriba es -X), ry = yaw,
 * rz = -roll (ladeo a +X es -Z), repartidos entre chest/neck/head.
 * Se aplican como delta sobre la pose base (ver `BasePoseLayer`), nunca
 * acumulando frame a frame.
 */
export function headBoneDeltas(angles: HeadAngles): HeadBoneDeltas {
  const yaw = (clamp(angles.yaw, -HEAD_LIMITS.maxYaw, HEAD_LIMITS.maxYaw) * Math.PI) / 180;
  const pitch =
    (clamp(angles.pitch, -HEAD_LIMITS.maxPitchDown, HEAD_LIMITS.maxPitchUp) * Math.PI) / 180;
  const roll = (clamp(angles.roll, -HEAD_LIMITS.maxRoll, HEAD_LIMITS.maxRoll) * Math.PI) / 180;
  const make = (w: { yaw: number; pitch: number; roll: number }) => ({
    rx: -pitch * w.pitch,
    ry: yaw * w.yaw,
    rz: -roll * w.roll,
  });
  return {
    chest: make({
      yaw: HEAD_WEIGHTS.yaw.chest,
      pitch: HEAD_WEIGHTS.pitch.chest,
      roll: HEAD_WEIGHTS.roll.chest,
    }),
    neck: make({
      yaw: HEAD_WEIGHTS.yaw.neck,
      pitch: HEAD_WEIGHTS.pitch.neck,
      roll: HEAD_WEIGHTS.roll.neck,
    }),
    head: make({
      yaw: HEAD_WEIGHTS.yaw.head,
      pitch: HEAD_WEIGHTS.pitch.head,
      roll: HEAD_WEIGHTS.roll.head,
    }),
  };
}
