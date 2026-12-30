import type { PersonalityBands } from "./expressions.js";
import type { PetAction } from "./PetViewport.js";

/**
 * Locomoción de pantalla de Meli (capa pura, sin DOM ni Three.js).
 *
 * Decide dónde está y hacia dónde mira el actor sobre el viewport. La
 * traslación va SIEMPRE en la dirección del cuerpo (`heading`); si el destino
 * queda detrás, primero se detiene y gira en el sitio con pasos. Nunca hay
 * marcha atrás ni desplazamiento lateral con animación de caminar.
 *
 * Fases:
 *   home → standup → move → dwell → return → settle → home
 */

export interface Point {
  x: number;
  y: number;
}

export interface Size {
  width: number;
  height: number;
}

export interface Rect {
  x: number;
  y: number;
  width: number;
  height: number;
}

export interface RoamEnvironment {
  viewport: Size;
  /** Posición absoluta (top-left) del actor cuando está en casa. */
  home: Point;
  actor: Size;
  /** Zona segura para el paseo local (el rect de `.pet-scene`). */
  local: Rect;
  /** Controles/zonas donde Meli nunca debe quedarse descansando. */
  obstacles: Rect[];
  /**
   * Zonas de lectura (chat): puede cruzarlas y usarlas como destino de paso,
   * pero al llegar no se detiene: da media vuelta y vuelve a casa.
   */
  softObstacles?: Rect[];
  margin?: number;
}

export interface RoamContext {
  action: PetAction;
  energy: number;
  moodKey?: string | null;
  personality?: PersonalityBands;
  reducedMotion: boolean;
  /** Foco en campo editable, select, contenteditable o `details[open]`. */
  writing: boolean;
  hidden: boolean;
}

export type RoamPhase =
  | "home"
  | "standup"
  | "move"
  | "dwell"
  | "return"
  | "settle";
export type RoamMode = "home" | "local" | "explore";

export interface RoamFrame {
  phase: RoamPhase;
  mode: RoamMode;
  /** Posición absoluta del top-left del actor en el viewport (px). */
  x: number;
  y: number;
  /** Velocidad real de pantalla (px/s; x derecha, y abajo). */
  vx: number;
  vy: number;
  /** Rumbo del cuerpo en radianes: 0 = de frente a cámara / abajo,
   *  +π/2 = derecha, π = de espaldas / arriba, -π/2 = izquierda. */
  heading: number;
  speed: number;
  /** Girando en el sitio (para clip de turno) aunque la velocidad sea ~0. */
  turning: boolean;
  turnDir: -1 | 0 | 1;
  /** La capa de locomoción debe mandar sobre el clip base (de pie/paso). */
  active: boolean;
  /** Arrancando desde sentada: toca `sit_to_stand` antes de andar. */
  standingUp: boolean;
  /** 0 en casa, 1 lejos (opacidad de la sombra / plataforma de casa). */
  away: number;
  moving: boolean;
  target: Point | null;
  targetMode: RoamMode;
  nextWakeAt: number | null;
}

export interface RoamControllerOptions {
  rng?: () => number;
  now?: number;
  /** Tiempo de inactividad necesario para salir a toda la ventana. */
  exploreIdleMs?: number;
}

export const ROAM_EXPLORE_IDLE_MS = 12_000;
export const ROAM_STANDUP_MS = 1100;
export const ROAM_MARGIN = 12;
export const ROAM_OBSTACLE_PADDING = 16;
export const ROAM_DT_MAX = 0.05;

const MAX_TARGET_ATTEMPTS = 48;
const TURN_RATE_STOPPED = 4.8;
const TURN_RATE_MOVING = 3.1;
const ALIGN_HOME_RATE = 4.6;

function clamp(value: number, min: number, max: number): number {
  return Math.min(max, Math.max(min, value));
}

function clamp01(value: number): number {
  return clamp(value, 0, 1);
}

function shortestAngleDelta(from: number, to: number): number {
  let delta = (to - from) % (Math.PI * 2);
  if (delta > Math.PI) delta -= Math.PI * 2;
  if (delta < -Math.PI) delta += Math.PI * 2;
  return delta;
}

function normalizeAngle(angle: number): number {
  let a = angle % (Math.PI * 2);
  if (a > Math.PI) a -= Math.PI * 2;
  if (a < -Math.PI) a += Math.PI * 2;
  return a;
}

