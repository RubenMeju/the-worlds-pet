/**
 * Muelle-amortiguador de segundo orden puro y estable (física secundaria:
 * orejas, cola, antena, bufanda). Integración semi-implícita con subpasos y dt
 * acotado; determinista y testeable.
 */
export class SpringValue {
  value = 0;
  velocity = 0;

  constructor(
    private readonly stiffness = 90,
    private readonly damping = 12,
  ) {}

  reset(value = 0, velocity = 0): void {
    this.value = value;
    this.velocity = velocity;
  }

  /** Avanza `dt` segundos hacia `target` y devuelve el valor actual. */
  step(dt: number, target = 0): number {
    const total = Math.min(Math.max(dt, 0), 0.1);
    if (total === 0) return this.value;
    const steps = Math.max(1, Math.ceil(total / 0.012));
    const h = total / steps;
    for (let i = 0; i < steps; i++) {
      const accel = (target - this.value) * this.stiffness - this.velocity * this.damping;
      this.velocity += accel * h;
      this.value += this.velocity * h;
      if (!Number.isFinite(this.value) || !Number.isFinite(this.velocity)) {
        this.reset(0, 0);
        break;
      }
    }
    return this.value;
  }

  impulse(deltaVelocity: number): void {
    this.velocity += deltaVelocity;
  }
}

/** Cadena de muelles para un hueso en 3 ejes (pitch/yaw/roll aditivos). */
export class SpringTriple {
  readonly x: SpringValue;
  readonly y: SpringValue;
  readonly z: SpringValue;

  constructor(stiffness = 90, damping = 12) {
    this.x = new SpringValue(stiffness, damping);
    this.y = new SpringValue(stiffness, damping);
    this.z = new SpringValue(stiffness, damping);
  }

  reset(): void {
    this.x.reset();
    this.y.reset();
    this.z.reset();
  }

  impulse(x: number, y: number, z: number): void {
    this.x.impulse(x);
    this.y.impulse(y);
    this.z.impulse(z);
  }

  step(
    dt: number,
    target: { x?: number; y?: number; z?: number } = {},
  ): { x: number; y: number; z: number } {
    return {
      x: this.x.step(dt, target.x ?? 0),
      y: this.y.step(dt, target.y ?? 0),
      z: this.z.step(dt, target.z ?? 0),
    };
  }
}
