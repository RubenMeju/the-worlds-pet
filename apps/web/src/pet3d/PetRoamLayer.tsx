import { useLayoutEffect, useRef, type ReactNode, type RefObject } from "react";
import { createPortal } from "react-dom";
import type { PersonalityBands } from "./expressions.js";
import type { PetAction } from "./PetViewport.js";
import {
  ROAM_MARGIN,
  RoamController,
  type RoamContext,
  type RoamEnvironment,
  type RoamFrame,
  type Rect,
} from "./roaming.js";
import { ZERO_LOCOMOTION, type LocomotionRef } from "./locomotion.js";
import "./roaming.css";

interface PetRoamLayerProps {
  anchorRef: RefObject<HTMLDivElement | null>;
  action: PetAction;
  energy: number;
  personality?: PersonalityBands;
  moodKey?: string | null;
  /** Canal por frame hacia el canvas 3D para animar el caminar. */
  locomotionRef?: LocomotionRef;
  children: ReactNode;
}

const OBSTACLE_SELECTOR = [
  "button",
  "a[href]",
  "input",
  "textarea",
  "select",
  "summary",
  "[contenteditable='true']",
  ".composer-panel",
  ".care-panel",
  ".info-panel",
].join(",");

const SOFT_OBSTACLE_SELECTOR = ".transcript-panel";

const MEASURE_INTERVAL_MS = 900;
const POINTER_MOVE_THROTTLE_MS = 250;

function nowMs(): number {
  return typeof performance !== "undefined" ? performance.now() : Date.now();
}

function isWriting(): boolean {
  const active = document.activeElement;
  if (active instanceof HTMLElement) {
    const tag = active.tagName;
    if (tag === "INPUT" || tag === "TEXTAREA" || active.isContentEditable) {
      return true;
    }
  }
  return document.querySelector("details[open]") !== null;
}

function collectRects(selector: string): Rect[] {
  const obstacles: Rect[] = [];
  const nodes = document.querySelectorAll<HTMLElement>(selector);
  for (const node of nodes) {
    const rect = node.getBoundingClientRect();
    if (rect.width < 1 || rect.height < 1) continue;
    obstacles.push({
      x: rect.left,
      y: rect.top,
      width: rect.width,
      height: rect.height,
    });
  }
  return obstacles;
}

/**
 * Capa de locomoción en pantalla. Portal a `<body>` para que Meli pueda salir
 * de su columna sin que la recorte el layout; el canvas 3D se monta una sola
 * vez dentro del actor y solo se traslada el wrapper con `transform`.
 */