function samePoint(a: Point, b: Point, eps = 0.5): boolean {
  return Math.abs(a.x - b.x) <= eps && Math.abs(a.y - b.y) <= eps;
}

function sameSize(a: Size, b: Size, eps = 0.5): boolean {
  return Math.abs(a.width - b.width) <= eps && Math.abs(a.height - b.height) <= eps;
}

function sameRect(a: Rect, b: Rect, eps = 0.5): boolean {
  return (
    Math.abs(a.x - b.x) <= eps &&
    Math.abs(a.y - b.y) <= eps &&
    Math.abs(a.width - b.width) <= eps &&
    Math.abs(a.height - b.height) <= eps
  );
}

function intersectsWithPadding(
  ax: number,
  ay: number,
  aw: number,
  ah: number,
  obstacle: Rect,
  padding: number,
): boolean {
  return (
    ax < obstacle.x + obstacle.width + padding &&
    ax + aw > obstacle.x - padding &&
    ay < obstacle.y + obstacle.height + padding &&
    ay + ah > obstacle.y - padding
  );
}

function blockedByObstacle(
  x: number,
  y: number,
  actor: Size,
  obstacles: Rect[],
  padding: number,
): boolean {
  for (const obstacle of obstacles) {
    if (intersectsWithPadding(x, y, actor.width, actor.height, obstacle, padding)) {
      return true;
    }
  }
  return false;
}

interface AxisRange {
  min: number;
  max: number;
}

function rangeFor(start: number, extent: number, size: number): AxisRange {
  const min = start;
  const max = start + extent - size;
  if (max >= min) return { min, max };
  const center = start + (extent - size) / 2;
  return { min: center, max: center };
}

function viewportRanges(env: RoamEnvironment): { x: AxisRange; y: AxisRange } {
  const margin = env.margin ?? ROAM_MARGIN;
  const x = rangeFor(margin, Math.max(0, env.viewport.width - margin * 2), env.actor.width);
  const y = rangeFor(margin, Math.max(0, env.viewport.height - margin * 2), env.actor.height);
  return { x, y };
}

function localRanges(env: RoamEnvironment): { x: AxisRange; y: AxisRange } {
  const margin = env.margin ?? ROAM_MARGIN;
  const viewport = viewportRanges(env);
  const localX = rangeFor(env.local.x, env.local.width, env.actor.width);
  const localY = rangeFor(env.local.y, env.local.height, env.actor.height);
  return {
    x: {
      min: Math.max(localX.min, viewport.x.min),
      max: Math.min(localX.max, viewport.x.max),
    },
    y: {
      min: Math.max(localY.min, viewport.y.min),
      max: Math.min(localY.max, viewport.y.max),
    },
  };
}

export class RoamController {
  private readonly rng: () => number;
  private readonly exploreIdleMs: number;

  private env: RoamEnvironment | null = null;
  private phase: RoamPhase = "home";
  private mode: RoamMode = "home";
  private targetMode: RoamMode = "home";
  private target: Point | null = null;

  private x = 0;
  private y = 0;
  private heading = 0;
  private speed = 0;
  private standUntil = 0;
  private turning = false;
  private turnDir: -1 | 0 | 1 = 0;

  private lastNow: number | null = null;
  private lastActivityAt: number;
  private dwellUntil: number | null = null;
  private lastTarget: Point | null = null;

  private reducedMotion = false;
  private hidden = false;

  constructor(options: RoamControllerOptions = {}) {
    this.rng = options.rng ?? Math.random;
    this.exploreIdleMs = options.exploreIdleMs ?? ROAM_EXPLORE_IDLE_MS;
    this.lastActivityAt = options.now ?? 0;
  }

  /**
   * Actualiza el entorno medido del DOM. Si cambia la geometría de casa,
   * viewport o actor mientras Meli está fuera, inicia el retorno a casa.
   */
  setEnvironment(env: RoamEnvironment): void {
    const prev = this.env;
    if (!prev) {
      this.env = env;
      this.x = env.home.x;
      this.y = env.home.y;
      return;
    }
    const geometryChanged =
      !samePoint(prev.home, env.home) ||
      !sameSize(prev.actor, env.actor) ||
      !sameRect(prev.local, env.local) ||
      !sameSize(prev.viewport, env.viewport);

    this.env = env;
    if (!geometryChanged) return;

    if (this.phase === "home") {
      this.x = env.home.x;
      this.y = env.home.y;
      this.heading = 0;
      this.speed = 0;
      this.target = null;
      return;
    }

    if (this.isAtHome(env) && this.phase === "standup") {
      this.phase = "home";
      this.heading = 0;
      this.speed = 0;
      this.target = null;
      return;
    }

    this.beginReturn();
  }

