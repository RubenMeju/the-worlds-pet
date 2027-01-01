import { readFileSync } from "node:fs";
import { fileURLToPath } from "node:url";
import { describe, expect, it } from "vitest";
import { PIP_V9, PIP_V9_RIG_MORPHS, VISEME_MORPHS } from "./expressions.js";
import { CLIPS } from "./performance.js";

const GLB_PATH = fileURLToPath(
  new URL("../../public/pet/pip-baby-v9-rig.glb", import.meta.url),
);

interface GltfLike {
  meshes?: Array<{ extras?: { targetNames?: string[] } }>;
  animations?: Array<{ name?: string }>;
  nodes?: Array<{ name?: string }>;
  skins?: Array<{ joints: number[] }>;
}

function readGlbJson(): { json: GltfLike; bytes: number } {
  const buf = readFileSync(GLB_PATH);
  const jsonLen = buf.readUInt32LE(12);
  const json = JSON.parse(buf.subarray(20, 20 + jsonLen).toString("utf8")) as GltfLike;
  return { json, bytes: buf.length };
}

describe("contrato GLB ↔ runtime (Fase 7)", () => {
  it("el GLB público existe, respeta presupuesto y declara todos los morphs canónicos", () => {
    const { json, bytes } = readGlbJson();
    expect(bytes).toBeLessThanOrEqual(4_500_000);
    const morpNames = new Set<string>();
    for (const m of json.meshes ?? []) {
      for (const n of m.extras?.targetNames ?? []) morpNames.add(n);
    }
    expect([...morpNames].sort()).toEqual([...PIP_V9_RIG_MORPHS].sort());
  });

  it("todas las acciones de CLIPS y los 23 clips faciales portables están en el GLB", () => {
    const { json } = readGlbJson();
    const anims = new Set((json.animations ?? []).map((a) => a.name));
    for (const clip of Object.keys(CLIPS)) expect(anims.has(clip)).toBe(true);
    for (const v of VISEME_MORPHS) expect(anims.has(v)).toBe(true);
    const faceAnims = [...anims].filter((n) => n?.startsWith("face_"));
    expect(faceAnims.length).toBe(16);
    expect(anims.size).toBe(54);
  });

  it("el esqueleto V9 tiene 53 joints cuadrúpedos, con mejillas y sin twist inertes ni rig de control", () => {
    const { json } = readGlbJson();
    expect(json.skins?.length).toBe(1);
    expect(json.skins?.[0].joints.length).toBe(53);
    const names = (json.nodes ?? []).map((n) => n.name ?? "");
    expect(names).toContain("PipV4_Orb");
    expect(names.some((n) => n.includes("ControlRig"))).toBe(false);
    for (const bone of [
      "cheek_L",
      "cheek_R",
      "spine_01",
      "spine_02",
      "shoulder_L",
      "shoulder_R",
      "finger_L",
      "finger_R",
      "tail_5",
      "toe_L_out",
    ]) {
      expect(names).toContain(bone);
    }
    expect(names.some((n) => n.endsWith("_twist"))).toBe(false);
  });

  it("PIP_V9 apunta al GLB V9 versionado y declara su LOD móvil", () => {
    expect(PIP_V9.url).toBe("/pet/pip-baby-v9-rig.glb?v=1");
    expect(PIP_V9.lodUrl).toBe("/pet/pip-baby-v9-lod.glb?v=1");
  });
});
