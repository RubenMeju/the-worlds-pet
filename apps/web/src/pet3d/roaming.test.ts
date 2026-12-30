import { describe, expect, it } from "vitest";
import {
  ROAM_EXPLORE_IDLE_MS,
  ROAM_MARGIN,
  ROAM_OBSTACLE_PADDING,
  RoamController,
  type Rect,
  type RoamContext,
  type RoamEnvironment,
  type RoamFrame,
} from "./roaming.js";

function makeEnv(overrides: Partial<RoamEnvironment> = {}): RoamEnvironment {
  return {
    viewport: { width: 1200, height: 800 },
    home: { x: 40, y: 300 },
    actor: { width: 300, height: 260 },
    local: { x: 20, y: 200, width: 420, height: 420 },
    obstacles: [
      // "panel de chat" en medio: Meli puede cruzarlo pero no descansar en él
      { x: 450, y: 100, width: 300, height: 400 },
      // controles reales (composer/cuidados)
      { x: 620, y: 650, width: 540, height: 90 },
      { x: 20, y: 600, width: 400, height: 80 },
    ],
    margin: ROAM_MARGIN,
    ...overrides,
  };
}

function ctx(overrides: Partial<RoamContext> = {}): RoamContext {
  return {
    action: "idle",
    energy: 90,
    moodKey: "neutral",
    personality: { curiosity: "medium" },
    reducedMotion: false,
    writing: false,
    hidden: false,
    ...overrides,
  };
}

function seededRng(seed = 123456789): () => number {
  let state = seed >>> 0;
  return () => {
    state = (Math.imul(state, 1664525) + 1013904223) >>> 0;
    return state / 4294967296;
  };
}

function queueRng(values: number[]): () => number {
  let i = 0;
  return () => {
    const value = values[i] ?? values[values.length - 1] ?? 0.5;
    i += 1;
    return value;
  };
}

function step(
  controller: RoamController,
  now: number,
  dt: number,
  context: RoamContext,
): { now: number; frame: RoamFrame } {
  const next = now + dt;
  return { now: next, frame: controller.update(next, context) };
}

function rectsIntersect(
  ax: number,
  ay: number,
  aw: number,
  ah: number,
  b: Rect,
  padding = 0,
): boolean {
  return (
    ax < b.x + b.width + padding &&
    ax + aw > b.x - padding &&
    ay < b.y + b.height + padding &&
    ay + ah > b.y - padding
  );
}