  /**
   * Registra actividad del usuario. Durante una excursión amplia ordena el
   * retorno inmediato. Devuelve true si hay que despertar el bucle de pintado.
   */
  notifyActivity(now: number): boolean {
    this.lastActivityAt = now;
    if (this.reducedMotion || this.hidden) return false;
    if (!this.env) return false;
    const onExcursion =
      (this.phase === "move" && this.targetMode === "explore") ||
      (this.phase === "dwell" && this.mode === "explore");
    if (!onExcursion) return false;
    this.beginReturn();
    return true;
  }

  /** Fuerza la vuelta a casa (p. ej. al ocultar la pestaña). */
  sendHome(now: number): void {
    this.lastActivityAt = now;
    if (!this.env) return;
    if (this.phase !== "home") {
      this.beginReturn();
    } else {
      this.x = this.env.home.x;
      this.y = this.env.home.y;
      this.heading = 0;
      this.speed = 0;
    }
  }

  update(now: number, ctx: RoamContext): RoamFrame {
    const env = this.env;
    if (!env) {
      return {
        phase: "home",
        mode: "home",
        x: 0,
        y: 0,
        vx: 0,
        vy: 0,
        heading: 0,
        speed: 0,
        turning: false,
        turnDir: 0,
        active: false,
        standingUp: false,
        away: 0,
        moving: false,
        target: null,
        targetMode: "home",
        nextWakeAt: null,
      };
    }

    const rawDt = this.lastNow == null ? 0 : (now - this.lastNow) / 1000;
    const dt = clamp(Number.isFinite(rawDt) ? rawDt : 0, 0, ROAM_DT_MAX);
    this.lastNow = now;
    this.reducedMotion = ctx.reducedMotion;
    this.hidden = ctx.hidden;
    this.turning = false;
    this.turnDir = 0;

    if (ctx.reducedMotion) {
      this.snapHome(env);
      this.phase = "home";
      this.mode = "home";
      this.target = null;
      this.targetMode = "home";
      this.dwellUntil = null;
      this.speed = 0;
      return this.frame(env);
    }

    if (ctx.hidden) {
      this.speed = 0;
      return this.frame(env);
    }

    const blocked = ctx.action !== "idle" || ctx.writing;

    if (blocked) {
      if (this.phase === "home") {
        this.snapHome(env);
        this.target = null;
        this.targetMode = "home";
        this.dwellUntil = null;
        this.alignHeadingToward(0, dt, ALIGN_HOME_RATE);
      } else if (this.isAtHome(env) && (this.phase === "standup" || this.phase === "settle")) {
        this.speed = 0;
        this.target = null;
        this.targetMode = "home";
        this.dwellUntil = null;
        this.phase = "settle";
        this.alignHeadingToward(0, dt, ALIGN_HOME_RATE);
        if (Math.abs(this.heading) <= 0.1) {
          this.heading = 0;
          this.phase = "home";
        }
      } else {
        if (this.phase !== "return") this.beginReturn();
        const arrived = this.steerTo(env.home, env, dt, this.returnSpeed(env), true);
        if (arrived) {
          this.x = env.home.x;
          this.y = env.home.y;
          this.speed = 0;
          this.target = null;
          this.targetMode = "home";
          this.mode = "home";
          this.dwellUntil = null;
          this.phase = "settle";
          this.alignHeadingToward(0, dt, ALIGN_HOME_RATE);
          if (Math.abs(this.heading) <= 0.1) {
            this.heading = 0;
            this.phase = "home";
          }
        }
      }
      return this.frame(env);
    }

    if (this.phase === "home") {
      this.snapHome(env);
      this.mode = "home";
      this.target = null;
      this.targetMode = "home";
      if (Math.abs(this.heading) > 0.1) {
        this.alignHeadingToward(0, dt, ALIGN_HOME_RATE);
      } else {
        this.heading = 0;
      }
      if (this.dwellUntil == null) {
        this.dwellUntil = now + this.homeDwellMs(ctx);
      }
      if (now >= this.dwellUntil) {
        const chosen = this.chooseTarget(now, ctx, env);
        if (chosen) {
          this.phase = "standup";
          this.mode = chosen.mode;
          this.targetMode = chosen.mode;
          this.target = chosen.point;
          this.standUntil = now + ROAM_STANDUP_MS;
          this.dwellUntil = null;
          this.speed = 0;
        } else {
          this.dwellUntil = now + this.retryDwellMs(ctx);
        }
      }
    } else if (this.phase === "standup") {
      this.speed = 0;
      if (now >= this.standUntil) {
        this.phase = "move";
      }
    } else if (this.phase === "move") {
      if (
        this.targetMode === "explore" &&
        now - this.lastActivityAt < this.exploreIdleMs
      ) {
        this.beginReturn();
      } else if (this.target) {
        const arrived = this.steerTo(
          this.target,
          env,
          dt,
          this.moveSpeed(env, this.targetMode, ctx),
          true,
        );
        if (arrived) {
          this.x = this.target.x;
          this.y = this.target.y;
          this.speed = 0;
          if (this.targetMode === "explore") {
            const restsOnReading = blockedByObstacle(
              this.target.x,
              this.target.y,
              env.actor,
              env.softObstacles ?? [],
              0,
            );
            if (restsOnReading) {
              this.beginReturn();
            } else {
              this.phase = "dwell";
              this.mode = "explore";
              this.dwellUntil = now + this.externalDwellMs();
            }
          } else {
            this.phase = "dwell";
            this.mode = "local";
            this.dwellUntil = now + this.localDwellMs(ctx);
          }
        }
      } else {
        this.beginReturn();
      }
    } else if (this.phase === "dwell") {
      this.speed = 0;
      // Durante la pausa vuelve a mirar al frente (a cámara).
      this.alignHeadingToward(0, dt, 3.1);
      if (now >= (this.dwellUntil ?? now)) {
        if (this.mode === "explore") {
          this.beginReturn();
        } else {
          const chosen = this.chooseTarget(now, ctx, env);
          if (chosen && chosen.mode === "local") {
            this.phase = "move";
            this.mode = "local";
            this.targetMode = "local";
            this.target = chosen.point;
            this.dwellUntil = null;
          } else {
            this.beginReturn();
          }
        }
      }
    } else if (this.phase === "return") {
      const arrived = this.steerTo(env.home, env, dt, this.returnSpeed(env), true);
      if (arrived) {
        this.x = env.home.x;
        this.y = env.home.y;
        this.speed = 0;
        this.target = null;
        this.targetMode = "home";
        this.mode = "home";
        this.dwellUntil = null;
        this.phase = "settle";
        this.alignHeadingToward(0, dt, ALIGN_HOME_RATE);
        if (Math.abs(this.heading) <= 0.1) {
          this.heading = 0;
          this.phase = "home";
          this.dwellUntil = now + this.homeDwellMs(ctx);
        }
      }
    } else if (this.phase === "settle") {
      this.speed = 0;
      this.alignHeadingToward(0, dt, ALIGN_HOME_RATE);
      if (Math.abs(this.heading) <= 0.1) {
        this.heading = 0;
        this.phase = "home";
        this.dwellUntil = now + this.homeDwellMs(ctx);
      }
    }

    return this.frame(env);
  }

