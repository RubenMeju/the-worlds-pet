import * as THREE from "three";
import { EffectComposer } from "three/examples/jsm/postprocessing/EffectComposer.js";
import { OutputPass } from "three/examples/jsm/postprocessing/OutputPass.js";
import { RenderPass } from "three/examples/jsm/postprocessing/RenderPass.js";
import { ShaderPass } from "three/examples/jsm/postprocessing/ShaderPass.js";
import { UnrealBloomPass } from "three/examples/jsm/postprocessing/UnrealBloomPass.js";

/**
 * Camino preparado para post-proceso WebGL (bloom/glow).
 *
 * Por defecto está APAGADO: el brillo del orbe se consigue con sprites
 * aditivos y CSS, que es más barato y compatible con móviles. Este módulo
 * se carga de forma diferida solo si se pide:
 *   - URL: `?fx=1`
 *   - entorno: `VITE_PET_POSTFX=1`
 * Así el bundle base no paga el coste de EffectComposer y activarlo en el
 * futuro (o por tier de calidad/GPU) es cambiar una condición.
 */
export interface PostFxPipeline {
  readonly enabled: true;
  setSize(width: number, height: number): void;
  render(): void;
  dispose(): void;
}

export function postFxRequested(
  search: string | undefined = typeof window !== "undefined" ? window.location.search : "",
): boolean {
  const env = (import.meta as { env?: Record<string, string | undefined> }).env;
  if (env?.VITE_PET_POSTFX === "1") return true;
  return new URLSearchParams(search ?? "").get("fx") === "1";
}

/**
 * Pase final para lienzo transparente: el bloom deja RGB (brillo) en zonas
 * donde el alfa del lienzo es 0; un canvas premultiplicado lo pintaría como
 * un cuadrado opaco. Convertimos ese glow en alfa premultiplicado válido:
 *   a' = max(a, max(r, g, b))
 * Así el brillo se compone como luz aditiva suave sobre el mundo CSS, y los
 * píxeles opacos (a=1) quedan intactos.
 */
const ALPHA_FIX_SHADER = {
  uniforms: { tDiffuse: { value: null } },
  vertexShader: /* glsl */ `
    varying vec2 vUv;
    void main() {
      vUv = uv;
      gl_Position = vec4(position.xy, 0.0, 1.0);
    }
  `,
  fragmentShader: /* glsl */ `
    uniform sampler2D tDiffuse;
    varying vec2 vUv;
    void main() {
      vec4 c = texture2D(tDiffuse, vUv);
      float a = max(c.a, max(c.r, max(c.g, c.b)));
      gl_FragColor = vec4(c.rgb, clamp(a, 0.0, 1.0));
    }
  `,
};

export async function createPostFx(
  renderer: THREE.WebGLRenderer,
  scene: THREE.Scene,
  camera: THREE.Camera,
): Promise<PostFxPipeline> {
  const size = renderer.getSize(new THREE.Vector2());
  const composer = new EffectComposer(renderer);
  composer.setPixelRatio(renderer.getPixelRatio());
  composer.setSize(size.x || 1, size.y || 1);
  // Fondo transparente: el mundo CSS sigue viéndose detrás del canvas.
  composer.addPass(new RenderPass(scene, camera, null, new THREE.Color(0x000000), 0));
  // Bloom ligero: solo las zonas muy emisivas (orbe) florecen.
  composer.addPass(
    new UnrealBloomPass(new THREE.Vector2(size.x || 1, size.y || 1), 0.34, 0.55, 0.82),
  );
  composer.addPass(new OutputPass());
  composer.addPass(new ShaderPass(ALPHA_FIX_SHADER));

  return {
    enabled: true,
    setSize(width: number, height: number) {
      composer.setPixelRatio(renderer.getPixelRatio());
      composer.setSize(width, height);
    },
    render() {
      const previous = renderer.getClearAlpha();
      renderer.setClearAlpha(0);
      composer.render();
      renderer.setClearAlpha(previous);
    },
    dispose() {
      composer.dispose();
    },
  };
}
