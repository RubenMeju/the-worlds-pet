import { useEffect, useRef } from "react";
import * as THREE from "three";
import { GLTFLoader } from "three/examples/jsm/loaders/GLTFLoader.js";
import {
  GESTURE_ASYMMETRY,
  REACTIONS,
  REACTION_FOR_ACTION,
  vitalFace,
  type PersonalityBands,
  type PetCreature,
  type ReactionSpec,
} from "./expressions.js";
import {
  BlinkTimer,
  applyFacialAsymmetry,
  blendPose,
  facialSideForObjectName,
  reactionEnvelope,
  resolveFacialPose,
  resolveGesture,
  restrictToCapabilities,
  smoothWeights,
  speechMouthFrame,
} from "./rig.js";
import {
  estimateSpeechDurationMs,
  speechLevelAt,
  speechVisemeAt,
  type SpeechAudioState,
} from "./speech.js";
import {
  CLIPS,
  IDLE_REST_HOLD_MS,
  IdleScheduler,
  clipPlanForAction,
  idleBaseClip,
  lieRestPhase,
  type ClipName,
  type IdlePick,
  type IdleSequenceId,
  type OneShotIdleClip,
} from "./performance.js";
import { GazeSystem, type GazeMode } from "./gaze.js";
import { BasePoseLayer } from "./poseBase.js";
import { HeadController, headBoneDeltas } from "./head.js";
import { SpringTriple, SpringValue } from "./springs.js";
import { ActorMotionTracker, type SecondaryDrive } from "./secondary.js";
import {
  LocomotionDirector,
  StrideSync,
  isGaitClip,
  leanTarget,
  phaseMatchedTime,
  type LocomotionRef,
} from "./locomotion.js";
import { VitalityDriver } from "./vitality.js";
import type { PostFxPipeline } from "./postfx.js";
import type { PetAction } from "./PetViewport.js";
import { PHASE_LIGHTS } from "./phaseLights.js";
import type { WorldPhase } from "../world/useTimeOfDay.js";

interface PetCanvas3DProps {
  creature: PetCreature;
  action: PetAction;
  personality?: PersonalityBands;
  /** Estado vital real del backend (mood sin localizar) y energía 0..100. */
  moodKey?: string | null;
  energy?: number;
  /** Fase del día (Sprint 1): tiñe el rig de luces como su cielo. */
  phase?: WorldPhase;
  /** Texto que Meli está pronunciando (lip-sync v2 en modo texto). */
  speechText?: string | null;
  /** Nivel/progreso del audio TTS real (S6); sin ref manda el reloj estimado. */
  speechAudioRef?: { current: SpeechAudioState };
  /** Velocidad de traslación en pantalla (la escribe PetRoamLayer). */
  locomotionRef?: LocomotionRef;
  onReady?: () => void;
  onError?: () => void;
}

const TARGET_HEIGHT = 2.2;

/** Elige el GLB LOD en móviles de gama baja o con ahorro de datos (?lod=1/0 lo fuerza). */
function shouldUseLod(): boolean {
  try {
    const params = new URLSearchParams(window.location.search);
    const forced = params.get("lod");
    if (forced === "1") return true;
    if (forced === "0") return false;
    const nav = navigator as Navigator & {
      deviceMemory?: number;
      connection?: { saveData?: boolean };
    };
    if (nav.connection?.saveData) return true;
    if (typeof nav.deviceMemory === "number" && nav.deviceMemory > 0 && nav.deviceMemory <= 2) {
      return true;
    }
  } catch {
    // Entornos sin window/navigator: activo completo.
  }
  return false;
}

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

const IDLE_ONESHOT_FACE: Partial<Record<OneShotIdleClip, Record<string, number>>> = {
  idle_yawn: { yawn: 0.82, half: 0.3, sleepy: 0.25, brow_up: 0.12 },
  idle_stretch: { half: 0.2, brow_up: 0.1, smile: 0.1 },
  greet_wave: { open_happy: 0.32, joy: 0.42, brow_up: 0.12 },
  idle_sniff: { o: 0.28, brow_up: 0.14, perk: 0.25 },
  idle_bow: { open_happy: 0.32, joy: 0.38, perk: 0.3 },
};

const clamp01 = (v: number): number => Math.min(1, Math.max(0, v));
const clampRange = (v: number, min: number, max: number): number =>
  Math.min(max, Math.max(min, v));

function addMorphs(
  base: Record<string, number>,
  add: Record<string, number>,
  amount: number,
): Record<string, number> {
  const out: Record<string, number> = { ...base };
  for (const [name, value] of Object.entries(add)) {
    out[name] = clamp01((out[name] ?? 0) + value * amount);
  }
  return out;
}

/**
 * Canvas WebGL (Three.js vanilla) para Pip V4.
 *
 * Animación por capas:
 *  1. Clip de esqueleto (AnimationMixer) elegido de forma determinista por el
 *     director/estado y un planificador de idle (sine die). La pose base del
 *     mixer se restaura/captura cada frame con `BasePoseLayer` para que las
 *     capas aditivas no se acumulen cuando el mixer omite canales constantes.
 *  2. Capa de mirada con sacudidas (saccades) + `HeadController` anatómico
 *     (ojos → cabeza → cuello → pecho, con damping, límites y velocidad
 *     angular acotada).
 *  3. Capa de habla: forma de boca sincronizada con el texto (lip-sync v2).
 *  4. Reacciones transitorias superpuestas al gesto base.
 *  5. Física secundaria (muelles) en orejas, cola, antena/orbe y bufanda,
 *     aplicada como delta absoluto sobre la pose base.
 *  6. Parpadeo, respiración y vitalidad (mood/energía del backend).
 *  7. Orbe, halo, chispas, luces y cámara reactivas al estado.
 * La IA nunca elige animación; todo se deriva de estado/resultados.
 */