  private beginReturn(): void {
    const env = this.env;
    if (!env) return;
    this.phase = "return";
    this.mode = "home";
    this.targetMode = "home";
    this.target = { x: env.home.x, y: env.home.y };
    this.dwellUntil = null;
  }

  private snapHome(env: RoamEnvironment): void {
    this.x = env.home.x;
    this.y = env.home.y;
  }

  private isAtHome(env: RoamEnvironment): boolean {
    return samePoint({ x: this.x, y: this.y }, env.home, 0.01);
  }

  private homeDwellMs(ctx: RoamContext): number {
    const curiosity = ctx.personality?.curiosity;
    const factor = curiosity === "high" ? 0.72 : curiosity === "low" ? 1.3 : 1;
    const tired = ctx.energy < 35 || ctx.moodKey === "sleepy";
    const base = tired ? 4600 : 1800;
    const spread = tired ? 2400 : 2800;
    return (base + this.rand() * spread) * factor;
  }

  private localDwellMs(ctx: RoamContext): number {
    const curiosity = ctx.personality?.curiosity;
    const factor = curiosity === "high" ? 0.75 : curiosity === "low" ? 1.25 : 1;
    return (1400 + this.rand() * 2200) * factor;
  }

  private externalDwellMs(): number {
    return 800 + this.rand() * 1400;
  }

  private retryDwellMs(ctx: RoamContext): number {
    return this.homeDwellMs(ctx) + 600;
  }