export function PetRoamLayer({
  anchorRef,
  action,
  energy,
  personality,
  moodKey,
  locomotionRef,
  children,
}: PetRoamLayerProps) {
  const actorRef = useRef<HTMLDivElement>(null);
  const shadowRef = useRef<HTMLSpanElement>(null);
  const latest = useRef({ action, energy, personality, moodKey });
  latest.current = { action, energy, personality, moodKey };

  useLayoutEffect(() => {
    const anchorNode = anchorRef.current;
    const actorNode = actorRef.current;
    const shadowNode = shadowRef.current;
    if (!anchorNode || !actorNode || !shadowNode) return;
    const anchor = anchorNode;
    const actor = actorNode;
    const shadow = shadowNode;

    let disposed = false;
    let rafId: number | null = null;
    let intervalId: number | null = null;
    let lastMeasure = -Infinity;
    let lastPointerMove = -Infinity;
    let actorWidth = 0;
    let actorHeight = 0;
    let sceneEl: HTMLElement | null = null;

    const motionQuery = window.matchMedia("(prefers-reduced-motion: reduce)");
    let reducedMotion = motionQuery.matches;

    const controller = new RoamController({ now: nowMs() });

    function measure(now: number): void {
      const rect = anchor.getBoundingClientRect();
      if (rect.width < 2 || rect.height < 2) return;

      sceneEl = anchor.closest<HTMLElement>(".pet-scene");
      const sceneRect = sceneEl?.getBoundingClientRect() ?? rect;
      actorWidth = rect.width;
      actorHeight = rect.height;

      actor.style.width = `${rect.width}px`;
      actor.style.height = `${rect.height}px`;

      const env: RoamEnvironment = {
        viewport: {
          width: window.innerWidth,
          height: window.innerHeight,
        },
        home: { x: rect.left, y: rect.top },
        actor: { width: rect.width, height: rect.height },
        local: {
          x: sceneRect.left,
          y: sceneRect.top,
          width: sceneRect.width,
          height: sceneRect.height,
        },
        obstacles: collectRects(OBSTACLE_SELECTOR),
        softObstacles: collectRects(SOFT_OBSTACLE_SELECTOR),
        margin: ROAM_MARGIN,
      };
      controller.setEnvironment(env);
      lastMeasure = now;
      actor.classList.add("is-ready");
    }

    function applyFrame(frame: RoamFrame): void {
      actor.style.transform = `translate3d(${frame.x.toFixed(2)}px, ${frame.y.toFixed(2)}px, 0)`;

      const shadowOpacity =
        frame.away > 0.01 ? Math.min(0.55, 0.16 + frame.away * 0.32) : 0;
      shadow.style.opacity = shadowOpacity.toFixed(3);

      if (locomotionRef) {
        const sig = locomotionRef.current;
        sig.active = frame.active;
        sig.standingUp = frame.standingUp;
        sig.heading = frame.heading;
        sig.speed = frame.speed;
        sig.vx = frame.vx;
        sig.vy = frame.vy;
        sig.turning = frame.turning;
        sig.turnDir = frame.turnDir;
        sig.actorWidth = actorWidth;
        sig.actorHeight = actorHeight;
      }

      if (sceneEl) {
        sceneEl.classList.toggle("pet-is-away", frame.away > 0.08);
      }
    }

    function context(): RoamContext {
      return {
        action: latest.current.action,
        energy: latest.current.energy,
        personality: latest.current.personality,
        moodKey: latest.current.moodKey,
        reducedMotion,
        writing: isWriting(),
        hidden: document.hidden,
      };
    }

    function tick(): void {
      if (disposed) return;
      const now = nowMs();
      if (now - lastMeasure > MEASURE_INTERVAL_MS) {
        measure(now);
      }
      const frame = controller.update(now, context());
      applyFrame(frame);
      if (frame.moving) {
        if (rafId == null) {
          rafId = window.requestAnimationFrame(onAnimationFrame);
        }
      } else if (rafId != null) {
        window.cancelAnimationFrame(rafId);
        rafId = null;
      }
    }

    function onAnimationFrame(): void {
      rafId = null;
      tick();
    }

    function markActivity(): void {
      const interrupted = controller.notifyActivity(nowMs());
      if (interrupted && rafId == null && !document.hidden) {
        tick();
      }
    }

    function onPointerMove(): void {
      const now = nowMs();
      if (now - lastPointerMove < POINTER_MOVE_THROTTLE_MS) return;
      lastPointerMove = now;
      markActivity();
    }

    function onResize(): void {
      if (disposed) return;
      measure(nowMs());
      tick();
    }

    function onVisibility(): void {
      if (disposed) return;
      if (document.hidden) {
        if (rafId != null) {
          window.cancelAnimationFrame(rafId);
          rafId = null;
        }
        return;
      }
      const now = nowMs();
      controller.notifyActivity(now);
      measure(now);
      tick();
    }

    function onMotionPreference(): void {
      reducedMotion = motionQuery.matches;
      if (!disposed) tick();
    }

    // Arranque: medir antes de pintar, aplicar posición de casa y arrancar
    // el latido lento que gestiona descansos (rAF solo mientras se mueve).
    const startNow = nowMs();
    measure(startNow);
    tick();
    intervalId = window.setInterval(() => {
      if (disposed || document.hidden || rafId != null) return;
      tick();
    }, 250);

    window.addEventListener("pointerdown", markActivity, { passive: true });
    window.addEventListener("pointermove", onPointerMove, { passive: true });
    window.addEventListener("keydown", markActivity);
    window.addEventListener("wheel", markActivity, { passive: true });
    window.addEventListener("input", markActivity, { passive: true });
    window.addEventListener("touchstart", markActivity, { passive: true });
    window.addEventListener("resize", onResize);
    document.addEventListener("focusin", markActivity);
    document.addEventListener("visibilitychange", onVisibility);
    motionQuery.addEventListener("change", onMotionPreference);
    window.visualViewport?.addEventListener("resize", onResize);

    const resizeObserver = new ResizeObserver(onResize);
    resizeObserver.observe(anchor);
    if (sceneEl) resizeObserver.observe(sceneEl);

    return () => {
      disposed = true;
      if (intervalId != null) window.clearInterval(intervalId);
      if (rafId != null) window.cancelAnimationFrame(rafId);
      window.removeEventListener("pointerdown", markActivity);
      window.removeEventListener("pointermove", onPointerMove);
      window.removeEventListener("keydown", markActivity);
      window.removeEventListener("wheel", markActivity);
      window.removeEventListener("input", markActivity);
      window.removeEventListener("touchstart", markActivity);
      window.removeEventListener("resize", onResize);
      document.removeEventListener("focusin", markActivity);
      document.removeEventListener("visibilitychange", onVisibility);
      motionQuery.removeEventListener("change", onMotionPreference);
      window.visualViewport?.removeEventListener("resize", onResize);
      resizeObserver.disconnect();
      sceneEl?.classList.remove("pet-is-away");
      if (locomotionRef) {
        Object.assign(locomotionRef.current, ZERO_LOCOMOTION);
      }
    };
  }, [anchorRef, locomotionRef]);

  return createPortal(
    <div className="pet-roam-layer" aria-hidden="true">
      <div className="pet-roam-actor" ref={actorRef}>
        <span className="pet-roam-shadow" ref={shadowRef} />
        {children}
      </div>
    </div>,
    document.body,
  );
}
