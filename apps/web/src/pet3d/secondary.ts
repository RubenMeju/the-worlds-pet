/**
 * Física secundaria (Fase 5): traduce el movimiento real del actor en pantalla
 * (velocidad, aceleración y giro) a impulsos y targets para los muelles de
 * orejas, cola, antena y bufanda. Puro, determinista y sin Three.js/DOM para
 * poder testearse; el canvas lo alimenta con `locomotionRef.current`.
 *
 * Convención de ejes (la misma que usaba la raíz del clip):
 *  - pantalla: X derecha, Y abajo (hacia cámara en rumbo 0);
 *  - modelo local con `heading`: derecha local +X, delante local +Z;
 *  - salida `impulse`/`target` en los ejes de los SpringTriple existentes.
 */

export interface ActorMotionInput {
  /** Velocidad real en pantalla (px/s; X derecha, Y abajo). */
  vx?: number;
  vy?: number;
  /** Rumbo en radianes (0 = de frente a cámara). */
  heading: number;
  /** Velocidad escalar (px/s); se usa si no hay vx/vy. */
  speed: number;
  active: boolean;
  actorWidth: number;
  actorHeight: number;
}

export interface DriveVector {
  x: number;
  y: number;
  z: number;
}

export interface SpringDrive {
  /** Impulso de velocidad a sumar al muelle (por frame). */
  impulse: DriveVector;
  /** Sesgo continuo de crucero/viento en unidades de muelle. */
  target: DriveVector;
}

export interface SecondaryDrive {
  earL: SpringDrive;
  earR: SpringDrive;
  tail: SpringDrive;
  antenna: SpringDrive;
  scarf: SpringDrive;
  /** Retardo de giro (muelle aparte) para todos los apéndices. */
  turn: { impulse: number; target: number };
  debug: {
    speedModel: number;
    localForward: number;
    localLateral: number;
    accelForward: number;
    accelLateral: number;
    yawRate: number;
    yawAccel: number;
  };
}

export const SECONDARY_TARGET_HEIGHT = 2.2;

const MAX_ACCEL = 9.0;
const MAX_YAW_RATE = 7.0;
const MAX_YAW_ACCEL = 28.0;
const ACCEL_SMOOTH_HZ = 16;
const YAW_SMOOTH_HZ = 14;

const clamp = (v: number, min: number, max: number): number =>
  Math.min(max, Math.max(min, v));

const finite = (v: unknown, fallback = 0): number =>
  typeof v === "number" && Number.isFinite(v) ? v : fallback;

function wrapAngle(angle: number): number {
  let a = angle % (Math.PI * 2);
  if (a > Math.PI) a -= Math.PI * 2;
  if (a < -Math.PI) a += Math.PI * 2;
  return a;
}

function zeroVec(): DriveVector {
  return { x: 0, y: 0, z: 0 };
}

function zeroDrive(): SecondaryDrive {
  return {
    earL: { impulse: zeroVec(), target: zeroVec() },
    earR: { impulse: zeroVec(), target: zeroVec() },
    tail: { impulse: zeroVec(), target: zeroVec() },
    antenna: { impulse: zeroVec(), target: zeroVec() },
    scarf: { impulse: zeroVec(), target: zeroVec() },
    turn: { impulse: 0, target: 0 },
    debug: {
      speedModel: 0,
      localForward: 0,
      localLateral: 0,
      accelForward: 0,
      accelLateral: 0,
      yawRate: 0,
      yawAccel: 0,
    },
  };
}

function cloneDrive(d: SecondaryDrive): SecondaryDrive {
  return {
    earL: { impulse: { ...d.earL.impulse }, target: { ...d.earL.target } },
    earR: { impulse: { ...d.earR.impulse }, target: { ...d.earR.target } },
    tail: { impulse: { ...d.tail.impulse }, target: { ...d.tail.target } },
    antenna: {
      impulse: { ...d.antenna.impulse },
      target: { ...d.antenna.target },
    },
    scarf: { impulse: { ...d.scarf.impulse }, target: { ...d.scarf.target } },
    turn: { ...d.turn },
    debug: { ...d.debug },
  };
}

const ZERO = zeroDrive();

export class ActorMotionTracker {
  private started = false;
  private prevActive = false;
  private lastHeading = 0;
  private prevFwd = 0;
  private prevLat = 0;
  private accelFwd = 0;
  private accelLat = 0;
  private yawRate = 0;
  private yawAccel = 0;

  constructor(private readonly maxAccel = MAX_ACCEL) {}

  reset(): void {
    this.started = false;
    this.prevActive = false;
    this.lastHeading = 0;
    this.prevFwd = 0;
    this.prevLat = 0;
    this.accelFwd = 0;
    this.accelLat = 0;
    this.yawRate = 0;
    this.yawAccel = 0;
  }