describe("RoamController: reglas base", () => {
  it("empieza en casa, quieta y sin salto ni inclinación", () => {
    const env = makeEnv();
    const controller = new RoamController({ rng: () => 0.5, now: 0 });
    controller.setEnvironment(env);
    const frame = controller.update(0, ctx());
    expect(frame.phase).toBe("home");
    expect(frame.mode).toBe("home");
    expect(frame.x).toBe(env.home.x);
    expect(frame.y).toBe(env.home.y);
    expect(frame.vx).toBe(0);
    expect(frame.vy).toBe(0);
    expect(frame.away).toBe(0);
  });

  it("con prefers-reduced-motion se queda en casa", () => {
    const env = makeEnv();
    const controller = new RoamController({ rng: seededRng(7), now: 0 });
    controller.setEnvironment(env);
    let now = 0;
    let frame = controller.update(now, ctx({ reducedMotion: true }));
    for (let i = 0; i < 400; i++) {
      const s = step(controller, now, 16, ctx({ reducedMotion: true }));
      now = s.now;
      frame = s.frame;
    }
    expect(frame.phase).toBe("home");
    expect(frame.x).toBe(env.home.x);
    expect(frame.y).toBe(env.home.y);
    expect(frame.vx).toBe(0);
    expect(frame.vy).toBe(0);
  });

  it("con acción distinta de idle vuelve a casa y no sale", () => {
    const env = makeEnv();
    const controller = new RoamController({ rng: seededRng(3), now: 0 });
    controller.setEnvironment(env);
    let now = 0;
    let frame = controller.update(0, ctx());
    // deja que empiece un paseo local y se aleje de casa
    for (let i = 0; i < 500 && frame.phase === "home"; i++) {
      const s = step(controller, now, 16, ctx());
      now = s.now;
      frame = s.frame;
    }
    expect(frame.phase).not.toBe("home");
    for (let i = 0; i < 300 && Math.hypot(frame.x - env.home.x, frame.y - env.home.y) < 40; i++) {
      const move = step(controller, now, 16, ctx());
      now = move.now;
      frame = move.frame;
    }
    expect(Math.hypot(frame.x - env.home.x, frame.y - env.home.y)).toBeGreaterThanOrEqual(40);
    const s = step(controller, now, 16, ctx({ action: "speaking" }));
    now = s.now;
    frame = s.frame;
    expect(frame.phase).toBe("return");
    for (let i = 0; i < 400 && frame.phase !== "home"; i++) {
      const next = step(controller, now, 16, ctx({ action: "speaking" }));
      now = next.now;
      frame = next.frame;
    }
    expect(frame.phase).toBe("home");
    expect(frame.x).toBe(env.home.x);
    expect(frame.y).toBe(env.home.y);
    for (let i = 0; i < 500; i++) {
      const next = step(controller, now, 16, ctx({ action: "thinking" }));
      now = next.now;
      frame = next.frame;
    }
    expect(frame.phase).toBe("home");
    expect(frame.x).toBe(env.home.x);
    expect(frame.y).toBe(env.home.y);
  });

  it("con energía muy baja o sleepy se queda en casa", () => {
    for (const variant of [
      { energy: 10, moodKey: "neutral" },
      { energy: 90, moodKey: "sleepy" },
    ]) {
      const env = makeEnv();
      const controller = new RoamController({ rng: seededRng(11), now: 0 });
      controller.setEnvironment(env);
      let now = 0;
      let frame = controller.update(0, ctx(variant));
      for (let i = 0; i < 1200; i++) {
        const s = step(controller, now, 16, ctx(variant));
        now = s.now;
        frame = s.frame;
      }
      expect(frame.phase).toBe("home");
      expect(frame.mode).toBe("home");
      expect(frame.x).toBe(env.home.x);
      expect(frame.y).toBe(env.home.y);
    }
  });

  it("con energía baja (30) hace paseo local pero no sale a toda la ventana", () => {
    const env = makeEnv();
    const controller = new RoamController({ rng: seededRng(21), now: 0 });
    controller.setEnvironment(env);
    let now = 0;
    let frame = controller.update(0, ctx({ energy: 30 }));
    let sawLocal = false;
    for (let i = 0; i < 1600; i++) {
      const s = step(controller, now, 16, ctx({ energy: 30 }));
      now = s.now;
      frame = s.frame;
      if (frame.phase === "move" && frame.targetMode === "local") sawLocal = true;
      expect(frame.targetMode).not.toBe("explore");
    }
    expect(sawLocal).toBe(true);
  });
});

