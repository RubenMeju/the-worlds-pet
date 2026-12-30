import { useEffect, useRef } from "react";
import * as THREE from "three";
import { GLTFLoader } from "three/examples/jsm/loaders/GLTFLoader.js";
import {
  REACTIONS,
  REACTION_FOR_ACTION,
  type PersonalityBands,
  type PetCreature,
  type ReactionSpec,
} from "./expressions.js";
import {
  BlinkTimer,
  ambientGaze,
  blendPose,
  composeMorphWeights,
  reactionEnvelope,
  resolveGesture,
  restrictToCapabilities,
  smoothWeights,
  speechMouth,
} from "./rig.js";
import { speechLevelAt } from "./speech.js";
import type { PostFxPipeline } from "./postfx.js";
import type { PetAction } from "./PetViewport.js";

interface PetCanvas3DProps {
  creature: PetCreature;
  action: PetAction;
  personality?: PersonalityBands;
  onReady?: () => void;
  onError?: () => void;
}

const TARGET_HEIGHT = 2.2;

/** Post-proceso WebGL (bloom): apagado por defecto; `?fx=1` o VITE_PET_POSTFX=1. */
function postFxRequested(): boolean {
  const env = (import.meta as { env?: Record<string, string | undefined> }).env;
  if (env?.VITE_PET_POSTFX === "1") return true;
  return (
    typeof window !== "undefined" &&
    new URLSearchParams(window.location.search).get("fx") === "1"
  );
}

/** Halo radial suave para el orbe de Meli (textura procedural en canvas). */
function makeOrbGlowTexture(): THREE.CanvasTexture {
  const canvas = document.createElement("canvas");
  canvas.width = 256;
  canvas.height = 256;
  const ctx = canvas.getContext("2d");
  if (ctx) {
    const g = ctx.createRadialGradient(128, 128, 0, 128, 128, 128);
    g.addColorStop(0, "rgba(255, 235, 180, 0.30)");
    g.addColorStop(0.28, "rgba(255, 200, 105, 0.42)");
    g.addColorStop(0.58, "rgba(255, 160, 65, 0.20)");
    g.addColorStop(1, "rgba(255, 140, 50, 0)");
    ctx.fillStyle = g;
    ctx.fillRect(0, 0, 256, 256);
  }
  const tex = new THREE.CanvasTexture(canvas);
  tex.colorSpace = THREE.SRGBColorSpace;
  return tex;
}

/**
 * Canvas WebGL (Three.js vanilla) para una única criatura GLB.
 *
 * Los modelos no traen clips: la "vida" se compone por capas (ver rig.ts):
 * (a) gesto sostenido del estado (`GESTURES`), (b) reacción transitoria al
 * entrar (`REACTIONS`, p. ej. sorpresa al aprender), (c) parpadeo temporizado
 * superpuesto sin duplicar párpado ya cerrado y (d) respiración/salto/
 * inclinación de la raíz. Los morphs se limitan a los que la criatura declara
 * (y el GLB contiene): sin rig facial, el gesto degrada a solo movimiento
 * procedural. Nada de eso inventa huesos ni controles que el modelo no tenga.
 */