  /** Avanza la cinemática y devuelve los drives del frame (sin mutar el estado previo). */
  update(input: ActorMotionInput | null | undefined, dt: number): SecondaryDrive {
    if (!input) {
      this.reset();
      return ZERO;
    }
    if (!Number.isFinite(dt) || dt <= 0) return ZERO;
    const step = clamp(dt, 0, 0.05);
    const h = finite(input.heading, this.lastHeading);
    const scale = SECONDARY_TARGET_HEIGHT / Math.max(finite(input.actorHeight, 415), 80);

    let worldVx: number;
    let worldVz: number;
    let heading: number;
    if (input.active) {
      heading = h;
      const speed = Math.max(0, finite(input.speed, 0));
      worldVx = finite(input.vx, Math.sin(heading) * speed) * scale;
      worldVz = finite(input.vy, Math.cos(heading) * speed) * scale;
    } else {
      // Al pararse el actor deja de estar activo: la velocidad cae a 0 y se
      // conserva el último rumbo para medir la frenada en ejes locales.
      heading = this.lastHeading;
      worldVx = 0;
      worldVz = 0;
    }

    const cos = Math.cos(heading);
    const sin = Math.sin(heading);
    const localLat = worldVx * cos - worldVz * sin;
    const localFwd = worldVx * sin + worldVz * cos;

    if (!this.started) {
      this.started = true;
      this.prevActive = input.active;
      this.lastHeading = heading;
      this.prevFwd = localFwd;
      this.prevLat = localLat;
        this.accelFwd = 0;
      this.accelLat = 0;
      this.yawRate = 0;
      this.yawAccel = 0;
      return ZERO;
    }

    const afRaw = clamp((localFwd - this.prevFwd) / step, -this.maxAccel, this.maxAccel);
    const alRaw = clamp((localLat - this.prevLat) / step, -this.maxAccel, this.maxAccel);
    const aSmooth = 1 - Math.exp(-step * ACCEL_SMOOTH_HZ);
    this.accelFwd += (afRaw - this.accelFwd) * aSmooth;
    this.accelLat += (alRaw - this.accelLat) * aSmooth;

    let yawRaw = 0;
    if (input.active && this.prevActive && heading !== this.lastHeading) {
      yawRaw = clamp(
        wrapAngle(heading - this.lastHeading) / step,
        -MAX_YAW_RATE,
        MAX_YAW_RATE,
      );
    }
    const ySmooth = 1 - Math.exp(-step * YAW_SMOOTH_HZ);
    const prevYawSmoothed = this.yawRate;
    this.yawRate += (yawRaw - this.yawRate) * ySmooth;
    const rawYawAccel = clamp((this.yawRate - prevYawSmoothed) / step, -MAX_YAW_ACCEL, MAX_YAW_ACCEL);
    this.yawAccel += (rawYawAccel - this.yawAccel) * ySmooth;

    this.prevFwd = localFwd;
    this.prevLat = localLat;
    this.prevActive = input.active;
    this.lastHeading = heading;

    const af = this.accelFwd;
    const al = this.accelLat;
    const yaw = this.yawRate;
    const yawA = this.yawAccel;
    const speed = Math.hypot(localFwd, localLat);
    // Normaliza viento a una referencia de ~1 cuerpo/s (≈2 uds/s).
    const windF = clamp(localFwd / 2.0, -1.4, 1.4);
    const windL = clamp(localLat / 1.6, -1.0, 1.0);

    const d = cloneDrive(ZERO);
    d.debug = {
      speedModel: speed,
      localForward: localFwd,
      localLateral: localLat,
      accelForward: af,
      accelLateral: al,
      yawRate: yaw,
      yawAccel: yawA,
    };

    // --- Impulsos de inercia (opuestos a la aceleración) ---
    // Orejas: pitch hacia atrás al acelerar; leve asimetría natural R.
    d.earL.impulse.x = -af * 3.0 * step;
    d.earR.impulse.x = -af * 2.8 * step;
    // Cola: pitch atrás + latigazo lateral.
    d.tail.impulse.x = -af * 2.2 * step;
    d.tail.impulse.z = al * 2.1 * step;
    // Antena: más ligera y rebotona.
    d.antenna.impulse.x = -af * 3.2 * step;
    d.antenna.impulse.z = al * 2.2 * step;
    // Bufanda: cuelga al frente; el impulso hacia atrás es +x (pitch).
    d.scarf.impulse.x = af * 3.1 * step;
    d.scarf.impulse.z = -al * 2.5 * step;
    d.scarf.impulse.y = -al * 1.2 * step;

    // --- Targets de viento / crucero (inclinación estable, no oscilatoria) ---
    d.earL.target.x = -0.060 * windF;
    d.earR.target.x = -0.056 * windF;
    d.tail.target.x = -0.040 * windF;
    d.tail.target.z = 0.035 * windL;
    d.antenna.target.x = -0.075 * windF;
    d.antenna.target.z = 0.030 * windL;
    d.scarf.target.x = 0.100 * windF;
    d.scarf.target.z = -0.050 * windL;
    d.scarf.target.y = -0.025 * windL;

    // --- Giro: los apéndices se retrasan respecto al yaw del cuerpo ---
    d.turn.target = clamp(-0.050 * yaw, -0.30, 0.30);
    d.turn.impulse = clamp(-yawA * 0.050 * step, -0.08, 0.08);

    const clean = (v: number): number => (v === 0 ? 0 : v);
    const cleanVec = (v: DriveVector): DriveVector => ({
      x: clean(v.x),
      y: clean(v.y),
      z: clean(v.z),
    });
    return {
      earL: { impulse: cleanVec(d.earL.impulse), target: cleanVec(d.earL.target) },
      earR: { impulse: cleanVec(d.earR.impulse), target: cleanVec(d.earR.target) },
      tail: { impulse: cleanVec(d.tail.impulse), target: cleanVec(d.tail.target) },
      antenna: { impulse: cleanVec(d.antenna.impulse), target: cleanVec(d.antenna.target) },
      scarf: { impulse: cleanVec(d.scarf.impulse), target: cleanVec(d.scarf.target) },
      turn: { impulse: clean(d.turn.impulse), target: clean(d.turn.target) },
      debug: {
        speedModel: clean(d.debug.speedModel),
        localForward: clean(d.debug.localForward),
        localLateral: clean(d.debug.localLateral),
        accelForward: clean(d.debug.accelForward),
        accelLateral: clean(d.debug.accelLateral),
        yawRate: clean(d.debug.yawRate),
        yawAccel: clean(d.debug.yawAccel),
      },
    };
  }
}