  private moveSpeed(env: RoamEnvironment, mode: RoamMode, ctx: RoamContext): number {
    const w = Math.max(env.actor.width, 1);
    const energyBoost = ctx.energy >= 70 ? 1.1 : 1;
    if (mode === "explore") return clamp(w * 0.58 * energyBoost, 95, 360);
    return clamp(w * 0.3 * energyBoost, 52, 180);
  }

  private returnSpeed(env: RoamEnvironment): number {
    const w = Math.max(env.actor.width, 1);
    return clamp(w * 0.72, 180, 400);
  }

  private alignHeadingToward(
    target: number,
    dt: number,
    rate: number,
  ): void {
    const diff = shortestAngleDelta(this.heading, target);
    const step = clamp(diff, -rate * dt, rate * dt);
    if (Math.abs(step) > 1e-5) {
      this.heading = normalizeAngle(this.heading + step);
      if (Math.abs(step) > 0.002) {
        this.turning = true;
        this.turnDir = step >= 0 ? 1 : -1;
      }
    }
  }

  private chooseTarget(
    now: number,
    ctx: RoamContext,
    env: RoamEnvironment,
  ): { point: Point; mode: RoamMode } | null {
    const tiredHome = ctx.moodKey === "sleepy" || ctx.energy < 20;
    if (tiredHome) return null;

    const inactive = now - this.lastActivityAt >= this.exploreIdleMs;
    const canExplore = inactive && ctx.energy >= 35 && ctx.moodKey !== "sleepy";

    if (canExplore) {
      const external = this.pickExternalTarget(env);
      if (external) return { point: external, mode: "explore" };
    }

    const local = this.pickLocalTarget(env);
    return local ? { point: local, mode: "local" } : null;
  }

  private pickLocalTarget(env: RoamEnvironment): Point | null {
    const ranges = localRanges(env);
    if (ranges.x.max - ranges.x.min < 4 && ranges.y.max - ranges.y.min < 4) {
      return null;
    }
    const padding = env.margin ?? ROAM_MARGIN;
    const minMove = Math.min(env.actor.width * 0.1, 48);
    let fallback: Point | null = null;

    for (let i = 0; i < MAX_TARGET_ATTEMPTS; i++) {
      const x = this.randRange(ranges.x);
      const y = this.randRange(ranges.y);
      if (blockedByObstacle(x, y, env.actor, env.obstacles, ROAM_OBSTACLE_PADDING)) {
        continue;
      }
      if (!fallback) fallback = { x, y };
      const dist = Math.hypot(x - this.x, y - this.y);
      if (dist >= minMove) return { x, y };
    }
    if (fallback) {
      const dist = Math.hypot(fallback.x - this.x, fallback.y - this.y);
      if (dist >= Math.max(2, padding * 0.2)) return fallback;
    }
    return null;
  }

  private pickExternalTarget(env: RoamEnvironment): Point | null {
    const ranges = viewportRanges(env);
    if (ranges.x.max - ranges.x.min < 4 && ranges.y.max - ranges.y.min < 4) {
      return null;
    }
    const minDist = Math.min(env.actor.width * 0.9, env.viewport.width * 0.35);
    let best: { point: Point; dist: number } | null = null;

    for (let i = 0; i < MAX_TARGET_ATTEMPTS; i++) {
      const x = this.randRange(ranges.x);
      const y = this.randRange(ranges.y);
      if (blockedByObstacle(x, y, env.actor, env.obstacles, ROAM_OBSTACLE_PADDING)) {
        continue;
      }
      const dist = Math.hypot(x - this.x, y - this.y);
      const homeDist = Math.hypot(x - env.home.x, y - env.home.y);
      if (
        this.lastTarget &&
        Math.hypot(x - this.lastTarget.x, y - this.lastTarget.y) < env.actor.width * 0.35
      ) {
        continue;
      }
      if (dist >= minDist && homeDist >= minDist * 0.7) {
        this.lastTarget = { x, y };
        return { x, y };
      }
      if (!best || dist > best.dist) best = { point: { x, y }, dist };
    }
    if (best && best.dist >= Math.min(env.actor.width * 0.45, minDist)) {
      this.lastTarget = best.point;
      return best.point;
    }
    return null;
  }

