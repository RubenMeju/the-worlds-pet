import type { WorldPhase } from "../world/useTimeOfDay.js";

/**
 * Guion de luces del canvas por fase del día (Sprint 1).
 *
 * «night» replica exactamente el rig original de PetCanvas3D (hemisferio
 * frío, key cálida frontal, fill azul y dos rim lights). Las demás fases
 * modulan color e intensidad para que Meli esté iluminada por SU cielo: sol
 * bajo y cálido al amanecer, luz plena y fría de día, dorado intenso al
 * ocaso. Datos puros (sin Three.js) para poder testearlos.
 */
export interface PhaseLightParams {
  hemisphereSky: number;
  hemisphereGround: number;
  hemisphereIntensity: number;
  keyColor: number;
  keyIntensity: number;
  fillColor: number;
  fillIntensity: number;
  rimWarmColor: number;
  rimWarmIntensity: number;
  rimCoolColor: number;
  rimCoolIntensity: number;
}

export const PHASE_LIGHTS: Readonly<Record<WorldPhase, PhaseLightParams>> = {
  night: {
    hemisphereSky: 0x8fa6ff,
    hemisphereGround: 0x2a1a4a,
    hemisphereIntensity: 0.62,
    keyColor: 0xffe0bd,
    keyIntensity: 2.15,
    fillColor: 0x7fa8ff,
    fillIntensity: 0.52,
    rimWarmColor: 0xffc48a,
    rimWarmIntensity: 1.45,
    rimCoolColor: 0x86b8ff,
    rimCoolIntensity: 0.82,
  },
  dawn: {
    hemisphereSky: 0xa8b8ff,
    hemisphereGround: 0x3a2a5a,
    hemisphereIntensity: 0.72,
    keyColor: 0xffd0a0,
    keyIntensity: 2.3,
    fillColor: 0x8fa8ff,
    fillIntensity: 0.55,
    rimWarmColor: 0xffb87a,
    rimWarmIntensity: 1.6,
    rimCoolColor: 0x86b8ff,
    rimCoolIntensity: 0.7,
  },
  day: {
    hemisphereSky: 0xbfd8ff,
    hemisphereGround: 0x4a5a8a,
    hemisphereIntensity: 0.95,
    keyColor: 0xfff4e0,
    keyIntensity: 2.55,
    fillColor: 0x9fc0ff,
    fillIntensity: 0.72,
    rimWarmColor: 0xffe0b8,
    rimWarmIntensity: 0.95,
    rimCoolColor: 0xa8ccff,
    rimCoolIntensity: 1.05,
  },
  dusk: {
    hemisphereSky: 0x9a8fe8,
    hemisphereGround: 0x35204a,
    hemisphereIntensity: 0.68,
    keyColor: 0xffc890,
    keyIntensity: 2.5,
    fillColor: 0x8a98ff,
    fillIntensity: 0.5,
    rimWarmColor: 0xffaa6a,
    rimWarmIntensity: 1.7,
    rimCoolColor: 0x7aa0ff,
    rimCoolIntensity: 0.75,
  },
};
