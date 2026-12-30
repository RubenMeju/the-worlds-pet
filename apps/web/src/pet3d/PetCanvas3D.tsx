import { useEffect, useRef } from "react";
import * as THREE from "three";
import { GLTFLoader } from "three/examples/jsm/loaders/GLTFLoader.js";
import { EXPRESSION_FOR_ACTION, type ClaudeCreature } from "./expressions.js";
import type { PetAction } from "./PetViewport.js";

interface PetCanvas3DProps {
  creature: ClaudeCreature;
  action: PetAction;
  onReady?: () => void;
  onError?: () => void;
}

const TARGET_HEIGHT = 2.2;

/** Halo radial suave para el orbe de Pip (textura procedural en canvas). */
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
 * Los modelos de Claude no traen animaciones ni rig: solo morph targets
 * faciales/de cuerpo. La "vida" se compone de (a) interpolación de esos
 * morphs hacia la expresión del estado actual, (b) parpadeo temporizado
 * con el morph `blink` y (c) respiración/rebote muy sutiles de la raíz.
 * Nada de eso inventa huesos ni controles que el modelo no tenga.
 */
export function PetCanvas3D({ creature, action, onReady, onError }: PetCanvas3DProps) {
  const mountRef = useRef<HTMLDivElement>(null);
  const actionRef = useRef(action);
  const readyRef = useRef(onReady);
  const errorRef = useRef(onError);

  useEffect(() => {
    actionRef.current = action;
  }, [action]);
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

    let actionSince = performance.now();
    let lastAction: PetAction = actionRef.current;

    const fitCamera = (camera: THREE.PerspectiveCamera, aspect: number) => {
      const vFov = THREE.MathUtils.degToRad(camera.fov);
      const hTan = Math.tan(vFov / 2) * aspect;
      // La criatura debe ocupar ~92 % del alto del hueco (protagonista visual
      // grande) y caber en ancho incluso en retrato estrecho; ligera
      // inclinación descendente para que la sombra de contacto se lea.
      const distForHeight = TARGET_HEIGHT / 2 / Math.tan(vFov / 2) / 0.92;
      const distForWidth = 1.45 / 2 / hTan / 0.92;
      const dist = Math.max(distForHeight, distForWidth);
      camera.position.set(0, TARGET_HEIGHT * 0.66, dist);
      camera.lookAt(0, TARGET_HEIGHT * 0.5, 0);
    };

    const start = async () => {
      renderer = new THREE.WebGLRenderer({ antialias: true, alpha: true });
      renderer.setPixelRatio(Math.min(window.devicePixelRatio, 2));
      renderer.shadowMap.enabled = true;
      renderer.shadowMap.type = THREE.PCFShadowMap;
      // Neutral conserva la saturación pastel de Pip (ACES la lavaba a gris
      // en las zonas iluminadas: cabeza, bufanda y orejas).
      renderer.toneMapping = THREE.NeutralToneMapping;
      renderer.toneMappingExposure = 1.18;
      renderer.domElement.setAttribute("aria-hidden", "true");
      mount.appendChild(renderer.domElement);

      const scene = new THREE.Scene();
      const camera = new THREE.PerspectiveCamera(35, 1, 0.1, 100);

      scene.add(new THREE.HemisphereLight(0xfff6ee, 0xf0e4f5, 0.82));
      const key = new THREE.DirectionalLight(0xfff3e2, 1.62);
      key.position.set(1.1, 4.4, 3.2);
      key.castShadow = true;
      key.shadow.mapSize.set(1024, 1024);
      key.shadow.camera.left = -2;
      key.shadow.camera.right = 2;
      key.shadow.camera.top = 3;
      key.shadow.camera.bottom = -1;
      key.shadow.radius = 4;
      scene.add(key);
      const fill = new THREE.DirectionalLight(0xdfe9ff, 0.45);
      fill.position.set(-3, 2, 2.5);
      scene.add(fill);
      // luz de borde cálida + fría para el peluche (rim light)
      const rimWarm = new THREE.DirectionalLight(0xffd3a0, 0.85);
      rimWarm.position.set(-1.6, 3.2, -2.8);
      scene.add(rimWarm);
      const rimCool = new THREE.DirectionalLight(0xc6d6ff, 0.4);
      rimCool.position.set(2.4, 2.4, -2.4);
      scene.add(rimCool);

      const ground = new THREE.Mesh(
        new THREE.CircleGeometry(3, 32),
        new THREE.ShadowMaterial({ opacity: 0.13 }),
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

      // Orbe de Pip: brillo dorado + halo cálido + luz puntual local.
      const orbMesh = model.getObjectByName("PipV4_Orb");
      if (orbMesh instanceof THREE.Mesh) {
        const orbMat = orbMesh.material as THREE.MeshPhysicalMaterial;
        if (orbMat.name === "PipV4_Mat_Orb") {
          orbMat.emissive.setRGB(1.0, 0.42, 0.06);
          orbMat.emissiveIntensity = 1.3;
        }
        const orbPoint = new THREE.Box3()
          .setFromObject(orbMesh)
          .getCenter(new THREE.Vector3());
        const glowTex = makeOrbGlowTexture();
        const sprite = new THREE.Sprite(
          new THREE.SpriteMaterial({
            map: glowTex,
            color: 0xffd49a,
            blending: THREE.AdditiveBlending,
            depthWrite: false,
            transparent: true,
            opacity: 0.9,
          }),
        );
        sprite.position.copy(orbPoint);
        sprite.scale.setScalar(0.52);
        inner.add(sprite);
        disposables.push(glowTex, sprite.material);
        const orbLight = new THREE.PointLight(0xffc27a, 4.5, 2.6, 2);
        orbLight.position.copy(orbPoint);
        inner.add(orbLight);
      }

      pivot = new THREE.Group();
      pivot.add(inner);
      const scale = TARGET_HEIGHT / Math.max(size.y, 0.001);
      pivot.scale.setScalar(scale);
      scene.add(pivot);

      model.traverse((obj) => {
        if (obj instanceof THREE.Mesh) {
          obj.castShadow = true;
          const dict = obj.morphTargetDictionary;
          const influences = obj.morphTargetInfluences;
          if (dict && influences) morphMeshes.push({ influences, dictionary: dict });
        }
      });

      const resize = () => {
        const w = mount.clientWidth || 1;
        const h = mount.clientHeight || 1;
        renderer?.setSize(w, h, false);
        camera.aspect = w / h;
        fitCamera(camera, camera.aspect);
        camera.updateProjectionMatrix();
      };
      resize();
      resizeObserver = new ResizeObserver(resize);
      resizeObserver.observe(mount);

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
          actionSince = performance.now();
        }

        const target = EXPRESSION_FOR_ACTION[currentAction] ?? {};
        const names = new Set([...Object.keys(weights), ...Object.keys(target)]);
        const k = 1 - Math.exp(-dt * 7);
        for (const name of names) {
          const goal = target[name] ?? 0;
          weights[name] = (weights[name] ?? 0) + (goal - (weights[name] ?? 0)) * k;
        }

        const blink = blinkPulse(t);

        for (const { influences, dictionary } of morphMeshes) {
          for (const name of Object.keys(dictionary)) {
            const idx = dictionary[name];
            influences[idx] =
              name === "blink"
                ? Math.max(weights[name] ?? 0, blink)
                : weights[name] ?? 0;
          }
        }

        if (!reducedMotion) {
          const breathe = Math.sin(t * 1.6);
          const base = TARGET_HEIGHT / Math.max(size.y, 0.001);
          pivot.scale.set(base * (1 - breathe * 0.004), base * (1 + breathe * 0.008), base * (1 - breathe * 0.004));
          let hop = 0;
          if (currentAction === "happy" || currentAction === "learn") {
            const elapsed = (performance.now() - actionSince) / 1000;
            hop = Math.exp(-elapsed * 0.9) * Math.abs(Math.sin(t * 5.5)) * 0.045;
          }
          pivot.position.y = hop;
          const tiltGoal = currentAction === "curious" ? -0.05 : 0;
          pivot.rotation.z += (tiltGoal - pivot.rotation.z) * k;
        }

        renderer.render(scene, camera);
        if (!announced) {
          announced = true;
          readyRef.current?.();
        }
      };

      // Parpadeo: pulso breve de `blink` con intervalo variable entre pulsos.
      let blinkPhaseStart = 1.6;
      let blinkInterval = 3.2;
      function blinkPulse(t: number): number {
        if (reducedMotion) return 0;
        if (t - blinkPhaseStart >= blinkInterval) {
          blinkPhaseStart = t;
          blinkInterval = 2.6 + Math.random() * 2.2;
        }
        const phase = (t - blinkPhaseStart) / 0.22;
        return phase >= 0 && phase <= 1 ? Math.sin(phase * Math.PI) : 0;
      }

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
      for (const d of disposables) d.dispose();
      renderer?.dispose();
      renderer?.domElement.remove();
    };
    // Solo se recarga el modelo al cambiar de criatura (nunca los cuatro a la vez).
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [creature.url]);

  return <div ref={mountRef} className="pet-canvas-mount" aria-hidden="true" />;
}