  /**
   * Conduce hacia `target` con rumbo (heading) y velocidad acotados: la
   * posición avanza solo a lo largo del rumbo actual. Si el destino queda
   * detrás, se gira en el sitio antes de acelerar. Devuelve true al llegar.
   */
  private steerTo(
    target: Point,
    env: RoamEnvironment,
    dt: number,
    maxSpeed: number,
    allowTurnInPlace: boolean,
  ): boolean {
    const dx = target.x - this.x;
    const dy = target.y - this.y;
    const dist = Math.hypot(dx, dy);
    if (dist <= Math.max(3, maxSpeed * dt * 1.1)) {
      this.speed = 0;
      return true;
    }
    if (dt <= 0) return false;

    const desiredHeading = Math.atan2(dx, dy);
    const diff = shortestAngleDelta(this.heading, desiredHeading);
    const rate = this.speed < 12 && allowTurnInPlace ? TURN_RATE_STOPPED : TURN_RATE_MOVING;
    const maxTurn = rate * dt;
    const turn = clamp(diff, -maxTurn, maxTurn);
    if (Math.abs(turn) > 1e-5) {
      this.heading = normalizeAngle(this.heading + turn);
    }
    const remainingDiff = shortestAngleDelta(this.heading, desiredHeading);
    const facing = Math.cos(remainingDiff);

    // Solo avanza si mira lo bastante hacia el destino; si no, gira parada.
    let desiredSpeed = maxSpeed * clamp((facing - 0.1) / 0.9, 0, 1);
    const decel = maxSpeed * 3.8;
    const arrivalLimit = Math.sqrt(2 * decel * Math.max(0, dist - 3));
    desiredSpeed = Math.min(desiredSpeed, arrivalLimit, maxSpeed);

    const accel = maxSpeed * 4.2;
    if (this.speed < desiredSpeed) {
      this.speed = Math.min(desiredSpeed, this.speed + accel * dt);
    } else {
      this.speed = Math.max(desiredSpeed, this.speed - accel * 1.8 * dt);
    }
    if (this.speed < 0.4 && desiredSpeed === 0) this.speed = 0;

    if (this.speed < 10 && Math.abs(turn) > 0.002) {
      this.turning = true;
      this.turnDir = turn >= 0 ? 1 : -1;
    }

    const step = this.speed * dt;
    const ranges = viewportRanges(env);
    const nextX = clamp(
      this.x + Math.sin(this.heading) * step,
      ranges.x.min,
      ranges.x.max,
    );
    const nextY = clamp(
      this.y + Math.cos(this.heading) * step,
      ranges.y.min,
      ranges.y.max,
    );
    const hitEdge = nextX !== this.x + Math.sin(this.heading) * step ||
      nextY !== this.y + Math.cos(this.heading) * step;
    this.x = nextX;
    this.y = nextY;
    if (hitEdge) this.speed *= 0.4;

    const afterDist = Math.hypot(target.x - this.x, target.y - this.y);
    if (afterDist <= Math.max(3, maxSpeed * dt * 1.2) && facing > 0.35) {
      this.speed = 0;
      return true;
    }
    return false;
  }

  private frame(env: RoamEnvironment): RoamFrame {
    const movingPhase = this.phase === "move" || this.phase === "return";
    const standingUp = this.phase === "standup";
    const active = this.phase !== "home";
    const vx = movingPhase ? Math.sin(this.heading) * this.speed : 0;
    const vy = movingPhase ? Math.cos(this.heading) * this.speed : 0;
    const homeDist = Math.hypot(this.x - env.home.x, this.y - env.home.y);
    const away = clamp01(homeDist / Math.max(env.actor.width * 1.1, 1));
    const moving =
      movingPhase ||
      standingUp ||
      this.turning ||
      this.phase === "settle";
    const resting = this.phase === "home" || this.phase === "dwell";
    const nextWakeAt = resting && this.dwellUntil != null ? this.dwellUntil : null;

    return {
      phase: this.phase,
      mode: this.mode,
      x: this.x,
      y: this.y,
      vx,
      vy,
      heading: this.heading,
      speed: movingPhase ? this.speed : 0,
      turning: this.turning,
      turnDir: this.turnDir,
      active,
      standingUp,
      away,
      moving,
      target: this.target ? { x: this.target.x, y: this.target.y } : null,
      targetMode: this.targetMode,
      nextWakeAt,
    };
  }

  private rand(): number {
    const r = this.rng();
    if (!Number.isFinite(r)) return 0.5;
    return clamp01(r);
  }

  private randRange(range: AxisRange): number {
    return range.min + (range.max - range.min) * this.rand();
  }
}