describe("RoamController: paseo local y excursión por inactividad", () => {
  it("mientras el usuario está activo solo pasea dentro de la escena", () => {
    const env = makeEnv();
    const controller = new RoamController({ rng: seededRng(5), now: 0 });
    controller.setEnvironment(env);
    let now = 0;
    let frame = controller.update(0, ctx());
    let localMoves = 0;
    for (let i = 0; i < Math.floor(11_500 / 16); i++) {
      // actividad continua: siempre dentro del umbral de inactividad
      if (i % 20 === 0) controller.notifyActivity(now);
      const s = step(controller, now, 16, ctx());
      now = s.now;
      frame = s.frame;
      expect(frame.targetMode).not.toBe("explore");
      if (frame.phase === "move" && frame.targetMode === "local") {
        localMoves += 1;
        expect(frame.target).not.toBeNull();
        if (frame.target) {
          expect(frame.target.x).toBeGreaterThanOrEqual(env.local.x);
          expect(frame.target.x + env.actor.width).toBeLessThanOrEqual(
            env.local.x + env.local.width + 0.01,
          );
          expect(frame.target.y).toBeGreaterThanOrEqual(env.local.y);
          expect(frame.target.y + env.actor.height).toBeLessThanOrEqual(
            env.local.y + env.local.height + 0.01,
          );
        }
      }
      expect(frame.x).toBeGreaterThanOrEqual(ROAM_MARGIN - 0.01);
      expect(frame.y).toBeGreaterThanOrEqual(ROAM_MARGIN - 0.01);
    }
    expect(localMoves).toBeGreaterThan(0);
  });

  it("tras 12 s de inactividad sale a toda la ventana y no antes", () => {
    const env = makeEnv();
    const controller = new RoamController({ rng: seededRng(42), now: 0 });
    controller.setEnvironment(env);
    let now = 0;
    let frame = controller.update(0, ctx());
    let firstExploreAt: number | null = null;

    for (let i = 0; i < Math.floor(45_000 / 16); i++) {
      const s = step(controller, now, 16, ctx());
      now = s.now;
      frame = s.frame;
      if (
        frame.targetMode === "explore" &&
        (frame.phase === "standup" || frame.phase === "move") &&
        firstExploreAt == null
      ) {
        firstExploreAt = now;
      }
      if (now <= ROAM_EXPLORE_IDLE_MS) {
        expect(frame.targetMode).not.toBe("explore");
      }
    }
    expect(firstExploreAt).not.toBeNull();
    expect(firstExploreAt as number).toBeGreaterThanOrEqual(ROAM_EXPLORE_IDLE_MS);
  });

  it("los destinos externos no descansan sobre obstáculos", () => {
    const env = makeEnv();
    const controller = new RoamController({
      rng: seededRng(9),
      now: 0,
      exploreIdleMs: 1000,
    });
    controller.setEnvironment(env);
    let now = 0;
    let frame = controller.update(0, ctx());
    let externalMoves = 0;
    for (let i = 0; i < 3000; i++) {
      const s = step(controller, now, 16, ctx());
      now = s.now;
      frame = s.frame;
      if (frame.target && frame.targetMode === "explore") {
        if (frame.phase === "move") externalMoves += 1;
        for (const obstacle of env.obstacles) {
          expect(
            rectsIntersect(
              frame.target.x,
              frame.target.y,
              env.actor.width,
              env.actor.height,
              obstacle,
              ROAM_OBSTACLE_PADDING,
            ),
          ).toBe(false);
        }
      }
      expect(frame.x).toBeGreaterThanOrEqual(ROAM_MARGIN - 0.01);
      expect(frame.x + env.actor.width).toBeLessThanOrEqual(
        env.viewport.width - ROAM_MARGIN + 0.01,
      );
      expect(frame.y).toBeGreaterThanOrEqual(ROAM_MARGIN - 0.01);
      expect(frame.y + env.actor.height).toBeLessThanOrEqual(
        env.viewport.height - ROAM_MARGIN + 0.01,
      );
    }
    expect(externalMoves).toBeGreaterThan(0);
  });

  it("cruza por encima del panel de chat camino de un destino lejano válido", () => {
    const env = makeEnv();
    // llamadas: 1) homeDwell, 2) x destino, 3) y destino
    const controller = new RoamController({
      rng: queueRng([0.2, 0.9, 0.35]),
      now: 0,
      exploreIdleMs: 1000,
    });
    controller.setEnvironment(env);
    let now = 0;
    let frame = controller.update(0, ctx());
    for (let i = 0; i < 300 && (frame.phase === "home" || frame.phase === "standup"); i++) {
      const s = step(controller, now, 16, ctx());
      now = s.now;
      frame = s.frame;
    }
    expect(frame.phase).toBe("move");
    expect(frame.targetMode).toBe("explore");
    expect(frame.target).not.toBeNull();
    const target = frame.target!;
    expect(target.x).toBeGreaterThan(750);
    // el destino final no pisa el panel
    expect(
      rectsIntersect(
        target.x,
        target.y,
        env.actor.width,
        env.actor.height,
        env.obstacles[0],
        ROAM_OBSTACLE_PADDING,
      ),
    ).toBe(false);

    let crossedChat = false;
    for (let i = 0; i < 1000 && frame.phase === "move"; i++) {
      if (
        rectsIntersect(
          frame.x,
          frame.y,
          env.actor.width,
          env.actor.height,
          env.obstacles[0],
          0,
        )
      ) {
        crossedChat = true;
      }
      const s = step(controller, now, 16, ctx());
      now = s.now;
      frame = s.frame;
    }
    expect(crossedChat).toBe(true);
    // pausa breve fuera y después vuelve a casa
    expect(frame.phase).toBe("dwell");
    expect(frame.mode).toBe("explore");
    for (let i = 0; i < 1500 && frame.phase !== "home"; i++) {
      const s = step(controller, now, 16, ctx());
      now = s.now;
      frame = s.frame;
    }
    expect(frame.phase).toBe("home");
    expect(frame.x).toBe(env.home.x);
    expect(frame.y).toBe(env.home.y);
  });

  it("si el destino cae sobre el chat no se detiene: da media vuelta y vuelve", () => {
    const env = makeEnv({
      // zona de lectura del chat donde cae el destino (x≈800, y≈193)
      softObstacles: [{ x: 700, y: 60, width: 480, height: 560 }],
    });
    const controller = new RoamController({
      rng: queueRng([0.2, 0.9, 0.35]),
      now: 0,
      exploreIdleMs: 1000,
    });
    controller.setEnvironment(env);
    let now = 0;
    let frame = controller.update(0, ctx());
    let sawReturn = false;
    // primera excursión: llega al destino sobre el chat y no se queda allí
    for (let i = 0; i < 800; i++) {
      const before = frame.phase;
      const s = step(controller, now, 16, ctx());
      now = s.now;
      frame = s.frame;
      if (before === "move" && frame.targetMode === "home" && frame.phase !== "move") {
        expect(frame.phase).toBe("return");
      }
      if (
        frame.phase === "return" &&
        Math.hypot(frame.x - env.home.x, frame.y - env.home.y) > 100
      ) {
        sawReturn = true;
        break;
      }
      if (frame.phase === "dwell" && frame.mode === "local") break;
    }
    expect(sawReturn).toBe(true);
  });

  it("cualquier actividad durante una excursión fuerza el retorno y reinicia la espera", () => {
    const env = makeEnv();
    const controller = new RoamController({
      rng: seededRng(33),
      now: 0,
      exploreIdleMs: 1000,
    });
    controller.setEnvironment(env);
    let now = 0;
    let frame = controller.update(0, ctx());
    for (let i = 0; i < 1000; i++) {
      const s = step(controller, now, 16, ctx());
      now = s.now;
      frame = s.frame;
      if (frame.phase === "move" && frame.targetMode === "explore") break;
    }
    expect(frame.phase).toBe("move");
    expect(frame.targetMode).toBe("explore");
    // deja que se aleje de casa antes de interrumpir
    for (let i = 0; i < 300 && Math.hypot(frame.x - env.home.x, frame.y - env.home.y) < 80; i++) {
      const s = step(controller, now, 16, ctx());
      now = s.now;
      frame = s.frame;
    }
    expect(Math.hypot(frame.x - env.home.x, frame.y - env.home.y)).toBeGreaterThanOrEqual(80);
    expect(controller.notifyActivity(now)).toBe(true);
    const after = step(controller, now, 16, ctx());
    now = after.now;
    frame = after.frame;
    expect(frame.phase).toBe("return");

    for (let i = 0; i < 1000 && frame.phase !== "home"; i++) {
      const s = step(controller, now, 16, ctx());
      now = s.now;
      frame = s.frame;
    }
    expect(frame.phase).toBe("home");
    expect(frame.x).toBe(env.home.x);
    expect(frame.y).toBe(env.home.y);

    // Antes de volver a cumplir el umbral no puede haber excursión externa.
    const until = now + 950;
    while (now < until) {
      const s = step(controller, now, 16, ctx());
      now = s.now;
      frame = s.frame;
      expect(frame.targetMode).not.toBe("explore");
    }
  });

  it("escribir la mantiene en casa aunque pase el tiempo", () => {
    const env = makeEnv();
    const controller = new RoamController({
      rng: seededRng(8),
      now: 0,
      exploreIdleMs: 1000,
    });
    controller.setEnvironment(env);
    let now = 0;
    let frame = controller.update(0, ctx());
    for (let i = 0; i < 600 && !frame.moving; i++) {
      const s = step(controller, now, 16, ctx());
      now = s.now;
      frame = s.frame;
    }
    expect(frame.moving).toBe(true);

    const writingCtx = ctx({ writing: true });
    for (let i = 0; i < 1200; i++) {
      const s = step(controller, now, 16, writingCtx);
      now = s.now;
      frame = s.frame;
      if (i > 200) {
        expect(frame.phase).toBe("home");
        expect(frame.x).toBe(env.home.x);
        expect(frame.y).toBe(env.home.y);
      }
    }
    expect(frame.phase).toBe("home");
  });

  it("ocultar la pestaña congela el movimiento", () => {
    const env = makeEnv();
    const controller = new RoamController({ rng: seededRng(13), now: 0 });
    controller.setEnvironment(env);
    let now = 0;
    let frame = controller.update(0, ctx());
    for (let i = 0; i < 600 && !frame.moving; i++) {
      const s = step(controller, now, 16, ctx());
      now = s.now;
      frame = s.frame;
    }
    expect(frame.moving).toBe(true);
    const frozen = controller.update(now + 500, ctx({ hidden: true }));
    expect(frozen.x).toBe(frame.x);
    expect(frozen.y).toBe(frame.y);
    const frozen2 = controller.update(now + 2500, ctx({ hidden: true }));
    expect(frozen2.x).toBe(frame.x);
    expect(frozen2.y).toBe(frame.y);
  });

  it("al reducir movimiento vuelve inmediatamente a casa", () => {
    const env = makeEnv();
    const controller = new RoamController({ rng: seededRng(17), now: 0 });
    controller.setEnvironment(env);
    let now = 0;
    let frame = controller.update(0, ctx());
    for (let i = 0; i < 600 && !frame.moving; i++) {
      const s = step(controller, now, 16, ctx());
      now = s.now;
      frame = s.frame;
    }
    expect(frame.moving).toBe(true);
    frame = controller.update(now + 16, ctx({ reducedMotion: true }));
    expect(frame.phase).toBe("home");
    expect(frame.x).toBe(env.home.x);
    expect(frame.y).toBe(env.home.y);
    expect(frame.vx).toBe(0);
    expect(frame.vy).toBe(0);
  });
});