export function PetCanvas3D({ creature, action, personality, onReady, onError }: PetCanvas3DProps) {
  const mountRef = useRef<HTMLDivElement>(null);
  const actionRef = useRef(action);
  const personalityRef = useRef(personality);
  const readyRef = useRef(onReady);
  const errorRef = useRef(onError);

  useEffect(() => {
    actionRef.current = action;
  }, [action]);
  useEffect(() => {
    personalityRef.current = personality;
  }, [personality]);
  useEffect(() => {
    readyRef.current = onReady;
    errorRef.current = onError;
  }, [onReady, onError]);

  useEffect(() => {
    const mount = mountRef.current;
    if (!mount) return;

    let cancelled = false;
    let raf = 0;
    let resizeObserver: ResizeObserver | undefined;
    let renderer: THREE.WebGLRenderer | undefined;
    let pivot: THREE.Group | undefined;
    let postFx: PostFxPipeline | undefined;
    const disposables: Array<{ dispose: () => void }> = [];

    const reducedMotion =
      typeof window !== "undefined" &&
      window.matchMedia("(prefers-reduced-motion: reduce)").matches;

    // Pesos de morph actuales (nombre -> valor), interpolados por frame.
    const weights: Record<string, number> = {};
    const morphMeshes: Array<{
      influences: number[];
      dictionary: Record<string, number>;
    }> = [];
    const availableMorphs = new Set<string>();
    const blinkTimer = new BlinkTimer();

    let actionSince = performance.now();
    let lastAction: PetAction = actionRef.current;
    let reaction: ReactionSpec | undefined;
    let reactionStart = actionSince;

    // Rig de cámara cinematográfico: encuadre héroe en ligero contrapicado,
    // con deriva orgánica y parallax de puntero (desactivables por reduced-motion).
    let cameraBase = { x: 0, y: TARGET_HEIGHT * 0.54, z: 4, lookY: TARGET_HEIGHT * 0.52 };
    let pointerTargetX = 0;
    let pointerTargetY = 0;
    let pointerX = 0;
    let pointerY = 0;
    const onPointerMove = (event: PointerEvent) => {
      pointerTargetX = (event.clientX / Math.max(window.innerWidth, 1)) * 2 - 1;
      pointerTargetY = (event.clientY / Math.max(window.innerHeight, 1)) * 2 - 1;
    };
    window.addEventListener("pointermove", onPointerMove, { passive: true });

    const fitCamera = (camera: THREE.PerspectiveCamera, aspect: number) => {
      const vFov = THREE.MathUtils.degToRad(camera.fov);
      const hTan = Math.tan(vFov / 2) * aspect;
      // Meli ocupa ~88 % del alto (protagonista), con aire para la antena y
      // la plataforma; cámara a media altura mirando ligeramente hacia arriba.
      const distForHeight = TARGET_HEIGHT / 2 / Math.tan(vFov / 2) / 0.88;
      const distForWidth = 1.45 / 2 / hTan / 0.88;
      const dist = Math.max(distForHeight, distForWidth);
      cameraBase = {
        x: 0,
        y: TARGET_HEIGHT * 0.54,
        z: dist,
        lookY: TARGET_HEIGHT * 0.52,
      };
      camera.position.set(cameraBase.x, cameraBase.y, cameraBase.z);
      camera.lookAt(0, cameraBase.lookY, 0);
    };

    interface OrbRig {
      point: THREE.Vector3;
      glowOuter: THREE.Sprite;
      glowInner: THREE.Sprite;
      light: THREE.PointLight;
      material?: THREE.MeshPhysicalMaterial;
      sparks: Array<{
        sprite: THREE.Sprite;
        angle: number;
        radius: number;
        speed: number;
        phase: number;
      }>;
    }
    let orbRig: OrbRig | undefined;

    const start = async () => {
      renderer = new THREE.WebGLRenderer({ antialias: true, alpha: true });
      renderer.setPixelRatio(Math.min(window.devicePixelRatio, 2));
      renderer.shadowMap.enabled = true;
      renderer.shadowMap.type = THREE.PCFShadowMap;
      // Neutral conserva la saturación pastel de Meli (ACES la lavaba a gris
      // en las zonas iluminadas: cabeza, bufanda y orejas).
      renderer.toneMapping = THREE.NeutralToneMapping;
      renderer.toneMappingExposure = 1.12;
      renderer.domElement.setAttribute("aria-hidden", "true");
      mount.appendChild(renderer.domElement);

      const scene = new THREE.Scene();
      const camera = new THREE.PerspectiveCamera(35, 1, 0.1, 100);

      // Rig de luces cinematográfico: ambiente frío bajo, key cálida frontal
      // (lado del orbe), fill azul suave y dos rim lights (cálida + fría)
      // para despegar el peluche del cielo nocturno.
      scene.add(new THREE.HemisphereLight(0x8fa6ff, 0x2a1a4a, 0.62));
      const key = new THREE.DirectionalLight(0xffe0bd, 2.15);
      key.position.set(1.7, 4.8, 3.5);
      key.castShadow = true;
      key.shadow.mapSize.set(1024, 1024);
      key.shadow.camera.left = -2.2;
      key.shadow.camera.right = 2.2;
      key.shadow.camera.top = 3.2;
      key.shadow.camera.bottom = -1;
      key.shadow.radius = 5;
      key.shadow.bias = -0.0005;
      scene.add(key);
      const fill = new THREE.DirectionalLight(0x7fa8ff, 0.52);
      fill.position.set(-3.2, 2.4, 2.4);
      scene.add(fill);
      const rimWarm = new THREE.DirectionalLight(0xffc48a, 1.45);
      rimWarm.position.set(2.1, 3.1, -3.0);
      scene.add(rimWarm);
      const rimCool = new THREE.DirectionalLight(0x86b8ff, 0.82);
      rimCool.position.set(-2.6, 2.6, -2.4);
      scene.add(rimCool);

      // Sombra de contacto + charco cálido del orbe en el suelo.
      const ground = new THREE.Mesh(
        new THREE.CircleGeometry(3.2, 40),
        new THREE.ShadowMaterial({ color: 0x06031a, opacity: 0.3 }),
      );
      ground.rotation.x = -Math.PI / 2;
      ground.receiveShadow = true;
      scene.add(ground);
      disposables.push(ground.geometry, ground.material as THREE.Material);

      const gltf = await new GLTFLoader().loadAsync(creature.url);
      if (cancelled) return;

      const model = gltf.scene;
      // Normalizar: centrar en x/z, suelo en y=0, altura uniforme. El
      // frente del modelo mira a +Z (boca y ojos), la cámara va en +Z.
      // Medición precisa con los morphs a cero: la caja por defecto incluye
      // los extremos de los morph targets e inflaría el tamaño real.
      model.traverse((obj) => {
        if (obj instanceof THREE.Mesh && obj.morphTargetInfluences) {
          obj.morphTargetInfluences.fill(0);
        }
      });
      const box = new THREE.Box3().setFromObject(model, true);
      const size = box.getSize(new THREE.Vector3());
      const center = box.getCenter(new THREE.Vector3());
      model.position.set(-center.x, -box.min.y, -center.z);
      const inner = new THREE.Group();
      inner.add(model);

      // Orbe de Meli: faro cálido con halo multicapa, luz local y chispas
      // orbitales que reaccionan al estado (escuchar/pensar/aprender).
      const orbMesh = model.getObjectByName("PipV4_Orb");
      if (orbMesh instanceof THREE.Mesh) {
        const orbMat = orbMesh.material as THREE.MeshPhysicalMaterial;
        if (orbMat.name === "PipV4_Mat_Orb") {
          orbMat.emissive.setRGB(1.0, 0.42, 0.06);
          orbMat.emissiveIntensity = 1.45;
        }
        const orbPoint = new THREE.Box3()
          .setFromObject(orbMesh)
          .getCenter(new THREE.Vector3());
        const glowTex = makeOrbGlowTexture();
        disposables.push(glowTex);
        const makeGlow = (scale: number, opacity: number, color: number) => {
          const sprite = new THREE.Sprite(
            new THREE.SpriteMaterial({
              map: glowTex,
              color,
              blending: THREE.AdditiveBlending,
              depthWrite: false,
              transparent: true,
              opacity,
            }),
          );
          sprite.position.copy(orbPoint);
          sprite.scale.setScalar(scale);
          inner.add(sprite);
          disposables.push(sprite.material);
          return sprite;
        };
        const glowOuter = makeGlow(0.95, 0.55, 0xffb96b);
        const glowInner = makeGlow(0.42, 0.85, 0xffe4b0);
        const orbLight = new THREE.PointLight(0xffb35c, 5.0, 3.0, 2);
        orbLight.position.copy(orbPoint);
        inner.add(orbLight);
        const sparks: OrbRig["sparks"] = [];
        for (let i = 0; i < 7; i++) {
          const mat = new THREE.SpriteMaterial({
            map: glowTex,
            color: i % 2 ? 0xfff1c9 : 0xffd08a,
            blending: THREE.AdditiveBlending,
            depthWrite: false,
            transparent: true,
            opacity: 0,
          });
          const sp = new THREE.Sprite(mat);
          sp.position.copy(orbPoint);
          sp.scale.setScalar(0.06 + (i % 3) * 0.022);
          inner.add(sp);
          disposables.push(mat);
          sparks.push({
            sprite: sp,
            angle: (i / 7) * Math.PI * 2,
            radius: 0.11 + (i % 4) * 0.035,
            speed: 0.55 + (i % 3) * 0.35,
            phase: i * 1.3,
          });
        }
        orbRig = {
          point: orbPoint.clone(),
          glowOuter,
          glowInner,
          light: orbLight,
          material: orbMat.name === "PipV4_Mat_Orb" ? orbMat : undefined,
          sparks,
        };
      }

      pivot = new THREE.Group();
      pivot.add(inner);
      const scale = TARGET_HEIGHT / Math.max(size.y, 0.001);
      pivot.scale.setScalar(scale);
      scene.add(pivot);

      const declaredMorphs = new Set(creature.morphs);
      model.traverse((obj) => {
        if (obj instanceof THREE.Mesh) {
          obj.castShadow = true;
          const dict = obj.morphTargetDictionary;
          const influences = obj.morphTargetInfluences;
          if (dict && influences) {
            morphMeshes.push({ influences, dictionary: dict });
            for (const name of Object.keys(dict)) {
              if (declaredMorphs.has(name)) availableMorphs.add(name);
            }
          }
        }
      });

      const resize = () => {
        const w = mount.clientWidth || 1;
        const h = mount.clientHeight || 1;
        renderer?.setSize(w, h, false);
        camera.aspect = w / h;
        fitCamera(camera, camera.aspect);
        camera.updateProjectionMatrix();
        postFx?.setSize(w, h);
      };
      resize();
      resizeObserver = new ResizeObserver(resize);
      resizeObserver.observe(mount);

      // Post-proceso WebGL opcional (bloom), cargado en diferido solo si se
      // pide; si falla o no está activo se sigue usando renderer.render.
      if (postFxRequested()) {
        void import("./postfx.js")
          .then((mod) => mod.createPostFx(renderer!, scene, camera))
          .then((pipeline) => {
            if (cancelled) {
              pipeline.dispose();
              return;
            }
            postFx = pipeline;
            resize();
          })
          .catch(() => {
            postFx = undefined;
          });
      }

      const startNow = performance.now();
      let lastNow = startNow;
      let announced = false;
      const tick = () => {
        if (cancelled || !renderer || !pivot) return;
        raf = requestAnimationFrame(tick);
        const now = performance.now();
        const dt = Math.min((now - lastNow) / 1000, 0.05);
        lastNow = now;
        const t = (now - startNow) / 1000;
        const currentAction = actionRef.current;
        if (currentAction !== lastAction) {
          lastAction = currentAction;
          actionSince = now;
          const reactionId = REACTION_FOR_ACTION[currentAction];
          reaction = reactionId ? REACTIONS[reactionId] : undefined;
          reactionStart = now;
        }

        // Dirección de cámara: deriva lenta + parallax de puntero. Con
        // reduced-motion queda fija en el encuadre héroe.
        if (!reducedMotion) {
          pointerX += (pointerTargetX - pointerX) * (1 - Math.exp(-dt * 2.5));
          pointerY += (pointerTargetY - pointerY) * (1 - Math.exp(-dt * 2.5));
          camera.position.x = cameraBase.x + Math.sin(t * 0.24) * 0.045 + pointerX * 0.07;
          camera.position.y = cameraBase.y + Math.sin(t * 0.33 + 0.6) * 0.02 - pointerY * 0.03;
          camera.lookAt(0, cameraBase.lookY, 0);
        }

        // Fuego del orbe: pulso, intensidad y chispas orbitales según estado.
        if (orbRig) {
          const energy =
            currentAction === "learn"
              ? 1.7
              : currentAction === "play"
                ? 1.45
                : currentAction === "happy" || currentAction === "affection"
                  ? 1.35
                  : currentAction === "thinking"
                    ? 1.3
                    : currentAction === "listening"
                      ? 1.2
                      : currentAction === "eat"
                        ? 1.1
                        : currentAction === "sleep"
                          ? 0.55
                          : currentAction === "error"
                            ? 0.62
                            : 1;
          const speed =
            currentAction === "thinking"
              ? 4.4
              : currentAction === "learn"
                ? 5.4
                : currentAction === "play"
                  ? 4.6
                  : currentAction === "sleep"
                    ? 0.8
                    : 2.1;
          const pulse = reducedMotion ? 0.55 : 0.5 + 0.5 * Math.sin(t * speed);
          const sinceAction = (now - actionSince) / 1000;
          const burst =
            currentAction === "learn" ||
            currentAction === "play" ||
            currentAction === "affection"
              ? Math.exp(-sinceAction * 1.3)
              : 0;
          orbRig.glowOuter.scale.setScalar(0.9 * energy * (0.9 + pulse * 0.25) + burst * 0.6);
          orbRig.glowOuter.material.opacity = Math.min(
            0.88,
            0.42 * energy + pulse * 0.18 + burst * 0.3,
          );
          orbRig.glowInner.scale.setScalar(0.42 * energy * (0.9 + pulse * 0.3) + burst * 0.25);
          orbRig.glowInner.material.opacity = Math.min(1, 0.78 + pulse * 0.18);
          orbRig.light.intensity = (4.6 + pulse * 1.8) * energy + burst * 6;
          if (orbRig.material) {
            orbRig.material.emissiveIntensity = 1.25 + pulse * 0.55 + burst * 1.2;
          }
          for (const spark of orbRig.sparks) {
            const a =
              spark.angle +
              t * spark.speed * (currentAction === "thinking" ? 1.9 : 1) +
              burst * 4;
            const r =
              spark.radius * (1 + burst * 2) * (0.8 + 0.25 * Math.sin(t * 1.3 + spark.phase));
            spark.sprite.position.set(
              orbRig.point.x + Math.cos(a) * r,
              orbRig.point.y + Math.sin(a) * r * 0.8 + burst * 0.15,
              orbRig.point.z + 0.04 + Math.sin(t * 2 + spark.phase) * 0.02,
            );
            const twinkle = Math.max(0, Math.sin(t * 1.7 + spark.phase)) ** 3;
            spark.sprite.material.opacity = reducedMotion
              ? 0
              : (0.18 + twinkle * 0.55) * Math.min(1, energy * 0.8 + burst);
          }
        }

        const gesture = resolveGesture(currentAction, {
          personality: personalityRef.current,
        });
        let target: Record<string, number> = gesture.face;
        let reactionAmount = 0;
        if (reaction) {
          const elapsed = now - reactionStart;
          const reactionDuration = reaction.durationMs * gesture.reactionScale;
          if (elapsed >= reactionDuration) {
            reaction = undefined;
          } else {
            reactionAmount = reactionEnvelope(elapsed, reactionDuration);
            target = blendPose(gesture.face, reaction.face, reactionAmount);
          }
        }
        // Deriva ocular ambiental solo si el rig tiene mirada (gaze_*) y no
        // hay movimiento reducido: en idle los ojos pasean despacio; en
        // listening algo menos; en estados con mirada propia no se toca.
        const hasGaze = availableMorphs.has("gaze_left") && availableMorphs.has("gaze_up");
        const drift = !reducedMotion && hasGaze
          ? currentAction === "idle"
            ? 1
            : currentAction === "listening"
              ? 0.45
              : 0
          : 0;
        if (drift > 0) target = ambientGaze(target, t, drift);

        // S1: capa de habla en modo texto/sin TTS. La boca se abre/cierra con
        // un reloj estimado (mismo ritmo que el revelado del transcript); se
        // mezcla sobre la boca del gesto base y no toca ojos/cejas/mirada.
        if (currentAction === "speaking") {
          target = speechMouth(target, speechLevelAt(t, reducedMotion), {
            reducedMotion,
          });
        } else if (currentAction === "eat") {
          // Ciclos de masticación suaves sobre la boca base.
          const chew = 0.35 + 0.35 * (0.5 + 0.5 * Math.sin(t * 7));
          target = speechMouth(target, chew, { reducedMotion });
        }
        smoothWeights(weights, target, dt);

        const blink = reducedMotion ? 0 : blinkTimer.pulse(t);
        const pose = restrictToCapabilities(composeMorphWeights(weights, blink), availableMorphs);

        for (const { influences, dictionary } of morphMeshes) {
          for (const name of Object.keys(dictionary)) {
            const idx = dictionary[name];
            influences[idx] = pose[name] ?? 0;
          }
        }

        const k = 1 - Math.exp(-dt * 7);
        // La inclinación es pose (expresión), no movimiento: se aplica también
        // con prefers-reduced-motion. Solo la oscilación/salto se desactiva.
        // En idle/listening se suma un balanceo de raíz muy leve para que la
        // mascota nunca parezca una estatua. En play/affection/eat hay
        // movimiento procedural propio del cuidado; en sleep solo respira.
        let sway = 0;
        let yawGoal = 0;
        if (!reducedMotion) {
          if (currentAction === "idle" || currentAction === "listening") {
            sway = Math.sin(t * 0.7) * 0.01;
          } else if (currentAction === "play") {
            sway = Math.sin(t * 3.4) * 0.025;
            yawGoal = Math.sin(t * 2.2) * 0.18;
          } else if (currentAction === "eat") {
            sway = Math.sin(t * 7) * 0.018;
          } else if (currentAction === "affection") {
            sway = Math.sin(t * 2.6) * 0.015;
          }
        }
        const tiltGoal = (gesture.body.tilt ?? 0) + sway;
        pivot.rotation.z += (tiltGoal - pivot.rotation.z) * k;
        pivot.rotation.y += (yawGoal - pivot.rotation.y) * k;
        const base = TARGET_HEIGHT / Math.max(size.y, 0.001);
        let scaleY = base;
        let scaleXZ = base;
        let hop = 0;
        if (!reducedMotion) {
          const breatheRate = currentAction === "sleep" ? 0.65 : 1.6;
          const breathe = Math.sin(t * breatheRate);
          scaleXZ = base * (1 - breathe * 0.009);
          scaleY = base * (1 + breathe * (currentAction === "sleep" ? 0.012 : 0.015));
          const hopAmount = gesture.body.hop ?? 0;
          if (hopAmount > 0) {
            const elapsed = (now - actionSince) / 1000;
            hop =
              Math.exp(-elapsed * (currentAction === "eat" || currentAction === "affection" ? 2.2 : 0.9)) *
              Math.abs(Math.sin(t * 5.5)) *
              hopAmount;
          }
          if (currentAction === "play") {
            hop = Math.max(hop, Math.abs(Math.sin(t * 4.2)) * 0.025);
          } else if (currentAction === "affection") {
            hop = Math.max(hop, Math.abs(Math.sin(t * 3)) * 0.012);
          }
          if (reaction && reactionAmount > 0 && (reaction.body.hop ?? 0) > 0) {
            const rElapsed = (now - reactionStart) / 1000;
            hop = Math.max(
              hop,
              reactionAmount *
                (reaction.body.hop ?? 0) *
                gesture.reactionScale *
                Math.abs(Math.sin(rElapsed * 18)),
            );
          }
        }
        pivot.scale.set(scaleXZ, scaleY, scaleXZ);
        pivot.position.y = hop;

        if (postFx) postFx.render();
        else renderer.render(scene, camera);
        if (!announced) {
          announced = true;
          readyRef.current?.();
        }
      };

      tick();
      disposables.push(
        (() => {
          let done = false;
          return {
            dispose: () => {
              if (done) return;
              done = true;
              model.traverse((obj) => {
                if (obj instanceof THREE.Mesh) {
                  obj.geometry.dispose();
                  const mats = Array.isArray(obj.material) ? obj.material : [obj.material];
                  for (const m of mats) m.dispose();
                }
              });
            },
          };
        })(),
      );
    };

    start().catch((error: unknown) => {
      void error;
      if (!cancelled) errorRef.current?.();
    });

    return () => {
      cancelled = true;
      cancelAnimationFrame(raf);
      resizeObserver?.disconnect();
      window.removeEventListener("pointermove", onPointerMove);
      postFx?.dispose();
      for (const d of disposables) d.dispose();
      renderer?.dispose();
      renderer?.domElement.remove();
    };
    // Solo se recarga el modelo al cambiar de criatura (nunca los cuatro a la vez).
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [creature.url]);

  return <div ref={mountRef} className="pet-canvas-mount" aria-hidden="true" />;
}