export function PetCanvas3D({
  creature,
  action,
  personality,
  moodKey,
  energy,
  phase,
  speechText,
  speechAudioRef,
  locomotionRef,
  onReady,
  onError,
}: PetCanvas3DProps) {
  const mountRef = useRef<HTMLDivElement>(null);
  const actionRef = useRef(action);
  const personalityRef = useRef(personality);
  const moodKeyRef = useRef(moodKey);
  const energyRef = useRef(energy);
  const phaseRef = useRef<WorldPhase | undefined>(phase);
  const speechTextRef = useRef(speechText);
  const readyRef = useRef(onReady);
  const errorRef = useRef(onError);

  useEffect(() => {
    actionRef.current = action;
  }, [action]);
  useEffect(() => {
    personalityRef.current = personality;
  }, [personality]);
  useEffect(() => {
    moodKeyRef.current = moodKey;
  }, [moodKey]);
  useEffect(() => {
    energyRef.current = energy;
  }, [energy]);
  useEffect(() => {
    phaseRef.current = phase;
  }, [phase]);
  useEffect(() => {
    speechTextRef.current = speechText;
  }, [speechText]);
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
    let gaitRoot: THREE.Group | undefined;
    let mixer: THREE.AnimationMixer | undefined;
    let postFx: PostFxPipeline | undefined;
    const disposables: Array<{ dispose: () => void }> = [];

    const reducedMotion =
      typeof window !== "undefined" &&
      window.matchMedia("(prefers-reduced-motion: reduce)").matches;
    const debugRig =
      typeof window !== "undefined" &&
      new URLSearchParams(window.location.search).get("debugRig") === "1";

    // Pesos de morph actuales (nombre -> valor), interpolados por frame.
    const weights: Record<string, number> = {};
    // Capa de visemas (Fase 3): se suaviza más rápido que la cara base.
    const visemeWeights: Record<string, number> = {};
    const morphMeshes: Array<{
      name: string;
      influences: number[];
      dictionary: Record<string, number>;
    }> = [];
    const availableMorphs = new Set<string>();
    const blinkTimer = new BlinkTimer();
    const gazeSystem = new GazeSystem();
    const headController = new HeadController();
    const basePose = new BasePoseLayer();
    const idleScheduler = new IdleScheduler();
    const locomotionDirector = new LocomotionDirector();
    const vitality = new VitalityDriver();
    const strideSync = new StrideSync();
    const leanSpring = new SpringValue(42, 11);
    let prevHeading = 0;

    let actionSince = performance.now();
    let lastAction: PetAction | null = null;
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
      // Margen extra para saltos y antena (Meli protagonista, sin recortes).
      const distForHeight = TARGET_HEIGHT / 2 / Math.tan(vFov / 2) / 0.84;
      const distForWidth = 1.45 / 2 / hTan / 0.86;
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
      local: THREE.Vector3;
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
      // El suelo del mundo es el único suelo: la sombra de contacto es CSS
      // (.pet-roam-shadow) y sigue al actor, sin malla 3D propia.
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
      const hemi = new THREE.HemisphereLight(0x8fa6ff, 0x2a1a4a, 0.62);
      scene.add(hemi);
      const key = new THREE.DirectionalLight(0xffe0bd, 2.15);
      key.position.set(1.7, 4.8, 3.5);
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

      // Guion de luces por fase del día (Sprint 1): cambia como mucho 4
      // veces al día, así que basta aplicar al detectar el cambio en tick.
      let appliedPhase: WorldPhase | null = null;
      const syncPhaseLights = (): void => {
        const next = phaseRef.current ?? "night";
        if (next === appliedPhase) return;
        appliedPhase = next;
        const rig = PHASE_LIGHTS[next];
        hemi.color.setHex(rig.hemisphereSky);
        hemi.groundColor.setHex(rig.hemisphereGround);
        hemi.intensity = rig.hemisphereIntensity;
        key.color.setHex(rig.keyColor);
        key.intensity = rig.keyIntensity;
        fill.color.setHex(rig.fillColor);
        fill.intensity = rig.fillIntensity;
        rimWarm.color.setHex(rig.rimWarmColor);
        rimWarm.intensity = rig.rimWarmIntensity;
        rimCool.color.setHex(rig.rimCoolColor);
        rimCool.intensity = rig.rimCoolIntensity;
      };

      const assetUrl = shouldUseLod() && creature.lodUrl ? creature.lodUrl : creature.url;
      const gltf = await new GLTFLoader().loadAsync(assetUrl);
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
      model.updateMatrixWorld(true);
      const box = new THREE.Box3().setFromObject(model, true);
      const size = box.getSize(new THREE.Vector3());
      const center = box.getCenter(new THREE.Vector3());
      model.position.set(-center.x, -box.min.y, -center.z);
      const inner = new THREE.Group();
      inner.add(model);

      // --- Esqueleto, huesos y mixer -------------------------------------
      const bones: Record<string, THREE.Bone> = {};
      const restQuats = new Map<THREE.Bone, THREE.Quaternion>();
      model.traverse((obj) => {
        if (obj instanceof THREE.Bone) {
          bones[obj.name] = obj;
          restQuats.set(obj, obj.quaternion.clone());
        }
      });
      const rootBone = bones["root"];
      const orbBone = bones["antenna_3"];
      basePose.register(Object.values(bones));

      const clipActions = new Map<string, THREE.AnimationAction>();
      if (gltf.animations.length > 0) {
        mixer = new THREE.AnimationMixer(model);
        for (const clip of gltf.animations) {
          clipActions.set(clip.name, mixer.clipAction(clip));
        }
      }
      const hasClips = clipActions.size > 0;
      let currentClip: ClipName | null = null;
      let currentActionObj: THREE.AnimationAction | null = null;
      interface IdleStage {
        clip: ClipName;
        durationMs: number;
      }
      interface IdleAct {
        kind: "clip" | IdleSequenceId;
        stages: IdleStage[];
        index: number;
        endsAtMixer: number;
      }
      let idleAct: IdleAct | null = null;
      let sleepState: "enter" | "loop" = "loop";
      let sleepEnterAt = 0;
      let wakeActive = false;
      let wakeUntil = 0;
      let locoOverrideActive = false;
      const fadeOuts: Array<{ action: THREE.AnimationAction; stopMixerAt: number }> = [];

      // Muelles de física secundaria (por hueso y eje).
      const springEarL = new SpringTriple(170, 12);
      const springEarR = new SpringTriple(170, 12);
      const springTail2 = new SpringTriple(130, 9);
      const springTail3 = new SpringTriple(155, 10);
      const springTail4 = new SpringTriple(110, 8.6);
      const springTail5 = new SpringTriple(95, 8.0);
      const springAnt2 = new SpringTriple(140, 8);
      const springAnt3 = new SpringTriple(165, 9);
      const springScarf2 = new SpringTriple(100, 9);
      const springScarf3 = new SpringTriple(125, 10);
      // Retardo de giro (yaw) compartido por apéndices + tracker de movimiento
      // real del actor (Fase 5).
      const springTurn = new SpringValue(95, 10);
      const motionTracker = new ActorMotionTracker();
      let lastSecondaryDrive: SecondaryDrive | null = null;
      let lastTurnLag = 0;
      const prevRootPos = new THREE.Vector3();
      const prevRootVel = new THREE.Vector3();
      let rootSampleInit = false;
      const tmpEuler = new THREE.Euler();
      const tmpQuat = new THREE.Quaternion();
      const tmpQuatInv = new THREE.Quaternion();

      const applyBoneAdd = (
        name: string,
        rx: number,
        ry: number,
        rz: number,
      ): void => {
        const bone = bones[name];
        if (!bone) return;
        if (Math.abs(rx) + Math.abs(ry) + Math.abs(rz) < 1e-5) return;
        const rest = restQuats.get(bone);
        if (!rest) return;
        tmpEuler.set(rx, ry, rz, "XYZ");
        tmpQuat.setFromEuler(tmpEuler);
        tmpQuatInv.copy(rest).invert();
        tmpQuat.premultiply(tmpQuatInv).multiply(rest);
        bone.quaternion.multiply(tmpQuat);
      };

      // Orbe de Meli: faro cálido con halo multicapa, luz local y chispas
      // orbitales que reaccionan al estado y siguen al hueso de la antena.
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
        let orbParent: THREE.Object3D = inner;
        let orbLocal = orbPoint.clone();
        if (orbBone) {
          model.updateMatrixWorld(true);
          orbParent = orbBone;
          orbLocal = orbBone.worldToLocal(orbPoint.clone());
        }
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
          sprite.position.copy(orbLocal);
          sprite.scale.setScalar(scale);
          orbParent.add(sprite);
          disposables.push(sprite.material);
          return sprite;
        };
        const glowOuter = makeGlow(0.95, 0.55, 0xffb96b);
        const glowInner = makeGlow(0.42, 0.85, 0xffe4b0);
        const orbLight = new THREE.PointLight(0xffb35c, 5.0, 3.0, 2);
        orbLight.position.copy(orbLocal);
        orbParent.add(orbLight);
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
          sp.position.copy(orbLocal);
          sp.scale.setScalar(0.06 + (i % 3) * 0.022);
          orbParent.add(sp);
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
          local: orbLocal.clone(),
          glowOuter,
          glowInner,
          light: orbLight,
          material: orbMat.name === "PipV4_Mat_Orb" ? orbMat : undefined,
          sparks,
        };
      }

      // Raíz de orientación: el heading de locomoción gira al personaje
      // completo (360°) sin tocar el rig. El pivote conserva la escala.
      gaitRoot = new THREE.Group();
      gaitRoot.rotation.order = "YXZ";
      gaitRoot.add(inner);
      pivot = new THREE.Group();
      pivot.add(gaitRoot);
      const scale = TARGET_HEIGHT / Math.max(size.y, 0.001);
      pivot.scale.setScalar(scale);
      scene.add(pivot);

      const declaredMorphs = new Set(creature.morphs);
      model.traverse((obj) => {
        if (obj instanceof THREE.Mesh) {
          if (obj instanceof THREE.SkinnedMesh) obj.frustumCulled = false;
          const dict = obj.morphTargetDictionary;
          const influences = obj.morphTargetInfluences;
          if (dict && influences) {
            morphMeshes.push({ name: obj.name, influences, dictionary: dict });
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

      // --- Control de clips ----------------------------------------------
      const playClip = (
        name: ClipName,
        _now: number,
        fade: number,
        options: { restart?: boolean; hold?: boolean; timeScale?: number } = {},
      ): void => {
        const info = CLIPS[name];
        const next = clipActions.get(name);
        if (!next) return;
        if (currentClip === name && !options.restart) return;
        const prev = currentActionObj;
        const fadeSec = reducedMotion ? 0.001 : Math.max(0.01, fade);
        next.reset();
        next.enabled = true;
        next.setLoop(info.loop ? THREE.LoopRepeat : THREE.LoopOnce, info.loop ? Infinity : 1);
        // Los one-shot se quedan activos en su último frame hasta el crossfade:
        // nunca hay frames sin pose base (claros para one-shots del director).
        next.clampWhenFinished = !info.loop;
        next.setEffectiveTimeScale(reducedMotion ? 0 : options.timeScale ?? 1);
        next.setEffectiveWeight(1);
        if (prev && prev !== next) {
          prev.fadeOut(fadeSec);
          next.fadeIn(fadeSec);
          fadeOuts.push({
            action: prev,
            stopMixerAt: (mixer?.time ?? 0) + fadeSec + 0.06,
          });
        }
        next.play();
        currentClip = name;
        currentActionObj = next;
      };

      const playBase = (act: PetAction, now: number, fade: number): void => {
        if (act === "idle") {
          const base = idleBaseClip(energyRef.current ?? 100, moodKeyRef.current);
          playClip(base, now, fade);
          return;
        }
        if (act === "sleep") {
          sleepState = "enter";
          sleepEnterAt = mixer?.time ?? 0;
          playClip("sleep_enter", now, 0.55, { hold: true });
          return;
        }
        const plan = clipPlanForAction(act);
        playClip(plan.clip, now, fade, { hold: plan.hold });
      };

      // Convierte la elección del planificador de reposo en una secuencia de
      // etapas (un one-shot o una secuencia de descanso sentada/tumbada).
      const buildIdleAct = (pick: IdlePick, mtNow: number): IdleAct => {
        if (pick.kind === "clip") {
          const durationMs = CLIPS[pick.clip].durationMs;
          return {
            kind: "clip",
            stages: [{ clip: pick.clip, durationMs }],
            index: 0,
            endsAtMixer: mtNow + durationMs / 1000,
          };
        }
        const pa = personalityRef.current;
        const holdScale =
          pa?.patience === "high" ? 1.3 : pa?.patience === "low" ? 0.75 : 1;
        const holdMs = Math.round(IDLE_REST_HOLD_MS[pick.id] * holdScale);
        const stages: IdleStage[] =
          pick.id === "sit_rest"
            ? [
                { clip: "stand_to_sit", durationMs: CLIPS.stand_to_sit.durationMs },
                { clip: "sit_idle", durationMs: holdMs },
                { clip: "sit_to_stand", durationMs: CLIPS.sit_to_stand.durationMs },
              ]
            : [
                { clip: "sleep_enter", durationMs: CLIPS.sleep_enter.durationMs },
                { clip: "sleep_loop", durationMs: holdMs },
                { clip: "wake_stretch", durationMs: CLIPS.wake_stretch.durationMs },
              ];
        return {
          kind: pick.id,
          stages,
          index: 0,
          endsAtMixer: mtNow + stages[0].durationMs / 1000,
        };
      };

      const startNow = performance.now();
      let lastNow = startNow;
      let lastRenderAt = 0;
      let announced = false;
      const tick = () => {
        if (cancelled || !renderer || !pivot) return;
        raf = requestAnimationFrame(tick);
        const now = performance.now();
        const dt = Math.min((now - lastNow) / 1000, 0.05);
        lastNow = now;
        const t = (now - startNow) / 1000;
        const currentAction = actionRef.current;
        syncPhaseLights();
        const mood = moodKeyRef.current ?? null;
        const energyNow =
          typeof energyRef.current === "number" && Number.isFinite(energyRef.current)
            ? clampRange(energyRef.current, 0, 100)
            : 100;
        const personalityNow = personalityRef.current;
        // Reloj del mixer (segundos de animación): inmune a fps bajos o
        // pestañas ocultas para decidir el fin de one-shots y fades internos.
        const mt = mixer?.time ?? 0;

        // Locomoción: el wrapper DOM traslada el canvas; el director de
        // locomoción elige clips (paso/trote/giro/pausa) y el heading orienta
        // el modelo completo 360°; al girar en marcha el cuerpo se inclina.
        const loco = locomotionDirector.update(
          reducedMotion ? null : locomotionRef?.current,
          reducedMotion,
          dt,
        );
        const locoClip = loco.overrideBase ? loco.clip : null;
        const locoOverride = locoClip !== null;
        const speedNow = locomotionRef?.current.speed ?? 0;
        const yawDelta = Math.atan2(
          Math.sin(loco.yaw - prevHeading),
          Math.cos(loco.yaw - prevHeading),
        );
        prevHeading = loco.yaw;
        const yawRate = dt > 1e-4 ? yawDelta / dt : 0;
        const lean = reducedMotion ? 0 : leanSpring.step(dt, leanTarget(yawRate, speedNow));
        if (gaitRoot) {
          gaitRoot.position.set(0, 0, 0);
          gaitRoot.rotation.set(0, reducedMotion ? 0 : loco.yaw, reducedMotion ? 0 : lean);
          gaitRoot.scale.set(1, 1, 1);
        }
        // Sincronía de zancada: suaviza el timeScale de la marcha y acota el
        // desfase entre el desplazamiento real y el avance del clip.
        let gaitTimeScale = loco.timeScale;
        if (locoOverride && isGaitClip(locoClip)) {
          gaitTimeScale = strideSync.update(
            dt,
            speedNow,
            locoClip,
            locomotionRef?.current.actorWidth ?? 480,
          ).timeScale;
        } else {
          strideSync.reset();
        }

        // Transición de estado (clip base + reacción + despertar) -----------
        if (currentAction !== lastAction) {
          const from = lastAction;
          lastAction = currentAction;
          actionSince = now;
          const reactionId = REACTION_FOR_ACTION[currentAction];
          reaction = reactionId ? REACTIONS[reactionId] : undefined;
          reactionStart = now;
          if (from !== null) idleAct = null;
          if (locoOverride) {
            wakeActive = false;
          } else if (from === "sleep" && currentAction !== "sleep") {
            if (
              reducedMotion ||
              currentAction === "thinking" ||
              currentAction === "speaking" ||
              currentAction === "error"
            ) {
              wakeActive = false;
              playBase(currentAction, now, 0.4);
            } else {
              wakeActive = true;
              wakeUntil = mt + CLIPS.wake_stretch.durationMs / 1000;
              playClip("wake_stretch", now, 0.25, { hold: false });
            }
          } else if (currentAction === "sleep") {
            wakeActive = false;
            sleepState = "enter";
            sleepEnterAt = mt;
            playClip("sleep_enter", now, 0.55, { hold: true });
          } else if (wakeActive) {
            if (
              currentAction === "thinking" ||
              currentAction === "speaking" ||
              currentAction === "error"
            ) {
              wakeActive = false;
              playBase(currentAction, now, 0.35);
            }
          } else {
            playBase(currentAction, now, from === null ? 0.001 : 0.32);
          }
        }

        if (hasClips) {
          if (locoOverride) {
            locoOverrideActive = true;
            idleAct = null;
            if (locoClip && currentClip !== locoClip) {
              const previousClip = currentClip;
              const previousAction = currentActionObj;
              playClip(locoClip, now, 0.2, {
                hold: false,
                timeScale: gaitTimeScale,
                restart: true,
              });
              // Paso ↔ trote: conservar la fase de zancada para que las
              // piernas no salten de posición durante el crossfade.
              if (
                previousAction &&
                isGaitClip(previousClip) &&
                isGaitClip(locoClip)
              ) {
                const next = clipActions.get(locoClip);
                if (next) {
                  next.time = phaseMatchedTime(
                    previousClip,
                    previousAction.time,
                    locoClip,
                  );
                }
              }
            }
            if (currentActionObj) {
              currentActionObj.setEffectiveTimeScale(
                reducedMotion ? 0 : gaitTimeScale,
              );
            }
          } else {
            if (locoOverrideActive) {
              locoOverrideActive = false;
              idleAct = null;
              wakeActive = false;
              playBase(currentAction, now, 0.28);
            }
            if (wakeActive && mt >= wakeUntil) {
              wakeActive = false;
              playBase(currentAction, now, 0.4);
            }
            if (
              currentAction === "sleep" &&
              sleepState === "enter" &&
              mt - sleepEnterAt >= CLIPS.sleep_enter.durationMs / 1000 - 0.05
            ) {
              sleepState = "loop";
              playClip("sleep_loop", now, 0.25);
            }
            if (currentAction === "idle" && !wakeActive && !reducedMotion) {
              const base = idleBaseClip(energyNow, mood);
              if (idleAct) {
                const stage = idleAct.stages[idleAct.index];
                if (currentClip !== stage.clip) {
                  playClip(stage.clip, now, idleAct.index === 0 ? 0.35 : 0.3, {
                    restart: true,
                  });
                }
                if (mt >= idleAct.endsAtMixer) {
                  idleAct.index += 1;
                  if (idleAct.index >= idleAct.stages.length) {
                    idleAct = null;
                    playClip(base, now, 0.5);
                  } else {
                    idleAct.endsAtMixer =
                      mt + idleAct.stages[idleAct.index].durationMs / 1000;
                  }
                }
              } else {
                const picked = idleScheduler.next(now, {
                  energy: energyNow,
                  moodKey: mood,
                  personality: personalityNow,
                });
                if (picked) {
                  idleAct = buildIdleAct(picked, mt);
                  playClip(idleAct.stages[0].clip, now, 0.35, { restart: true });
                } else if (
                  (currentClip === "idle_breath" || currentClip === "idle_bored") &&
                  currentClip !== base
                ) {
                  playClip(base, now, 0.6);
                }
              }
            }
          }
          // Capa de pose base idempotente: restaurar base limpia -> mixer ->
          // capturar base limpia. Las capas aditivas se aplican después sobre
          // esa base y jamás se acumulan frame a frame (PropertyMixer puede
          // saltarse escrituras cuando el canal base no cambia).
          basePose.restore();
          mixer?.update(dt);
          basePose.capture();
          // Limpiar acciones desvanecidas con el tiempo del mixer (no el reloj
          // real): un fade dura lo mismo aunque el frame rate varíe.
          const mixerTime = mixer?.time ?? 0;
          for (let i = fadeOuts.length - 1; i >= 0; i--) {
            const entry = fadeOuts[i];
            if (mixerTime >= entry.stopMixerAt) {
              if (entry.action !== currentActionObj) entry.action.stop();
              fadeOuts.splice(i, 1);
            }
          }
        }

        // Si la secuencia de idle es `lie_rest`, la acción visible sigue siendo
        // `idle`, pero el cuerpo está dormido o despertando: orbe y cara deben
        // acompañar a la etapa real (no a `currentAction`).
        const napPhase = lieRestPhase(idleAct);
        const orbAction = napPhase === "sleeping" ? "sleep" : currentAction;

        // Puntero suavizado (para mirada/cámara)
        if (!reducedMotion) {
          pointerX += (pointerTargetX - pointerX) * (1 - Math.exp(-dt * 4));
          pointerY += (pointerTargetY - pointerY) * (1 - Math.exp(-dt * 4));
        }

        // Cámara: deriva lenta + parallax de puntero.
        if (!reducedMotion) {
          camera.position.x = cameraBase.x + Math.sin(t * 0.24) * 0.045 + pointerX * 0.07;
          camera.position.y = cameraBase.y + Math.sin(t * 0.33 + 0.6) * 0.02 - pointerY * 0.03;
          camera.lookAt(0, cameraBase.lookY, 0);
        }

        // Fuego del orbe: pulso, intensidad y chispas orbitales según estado.
        if (orbRig) {
          const baseEnergy =
            orbAction === "learn"
              ? 1.7
              : orbAction === "play"
                ? 1.45
                : orbAction === "happy" || orbAction === "affection"
                  ? 1.35
                  : orbAction === "thinking"
                    ? 1.3
                    : orbAction === "listening"
                      ? 1.2
                      : orbAction === "eat"
                        ? 1.1
                        : orbAction === "sleep"
                          ? 0.55
                          : orbAction === "error"
                            ? 0.62
                            : 1;
          const energyFactor = 0.72 + 0.28 * (energyNow / 100);
          const energyLevel = baseEnergy * energyFactor;
          const speed =
            orbAction === "thinking"
              ? 4.4
              : orbAction === "learn"
                ? 5.4
                : orbAction === "play"
                  ? 4.6
                  : orbAction === "sleep"
                    ? 0.8
                    : 2.1;
          const pulse = reducedMotion ? 0.55 : 0.5 + 0.5 * Math.sin(t * speed);
          const sinceAction = (now - actionSince) / 1000;
          const burst =
            orbAction === "learn" ||
            orbAction === "play" ||
            orbAction === "affection"
              ? Math.exp(-sinceAction * 1.3)
              : 0;
          orbRig.glowOuter.scale.setScalar(
            0.9 * energyLevel * (0.9 + pulse * 0.25) + burst * 0.6,
          );
          orbRig.glowOuter.material.opacity = Math.min(
            0.88,
            0.42 * energyLevel + pulse * 0.18 + burst * 0.3,
          );
          orbRig.glowInner.scale.setScalar(
            0.42 * energyLevel * (0.9 + pulse * 0.3) + burst * 0.25,
          );
          orbRig.glowInner.material.opacity = Math.min(1, 0.78 + pulse * 0.18);
          orbRig.light.intensity = (4.6 + pulse * 1.8) * energyLevel + burst * 6;
          if (orbRig.material) {
            orbRig.material.emissiveIntensity = 1.25 + pulse * 0.55 + burst * 1.2;
          }
          for (const spark of orbRig.sparks) {
            const a =
              spark.angle +
              t * spark.speed * (orbAction === "thinking" ? 1.9 : 1) +
              burst * 4;
            const r =
              spark.radius *
              (1 + burst * 2) *
              (0.8 + 0.25 * Math.sin(t * 1.3 + spark.phase));
            spark.sprite.position.set(
              orbRig.local.x + Math.cos(a) * r,
              orbRig.local.y + Math.sin(a) * r * 0.8 + burst * 0.15,
              orbRig.local.z + 0.04 + Math.sin(t * 2 + spark.phase) * 0.02,
            );
            const twinkle = Math.max(0, Math.sin(t * 1.7 + spark.phase)) ** 3;
            spark.sprite.material.opacity = reducedMotion
              ? 0
              : (0.18 + twinkle * 0.55) * Math.min(1, energyLevel * 0.8 + burst);
          }
        }

        // --- Capa facial ---------------------------------------------------
        const gesture = resolveGesture(currentAction, {
          personality: personalityNow,
        });
        let target: Record<string, number> = vitalFace(gesture.face, currentAction, {
          moodKey: mood,
          energy: energyNow,
        });
        let reactionAmount = 0;
        if (reaction) {
          const elapsed = now - reactionStart;
          const reactionDuration = reaction.durationMs * gesture.reactionScale;
          if (elapsed >= reactionDuration) {
            reaction = undefined;
          } else {
            reactionAmount = reactionEnvelope(elapsed, reactionDuration);
            target = blendPose(target, reaction.face, reactionAmount);
          }
        }
        if (idleAct && idleAct.kind === "clip") {
          const clip = idleAct.stages[0].clip;
          const info = CLIPS[clip];
          const mtime = mixer?.time ?? mt;
          const remainingMs = Math.max(0, (idleAct.endsAtMixer - mtime) * 1000);
          const elapsed = info.durationMs - remainingMs;
          const progress = clamp01(elapsed / info.durationMs);
          const env = Math.sin(Math.PI * progress);
          const overlay = IDLE_ONESHOT_FACE[clip as OneShotIdleClip];
          if (overlay) target = addMorphs(target, overlay, env);
        }
        if (wakeActive) {
          const mtime = mixer?.time ?? mt;
          const progress = clamp01(
            1 - (wakeUntil - mtime) / (CLIPS.wake_stretch.durationMs / 1000),
          );
          const env = Math.sin(Math.PI * progress);
          target = addMorphs(
            target,
            { half: 0.28, brow_up: 0.15, yawn: progress < 0.55 ? 0.4 : 0 },
            env,
          );
        }
        // `lie_rest` (idle): la cara sigue a la etapa de sueño aunque
        // `currentAction` sea "idle". Dormido = preset sleep; al despertar =
        // mismo overlay que `wake_stretch` tras la acción sleep.
        if (napPhase === "sleeping") {
          target = resolveGesture("sleep").face;
        } else if (napPhase === "waking") {
          const mtime = mixer?.time ?? mt;
          const progress = clamp01(
            1 - ((idleAct?.endsAtMixer ?? mtime) - mtime) / (CLIPS.wake_stretch.durationMs / 1000),
          );
          const env = Math.sin(Math.PI * progress);
          target = addMorphs(
            target,
            { half: 0.28, brow_up: 0.15, yawn: progress < 0.55 ? 0.4 : 0 },
            env,
          );
        }

        // Mirada viva (saccades + contacto visual + puntero)
        let gazeMode: GazeMode = "fixed";
        if (!reducedMotion && !napPhase) {
          if (currentAction === "idle") gazeMode = "idle";
          else if (currentAction === "listening") gazeMode = "listening";
          else if (currentAction === "speaking") gazeMode = "speaking";
        }
        const gaze = gazeSystem.update(
          dt,
          now,
          gazeMode,
          { x: pointerX, y: pointerY },
          personalityNow,
        );
        if (gazeMode !== "fixed") {
          if (gaze.x >= 0) {
            target.gaze_left = clamp01((target.gaze_left ?? 0) + gaze.x * 0.78);
          } else {
            target.gaze_right = clamp01((target.gaze_right ?? 0) - gaze.x * 0.78);
          }
          if (gaze.y >= 0) {
            target.gaze_up = clamp01((target.gaze_up ?? 0) + gaze.y * 0.62);
          } else {
            target.gaze_down = clamp01((target.gaze_down ?? 0) - gaze.y * 0.62);
          }
        }

        // Boca: visemas reales (Fase 3) con el texto real; fallback al reloj
        // estimado si no hay texto. En `eat` se mantiene el gesto de masticar.
        let visemeTarget: Record<string, number> = {};
        if (currentAction === "speaking" && !reducedMotion) {
          const audioState = speechAudioRef?.current;
          if (speechTextRef.current && audioState && audioState.progress !== null) {
            // Audio TTS real (S6): el progreso proporcional sitúa el carácter
            // y el RMS modula la apertura (pausas del audio cierran la boca).
            const elapsed =
              Math.min(1, Math.max(0, audioState.progress)) *
              estimateSpeechDurationMs(speechTextRef.current);
            const base = speechVisemeAt(speechTextRef.current, elapsed).weights;
            const level = audioState.level ?? 1;
            const scale = 0.15 + 0.85 * Math.min(1, Math.max(0, level * 1.8));
            visemeTarget = Object.fromEntries(
              Object.entries(base).map(([name, weight]) => [name, (weight ?? 0) * scale]),
            );
          } else if (speechTextRef.current) {
            visemeTarget = { ...speechVisemeAt(speechTextRef.current, now - actionSince).weights };
          } else {
            const level = speechLevelAt((now - actionSince) / 1000, reducedMotion);
            if (level > 0) {
              const round = level * 0.3;
              visemeTarget = {
                viseme_a: clamp01(level * (1 - round)),
                viseme_o: clamp01(level * round),
              };
            }
          }
        } else if (currentAction === "eat") {
          const chew = 0.2 + 0.28 * (0.5 + 0.5 * Math.sin(t * 11));
          target = speechMouthFrame(
            target,
            { level: chew, openness: 0.2, roundness: 0 },
            { reducedMotion },
          );
        }

        smoothWeights(weights, target, dt);
        smoothWeights(visemeWeights, visemeTarget, dt, 26);
        const blink = reducedMotion ? 0 : blinkTimer.pulse(t);
        const pose = restrictToCapabilities(
          resolveFacialPose(weights, { visemes: visemeWeights, blink }),
          availableMorphs,
        );
        const asymmetry = GESTURE_ASYMMETRY[currentAction];
        for (const { name: meshName, influences, dictionary } of morphMeshes) {
          const meshPose = asymmetry
            ? applyFacialAsymmetry(pose, facialSideForObjectName(meshName), asymmetry)
            : pose;
          for (const name of Object.keys(dictionary)) {
            const idx = dictionary[name];
            influences[idx] = meshPose[name] ?? 0;
          }
        }

        // Controlador anatómico de cuello/cabeza (damping, límites, reparto)
        const headAngles = headController.update({
          mode: reducedMotion
            ? "fixed"
            : currentAction === "thinking"
              ? "thinking"
              : gazeMode,
          gaze,
          personality: personalityNow,
          dt,
          time: t,
        });

        // --- Capas aditivas sobre el esqueleto ----------------------------
        if (!reducedMotion) {
          // Look-at fisiológico: ojos ya van delante (gaze morphs); el cuerpo
          // acompaña repartido entre pecho, cuello y cabeza, con límites.
          const headDeltas = headBoneDeltas(headAngles);
          applyBoneAdd("chest", headDeltas.chest.rx, headDeltas.chest.ry, headDeltas.chest.rz);
          applyBoneAdd("neck", headDeltas.neck.rx, headDeltas.neck.ry, headDeltas.neck.rz);
          applyBoneAdd("head", headDeltas.head.rx, headDeltas.head.ry, headDeltas.head.rz);

          // Vitalidad procedural: respiración y micro-peso muy suaves sobre
          // cualquier clip (amplitudes mínimas; nula en sleep y reduced-motion).
          const vit = vitality.update({
            dt,
            action: currentAction,
            energy: energyNow,
            moodKey: mood,
          });
          applyBoneAdd("spine_02", vit.spine02Rx, 0, 0);
          applyBoneAdd("chest", vit.chestRx, vit.chestRy, 0);
          applyBoneAdd("scarf_1", 0, 0, vit.scarfSway);

          // Física secundaria (Fase 5): impulsos de la raíz del clip (saltos,
          // bobs) + cinemática REAL del actor en pantalla (aceleración,
          // velocidad/viento y giro) vía `motionTracker`.
          if (hasClips && rootBone) {
            const drive: SecondaryDrive = reducedMotion
              ? motionTracker.update(null, dt)
              : motionTracker.update(locomotionRef?.current ?? null, dt);
            lastSecondaryDrive = drive;
            const p = rootBone.position;
            if (!rootSampleInit || dt <= 0.0001) {
              prevRootPos.copy(p);
              prevRootVel.set(0, 0, 0);
              rootSampleInit = true;
            } else {
              const inv = 1 / Math.max(dt, 0.008);
              const vx = (p.x - prevRootPos.x) * inv;
              const vy = (p.y - prevRootPos.y) * inv;
              const vz = (p.z - prevRootPos.z) * inv;
              const ax = clampRange((vx - prevRootVel.x) * inv, -1.6, 1.6);
              const ay = clampRange((vy - prevRootVel.y) * inv, -1.6, 1.6);
              const az = clampRange((vz - prevRootVel.z) * inv, -1.6, 1.6);
              prevRootPos.copy(p);
              prevRootVel.set(vx, vy, vz);
              const gain = Math.min(dt, 0.05) * 7;
              springEarL.impulse(az * gain * 0.35, ay * gain * 0.95, ax * gain * 0.5);
              springEarR.impulse(az * gain * 0.35, ay * gain * 0.95, -ax * gain * 0.5);
              springTail2.impulse(ax * gain * 0.3, -ay * gain * 0.7, -ax * gain * 0.9);
              springTail3.impulse(ax * gain * 0.3, -ay * gain * 0.85, -ax * gain * 1.0);
              springTail4.impulse(ax * gain * 0.18, -ay * gain * 0.55, -ax * gain * 0.65);
              springTail5.impulse(ax * gain * 0.12, -ay * gain * 0.4, -ax * gain * 0.45);
              springAnt2.impulse(az * gain * 0.4, ay * gain * 0.85, ax * gain * 0.5);
              springAnt3.impulse(az * gain * 0.5, ay * gain * 1.0, ax * gain * 0.6);
              springScarf2.impulse(
                (az + ay * 0.18) * gain * 0.85,
                ax * gain * 0.5,
                ax * gain * 0.5,
              );
              springScarf3.impulse(
                (az + ay * 0.18) * gain * 1.0,
                ax * gain * 0.65,
                ax * gain * 0.65,
              );
            }
            if (!reducedMotion) {
              springEarL.impulse(drive.earL.impulse.x, drive.earL.impulse.y, drive.earL.impulse.z);
              springEarR.impulse(drive.earR.impulse.x, drive.earR.impulse.y, drive.earR.impulse.z);
              springTail2.impulse(drive.tail.impulse.x, drive.tail.impulse.y, drive.tail.impulse.z);
              springTail3.impulse(drive.tail.impulse.x, drive.tail.impulse.y, drive.tail.impulse.z);
              springTail4.impulse(drive.tail.impulse.x * 0.55, drive.tail.impulse.y * 0.55, drive.tail.impulse.z * 0.55);
              springTail5.impulse(drive.tail.impulse.x * 0.35, drive.tail.impulse.y * 0.35, drive.tail.impulse.z * 0.35);
              springAnt2.impulse(drive.antenna.impulse.x, drive.antenna.impulse.y, drive.antenna.impulse.z);
              springAnt3.impulse(drive.antenna.impulse.x, drive.antenna.impulse.y, drive.antenna.impulse.z);
              springScarf2.impulse(drive.scarf.impulse.x, drive.scarf.impulse.y, drive.scarf.impulse.z);
              springScarf3.impulse(drive.scarf.impulse.x, drive.scarf.impulse.y, drive.scarf.impulse.z);
              springTurn.impulse(drive.turn.impulse);
            }
            const sEarL = springEarL.step(dt, drive.earL.target);
            const sEarR = springEarR.step(dt, drive.earR.target);
            const sTail2 = springTail2.step(dt, drive.tail.target);
            const sTail3 = springTail3.step(dt, drive.tail.target);
            const sTail4 = springTail4.step(dt, {
              x: drive.tail.target.x * 0.6,
              y: drive.tail.target.y * 0.6,
              z: drive.tail.target.z * 0.6,
            });
            const sTail5 = springTail5.step(dt, {
              x: drive.tail.target.x * 0.42,
              y: drive.tail.target.y * 0.42,
              z: drive.tail.target.z * 0.42,
            });
            const sAnt2 = springAnt2.step(dt, drive.antenna.target);
            const sAnt3 = springAnt3.step(dt, drive.antenna.target);
            const sScarf2 = springScarf2.step(dt, drive.scarf.target);
            const sScarf3 = springScarf3.step(dt, drive.scarf.target);
            const sTurn = springTurn.step(dt, reducedMotion ? 0 : drive.turn.target);
            lastTurnLag = sTurn;
            const lim = (v: number) => clampRange(v, -0.24, 0.24);
            const yawLag = clampRange(sTurn, -0.32, 0.32);
            applyBoneAdd("ear_L_2", lim(sEarL.x) * 1.2, lim(sEarL.y) * 2.2 + yawLag, lim(sEarL.z) * 1.2);
            applyBoneAdd("ear_R_2", lim(sEarR.x) * 1.2, -lim(sEarR.y) * 2.2 + yawLag, -lim(sEarR.z) * 1.2);
            applyBoneAdd("tail_2", lim(sTail2.x) * 1.2, lim(sTail2.y) * 1.8 + yawLag * 0.7, lim(sTail2.z) * 1.8);
            applyBoneAdd("tail_3", lim(sTail3.x) * 1.2, lim(sTail3.y) * 2.2 + yawLag * 0.85, lim(sTail3.z) * 2.2);
            applyBoneAdd("tail_4", lim(sTail4.x) * 1.1, lim(sTail4.y) * 2.2 + yawLag * 0.9, lim(sTail4.z) * 2.2);
            applyBoneAdd("tail_5", lim(sTail5.x) * 1.0, lim(sTail5.y) * 2.4 + yawLag * 0.95, lim(sTail5.z) * 2.4);
            applyBoneAdd("antenna_2", lim(sAnt2.x) * 1.4, lim(sAnt2.y) * 1.9 + yawLag * 0.75, lim(sAnt2.z) * 1.6);
            applyBoneAdd("antenna_3", lim(sAnt3.x) * 1.6, lim(sAnt3.y) * 2.3 + yawLag * 0.9, lim(sAnt3.z) * 2.0);
            applyBoneAdd("scarf_2", lim(sScarf2.x) * 2.0, lim(sScarf2.y) * 1.5 + yawLag * 0.55, lim(sScarf2.z) * 1.8);
            applyBoneAdd("scarf_3", lim(sScarf3.x) * 2.4, lim(sScarf3.y) * 1.9 + yawLag * 0.7, lim(sScarf3.z) * 2.2);
            // Segmentos base: los mismos muelles escalados para que la cola,
            // las orejas y la bufanda acompañen desde la raíz del apéndice.
            applyBoneAdd("ear_L_1", lim(sEarL.x) * 0.45, lim(sEarL.y) * 0.85 + yawLag * 0.4, lim(sEarL.z) * 0.45);
            applyBoneAdd("ear_R_1", lim(sEarR.x) * 0.45, -lim(sEarR.y) * 0.85 + yawLag * 0.4, -lim(sEarR.z) * 0.45);
            // Mechones de mejilla (V7): secundaria suave derivada de las orejas.
            applyBoneAdd("cheek_L", lim(sEarL.x) * 0.55, lim(sEarL.y) * 0.9 + yawLag * 0.35, lim(sEarL.z) * 0.55);
            applyBoneAdd("cheek_R", lim(sEarR.x) * 0.55, -lim(sEarR.y) * 0.9 + yawLag * 0.35, -lim(sEarR.z) * 0.55);
            applyBoneAdd("tail_1", lim(sTail2.x) * 0.45, lim(sTail2.y) * 0.65 + yawLag * 0.35, lim(sTail2.z) * 0.7);
            applyBoneAdd("scarf_1", lim(sScarf2.x) * 0.7, lim(sScarf2.y) * 0.5 + yawLag * 0.25, lim(sScarf2.z) * 0.6);
          } else {
            lastSecondaryDrive = null;
          }
        }

        // Fallback sin clips (GLB sin animaciones): vida procedural mínima
        if (!hasClips) {
          if (!reducedMotion) {
            const breathe = Math.sin(t * 1.6);
            const baseScale = TARGET_HEIGHT / Math.max(size.y, 0.001);
            pivot.scale.set(
              baseScale * (1 - breathe * 0.009),
              baseScale * (1 + breathe * 0.015),
              baseScale * (1 - breathe * 0.009),
            );
            const sway = currentAction === "idle" ? Math.sin(t * 0.7) * 0.01 : 0;
            pivot.rotation.z = (gesture.body.tilt ?? 0) + sway;
            const hopAmount = gesture.body.hop ?? 0;
            const elapsed = (now - actionSince) / 1000;
            pivot.position.y =
              hopAmount > 0
                ? Math.exp(-elapsed * 0.9) * Math.abs(Math.sin(t * 5.5)) * hopAmount
                : 0;
          } else {
            const baseScale = TARGET_HEIGHT / Math.max(size.y, 0.001);
            pivot.scale.setScalar(baseScale);
            pivot.rotation.z = gesture.body.tilt ?? 0;
          }
        }

        if (debugRig) {
          mount.dataset.rigClip = currentClip ?? "";
          mount.dataset.rigYaw = headAngles.yaw.toFixed(1);
          mount.dataset.rigPitch = headAngles.pitch.toFixed(1);
          mount.dataset.rigRoll = headAngles.roll.toFixed(1);
          mount.dataset.rigLocoPhase = loco.phase;
          mount.dataset.rigLocoClip = loco.clip ?? "";
          mount.dataset.rigHeading = loco.yaw.toFixed(2);
          mount.dataset.rigLocoSpeed = (locomotionRef?.current.speed ?? 0).toFixed(0);
          if (lastSecondaryDrive) {
            const dbg = lastSecondaryDrive.debug;
            mount.dataset.rigWindSpeed = dbg.speedModel.toFixed(2);
            mount.dataset.rigAccel = dbg.accelForward.toFixed(2);
            mount.dataset.rigAccelSide = dbg.accelLateral.toFixed(2);
            mount.dataset.rigYawRate = dbg.yawRate.toFixed(2);
            mount.dataset.rigTurnLag = lastTurnLag.toFixed(3);
          }
        }

        // En movimiento reducido la pose es estática: basta ~5 fps para no
        // quemar GPU/batería mientras se mantiene cualquier cambio de estado.
        if (!reducedMotion || !announced || now - lastRenderAt >= 200) {
          if (postFx) postFx.render();
          else renderer.render(scene, camera);
          lastRenderAt = now;
        }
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
              mixer?.stopAllAction();
              if (mixer && model) mixer.uncacheRoot(model);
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
    // Solo se recarga el modelo al cambiar de criatura.
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [creature.url]);

  return <div ref={mountRef} className="pet-canvas-mount" aria-hidden="true" />;
}
