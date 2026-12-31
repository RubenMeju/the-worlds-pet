import { describe, expect, it } from "vitest";
import * as THREE from "three";
import { BasePoseLayer } from "./poseBase.js";
import {
  HeadController,
  HEAD_LIMITS,
  headBoneDeltas,
} from "./head.js";

describe("BasePoseLayer: capas aditivas sin acumulación", () => {
  it("reproduce el bug de PropertyMixer (canal constante) y lo neutraliza", () => {
    const root = new THREE.Object3D();
    const bone = new THREE.Bone();
    bone.name = "head";
    root.add(bone);
    const q = new THREE.Quaternion();
    // Pista constante: Three.AnimationMixer deja de reescribir el hueso
    // cuando la mezcla no cambia entre frames.
    const clip = new THREE.AnimationClip("const", 1, [
      new THREE.QuaternionKeyframeTrack("head.quaternion", [0, 1], [0, 0, 0, 1, 0, 0, 0, 1]),
    ]);
    const mixer = new THREE.AnimationMixer(root);
    const action = mixer.clipAction(clip);
    action.play();

    const layer = new BasePoseLayer();
    layer.register([bone]);
    const delta = new THREE.Quaternion().setFromEuler(new THREE.Euler(0, 0.05, 0, "XYZ"));
    for (let i = 0; i < 120; i++) {
      layer.restore();
      mixer.update(1 / 60);
      layer.capture();
      bone.quaternion.multiply(delta);
    }
    // Sin la capa base, 120 × 0.05 rad = 6 rad (casi una vuelta completa).
    // Con ella el ángulo queda en el delta de un solo frame.
    q.copy(bone.quaternion);
    const angle = 2 * Math.acos(Math.min(1, Math.abs(q.w))) * (180 / Math.PI);
    expect(angle).toBeLessThan(10);
    expect(angle).toBeGreaterThan(2);
  });

  it("restaura también posición y escala base", () => {
    const bone = new THREE.Bone();
    const layer = new BasePoseLayer();
    layer.register([bone]);
    bone.position.set(1, 2, 3);
    bone.scale.set(2, 2, 2);
    bone.quaternion.setFromEuler(new THREE.Euler(0.4, 0.2, 0.1));
    layer.restore();
    expect(bone.position.toArray()).toEqual([0, 0, 0]);
    expect(bone.scale.toArray()).toEqual([1, 1, 1]);
    expect(bone.quaternion.toArray()).toEqual([0, 0, 0, 1]);
  });
});

describe("HeadController: cuello/cabeza anatómicos", () => {
  it("respeta los límites por eje incluso con mirada extrema", () => {
    const h = new HeadController();
    let last = { yaw: 0, pitch: 0, roll: 0 };
    for (let i = 0; i < 300; i++) {
      last = h.update({ mode: "listening", gaze: { x: 10, y: -10 }, dt: 1 / 60, time: i / 60 });
    }
    expect(Math.abs(last.yaw)).toBeLessThanOrEqual(HEAD_LIMITS.maxYaw + 0.001);
    expect(last.pitch).toBeGreaterThanOrEqual(-HEAD_LIMITS.maxPitchDown - 0.001);
    expect(last.pitch).toBeLessThanOrEqual(HEAD_LIMITS.maxPitchUp + 0.001);
    expect(Math.abs(last.roll)).toBeLessThanOrEqual(HEAD_LIMITS.maxRoll + 0.001);
  });

  it("la velocidad angular está acotada y en fixed vuelve al centro", () => {
    const h = new HeadController();
    let prevYaw = 0;
    let maxStep = 0;
    for (let i = 0; i < 90; i++) {
      const a = h.update({ mode: "listening", gaze: { x: -1, y: 1 }, dt: 1 / 60, time: i / 60 });
      maxStep = Math.max(maxStep, Math.abs(a.yaw - prevYaw));
      prevYaw = a.yaw;
    }
    // 85°/s → ~1.42° por frame a 60 fps (con margen).
    expect(maxStep).toBeLessThan(3);
    for (let i = 0; i < 400; i++) {
      h.update({ mode: "fixed", gaze: { x: -1, y: 1 }, dt: 1 / 60, time: i / 60 });
    }
    const rest = h.angles;
    expect(Math.abs(rest.yaw)).toBeLessThan(0.5);
    expect(Math.abs(rest.pitch)).toBeLessThan(0.5);
    expect(Math.abs(rest.roll)).toBeLessThan(0.5);
  });

  it("reparte el giro entre pecho, cuello y cabeza y convierte ejes a Three", () => {
    const d = headBoneDeltas({ yaw: 20, pitch: 10, roll: 6 });
    const sumYaw = d.chest.ry + d.neck.ry + d.head.ry;
    expect(sumYaw).toBeCloseTo((20 * Math.PI) / 180, 5);
    expect(d.head.ry).toBeGreaterThan(d.neck.ry);
    expect(d.neck.ry).toBeGreaterThan(d.chest.ry);
    // pitch + (mirar arriba) es rx negativo; roll + (a +X) es rz negativo.
    expect(d.head.rx).toBeLessThan(0);
    expect(d.head.rz).toBeLessThan(0);
    const clamped = headBoneDeltas({ yaw: 999, pitch: 999, roll: -999 });
    expect(clamped.head.ry).toBeLessThan((HEAD_LIMITS.maxYaw * Math.PI) / 180);
  });

  it("thinking inclina y eleva la cabeza dentro de los límites con vaivén lento", () => {
    const h = new HeadController();
    let last = { yaw: 0, pitch: 0, roll: 0 };
    for (let i = 0; i < 180; i++) {
      last = h.update({ mode: "thinking", gaze: { x: 0, y: 0 }, dt: 1 / 60, time: i / 60 });
    }
    expect(last.pitch).toBeGreaterThan(2);
    expect(last.roll).toBeLessThan(-2);
    expect(Math.abs(last.yaw)).toBeLessThanOrEqual(HEAD_LIMITS.maxYaw + 0.001);
    expect(Math.abs(last.pitch)).toBeLessThanOrEqual(HEAD_LIMITS.maxPitchUp + 0.001);
    expect(Math.abs(last.roll)).toBeLessThanOrEqual(HEAD_LIMITS.maxRoll + 0.001);
  });

  it("es determinista y suave en cambios bruscos de objetivo", () => {
    const run = () => {
      const h = new HeadController();
      const out: number[] = [];
      for (let i = 0; i < 240; i++) {
        const gaze = i < 120 ? { x: 1, y: 0 } : { x: -1, y: 0 };
        out.push(h.update({ mode: "idle", gaze, dt: 1 / 60, time: i / 60 }).yaw);
      }
      return out;
    };
    const a = run();
    const b = run();
    expect(a).toEqual(b);
    const maxStep = Math.max(...a.slice(1).map((v, i) => Math.abs(v - a[i])));
    expect(maxStep).toBeLessThan(3);
  });
});