describe("RoamController: límites, resize y movimiento", () => {
  it("al cambiar la geometría vuelve a casa y respeta los nuevos límites", () => {
    const env = makeEnv();
    const controller = new RoamController({
      rng: seededRng(4),
      now: 0,
      exploreIdleMs: 1000,
    });
    controller.setEnvironment(env);
    let now = 0;
    let frame = controller.update(0, ctx());
    for (let i = 0; i < 1000 && !(frame.phase === "move" && frame.targetMode === "explore"); i++) {
      const s = step(controller, now, 16, ctx());
      now = s.now;
      frame = s.frame;
    }
    expect(frame.phase).toBe("move");

    const smaller = makeEnv({
      viewport: { width: 420, height: 500 },
      home: { x: 20, y: 120 },
      local: { x: 10, y: 40, width: 390, height: 380 },
      obstacles: [],
    });
    controller.setEnvironment(smaller);
    const next = step(controller, now, 16, ctx());
    now = next.now;
    frame = next.frame;
    expect(frame.phase).toBe("return");
    expect(frame.x).toBeGreaterThanOrEqual(ROAM_MARGIN - 0.01);
    expect(frame.x + smaller.actor.width).toBeLessThanOrEqual(
      smaller.viewport.width - ROAM_MARGIN + 0.01,
    );
    expect(frame.y).toBeGreaterThanOrEqual(ROAM_MARGIN - 0.01);
    expect(frame.y + smaller.actor.height).toBeLessThanOrEqual(
      smaller.viewport.height - ROAM_MARGIN + 0.01,
    );

    for (let i = 0; i < 1000 && frame.phase !== "home"; i++) {
      const s = step(controller, now, 16, ctx());
      now = s.now;
      frame = s.frame;
    }
    expect(frame.phase).toBe("home");
    expect(frame.x).toBe(smaller.home.x);
    expect(frame.y).toBe(smaller.home.y);
  });

  it("un dt enorme no teletransporta a Meli", () => {
    const env = makeEnv();
    const controller = new RoamController({
      rng: seededRng(6),
      now: 0,
      exploreIdleMs: 1000,
    });
    controller.setEnvironment(env);
    let now = 0;
    let frame = controller.update(0, ctx());
    for (let i = 0; i < 1000 && !frame.moving; i++) {
      const s = step(controller, now, 16, ctx());
      now = s.now;
      frame = s.frame;
    }
    expect(frame.moving).toBe(true);
    const before = { x: frame.x, y: frame.y };
    const jumped = controller.update(now + 60_000, ctx());
    const moved = Math.hypot(jumped.x - before.x, jumped.y - before.y);
    expect(moved).toBeLessThanOrEqual(720 * 0.05 + 0.01);
  });

  it("expone velocidad de traslación solo mientras camina y es finita", () => {
    const env = makeEnv();
    const controller = new RoamController({
      rng: seededRng(12),
      now: 0,
      exploreIdleMs: 1000,
    });
    controller.setEnvironment(env);
    let now = 0;
    let frame = controller.update(0, ctx());
    let maxSpeed = 0;
    let movingFrames = 0;
    for (let i = 0; i < 1500; i++) {
      const s = step(controller, now, 16, ctx());
      now = s.now;
      frame = s.frame;
      expect(Number.isFinite(frame.vx)).toBe(true);
      expect(Number.isFinite(frame.vy)).toBe(true);
      const speed = Math.hypot(frame.vx, frame.vy);
      if (frame.moving) {
        movingFrames += 1;
        maxSpeed = Math.max(maxSpeed, speed);
      } else {
        expect(speed).toBe(0);
      }
    }
    expect(movingFrames).toBeGreaterThan(10);
    expect(maxSpeed).toBeGreaterThan(60);
    expect(maxSpeed).toBeLessThanOrEqual(720);
  });

  it("si el destino queda detrás gira en el sitio y nunca camina hacia atrás", () => {
    const env = makeEnv();
    // 1) dwell de casa, 2) x local=80, 3) y local=200 (arriba de casa)
    const controller = new RoamController({
      rng: queueRng([0.2, 0.5, 0.0]),
      now: 0,
    });
    controller.setEnvironment(env);
    let now = 0;
    let frame = controller.update(0, ctx());
    for (let i = 0; i < 400 && frame.phase !== "move"; i++) {
      const s = step(controller, now, 16, ctx());
      now = s.now;
      frame = s.frame;
    }
    expect(frame.phase).toBe("move");
    expect(frame.speed).toBe(0);

    let prevX = frame.x;
    let prevY = frame.y;
    let sawTurning = false;
    let maxSpeed = 0;
    let minDot = 1;
    for (let i = 0; i < 500; i++) {
      const s = step(controller, now, 16, ctx());
      now = s.now;
      frame = s.frame;
      maxSpeed = Math.max(maxSpeed, frame.speed);
      if (frame.turning) {
        sawTurning = true;
        expect(frame.speed).toBeLessThan(12);
      }
      const dx = frame.x - prevX;
      const dy = frame.y - prevY;
      const stepLen = Math.hypot(dx, dy);
      if (stepLen > 0.01) {
        const facingX = Math.sin(frame.heading);
        const facingY = Math.cos(frame.heading);
        const dot = (dx * facingX + dy * facingY) / stepLen;
        minDot = Math.min(minDot, dot);
      }
      prevX = frame.x;
      prevY = frame.y;
      if (frame.phase === "dwell") break;
    }
    expect(sawTurning).toBe(true);
    expect(maxSpeed).toBeGreaterThan(50);
    expect(minDot).toBeGreaterThan(0.999);
    expect(frame.phase).toBe("dwell");
    // en la pausa gira para volver a mirar al frente
    for (let i = 0; i < 120 && Math.abs(frame.heading) > 0.1; i++) {
      const s = step(controller, now, 16, ctx());
      now = s.now;
      frame = s.frame;
    }
    expect(Math.abs(frame.heading)).toBeLessThan(0.15);
  });

  it("al llegar a casa se orienta de frente antes de sentarse", () => {
    const env = makeEnv();
    const controller = new RoamController({
      rng: queueRng([0.2, 0.0, 0.1]),
      now: 0,
      exploreIdleMs: 800,
    });
    controller.setEnvironment(env);
    let now = 0;
    let frame = controller.update(0, ctx());
    for (let i = 0; i < 1600 && frame.phase !== "move"; i++) {
      const s = step(controller, now, 16, ctx());
      now = s.now;
      frame = s.frame;
    }
    expect(frame.phase).toBe("move");
    for (let i = 0; i < 300 && frame.phase !== "dwell"; i++) {
      const s = step(controller, now, 16, ctx());
      now = s.now;
      frame = s.frame;
    }
    expect(frame.phase).toBe("dwell");
    for (let i = 0; i < 3000 && frame.phase !== "home"; i++) {
      const s = step(controller, now, 16, ctx());
      now = s.now;
      frame = s.frame;
      if (frame.phase === "settle") {
        expect(frame.speed).toBe(0);
        expect(frame.active).toBe(true);
      }
    }
    expect(frame.phase).toBe("home");
    expect(frame.heading).toBe(0);
    expect(frame.active).toBe(false);
    expect(frame.x).toBe(env.home.x);
    expect(frame.y).toBe(env.home.y);
  });

  it("es determinista con la misma semilla", () => {
    const env = makeEnv();
    const a = new RoamController({ rng: seededRng(99), now: 0 });
    const b = new RoamController({ rng: seededRng(99), now: 0 });
    a.setEnvironment(env);
    b.setEnvironment(env);
    let now = 0;
    let fa = a.update(0, ctx());
    let fb = b.update(0, ctx());
    for (let i = 0; i < 1800; i++) {
      const sa = step(a, now, 16, ctx());
      const sb = step(b, now, 16, ctx());
      now = sa.now;
      fa = sa.frame;
      fb = sb.frame;
      expect(fb.phase).toBe(fa.phase);
      expect(fb.mode).toBe(fa.mode);
      expect(fb.targetMode).toBe(fa.targetMode);
      expect(fb.x).toBeCloseTo(fa.x, 6);
      expect(fb.y).toBeCloseTo(fa.y, 6);
    }
  });
});
