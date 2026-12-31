#!/usr/bin/env python3
"""Verificador del activo Pip V5 (GLB público + manifiesto de fuentes).

Uso: python3 art/mascot-design/pip-baby-v5/verify_glb_v5.py [ruta.glb]
Comprueba presupuesto, morphs, 51 animaciones, duraciones/loops contra
`performance.ts`, esqueleto de 52 huesos, ausencia de rig de control, pesos
normalizados y hashes de SOURCE_MANIFEST.json.
"""

import hashlib
import json
import re
import struct
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]
DEFAULT_GLB = ROOT / "apps/web/public/pet/pip-baby-v5-rig.glb"
TS_CLIPS = ROOT / "apps/web/src/pet3d/performance.ts"
MANIFEST = HERE / "SOURCE_MANIFEST.json"

RIG_MORPHS = {
    "blink",
    "half",
    "sleepy",
    "sad",
    "lid_raise",
    "smile",
    "joy",
    "o",
    "open_happy",
    "frown",
    "wavy",
    "tiny",
    "yawn",
    "brow_up",
    "brow_inner_up",
    "brow_down",
    "gaze_left",
    "gaze_right",
    "gaze_up",
    "gaze_down",
    "perk",
    "droop",
    "viseme_a",
    "viseme_e",
    "viseme_i",
    "viseme_o",
    "viseme_u",
    "viseme_m",
    "viseme_fv",
    "jaw_open",
}
EXPECTED_BONES = {
    "root",
    "hips",
    "spine_01",
    "spine_02",
    "chest",
    "neck",
    "head",
    "ear_L_1",
    "ear_L_2",
    "ear_R_1",
    "ear_R_2",
    "antenna_1",
    "antenna_2",
    "antenna_3",
    "tail_1",
    "tail_2",
    "tail_3",
    "tail_4",
    "tail_5",
    "scarf_1",
    "scarf_2",
    "scarf_3",
    "shoulder_L",
    "shoulder_R",
    "arm_L_1",
    "arm_L_2",
    "hand_L",
    "arm_R_1",
    "arm_R_2",
    "hand_R",
    "finger_L",
    "finger_L_in",
    "finger_L_out",
    "finger_R",
    "finger_R_in",
    "finger_R_out",
    "leg_L_1",
    "leg_L_2",
    "foot_L",
    "leg_R_1",
    "leg_R_2",
    "foot_R",
    "toe_L",
    "toe_L_in",
    "toe_L_out",
    "toe_R",
    "toe_R_in",
    "toe_R_out",
    "arm_L_twist",
    "arm_R_twist",
    "leg_L_twist",
    "leg_R_twist",
}
COMPONENT = {5126: ("f", 4), 5123: ("H", 2), 5121: ("B", 1)}


def read_glb(path):
    data = path.read_bytes()
    magic, version, _ = struct.unpack_from("<4sII", data, 0)
    if magic != b"glTF" or version != 2:
        raise SystemExit("GLB inválido")
    jlen = struct.unpack_from("<I", data, 12)[0]
    j = json.loads(data[20 : 20 + jlen])
    boff = 20 + jlen + 8
    return data, j, boff


def accessor(j, data, boff, idx):
    a = j["accessors"][idx]
    bv = j["bufferViews"][a["bufferView"]]
    fmt, size = COMPONENT[a["componentType"]]
    ncomp = {"SCALAR": 1, "VEC2": 2, "VEC3": 3, "VEC4": 4, "MAT4": 16}[a["type"]]
    off = boff + bv.get("byteOffset", 0) + a.get("byteOffset", 0)
    out = []
    for i in range(a["count"]):
        vals = struct.unpack_from("<" + fmt * ncomp, data, off + i * size * ncomp)
        out.append(vals if ncomp > 1 else vals[0])
    return out


def parse_clips():
    text = TS_CLIPS.read_text(encoding="utf-8")
    m = re.search(r"export const CLIPS[^=]*=\s*\{(.*?)\n\};", text, re.S)
    return {
        mm.group(1): (int(mm.group(2)) / 1000.0, mm.group(3) == "true")
        for mm in re.finditer(
            r"(\w+):\s*\{\s*durationMs:\s*(\d+),\s*loop:\s*(true|false)", m.group(1)
        )
    }


def sha256(path):
    h = hashlib.sha256()
    with path.open("rb") as fh:
        for chunk in iter(lambda: fh.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def main():
    glb = Path(sys.argv[1]).resolve() if len(sys.argv) > 1 else DEFAULT_GLB
    data, j, boff = read_glb(glb)
    errors = []
    if len(data) > 5_500_000:
        errors.append(f"presupuesto bytes {len(data)} > 5.5MB")
    morphs = set()
    for m in j.get("meshes", []):
        for n in (m.get("extras") or {}).get("targetNames", []) or []:
            morphs.add(n)
    if morphs != RIG_MORPHS:
        errors.append(
            f"morphs: faltan {sorted(RIG_MORPHS - morphs)} sobran {sorted(morphs - RIG_MORPHS)}"
        )
    if len(j.get("skins", [])) != 1:
        errors.append("skins != 1")
    joints = j["skins"][0]["joints"]
    names = [j["nodes"][i].get("name", "") for i in joints]
    if len(joints) != 52:
        errors.append(f"joints {len(joints)} != 52")
    if set(names) != EXPECTED_BONES:
        errors.append(
            f"huesos: faltan {sorted(EXPECTED_BONES - set(names))} sobran {sorted(set(names) - EXPECTED_BONES)}"
        )
    if any("ControlRig" in (n.get("name") or "") for n in j.get("nodes", [])):
        errors.append("ControlRig exportado")
    anims = j.get("animations", [])
    anames = [a.get("name") for a in anims]
    clips = parse_clips()
    if len(anims) != 51:
        errors.append(f"animaciones {len(anims)} != 51")
    for c in clips:
        if c not in anames:
            errors.append(f"falta clip {c}")
    for v in (
        "viseme_a",
        "viseme_e",
        "viseme_i",
        "viseme_o",
        "viseme_u",
        "viseme_m",
        "viseme_fv",
    ):
        if v not in anames:
            errors.append(f"falta {v}")
    if len([n for n in anames if n.startswith("face_")]) != 16:
        errors.append("face_* != 16")
    max_step = 0.0
    for anim in anims:
        nm = anim.get("name")
        if nm not in clips:
            continue
        exp_dur, exp_loop = clips[nm]
        dur = max(
            (j["accessors"][s["input"]]["max"][0] for s in anim["samplers"]),
            default=0.0,
        )
        if abs(dur - exp_dur) > 0.035:
            errors.append(f"duración {nm}: {dur:.3f} vs {exp_dur:.3f}")
        if exp_loop:
            for ch in anim["channels"]:
                smp = anim["samplers"][ch["sampler"]]
                vals = accessor(j, data, boff, smp["output"])
                a, b = vals[0], vals[-1]
                if isinstance(a, tuple):
                    diff = max(abs(a[i] - b[i]) for i in range(len(a)))
                else:
                    diff = abs(a - b)
                if diff > 1e-3:
                    errors.append(
                        f"bucle abierto {nm} {j['nodes'][ch['target']['node']].get('name')}.{ch['target']['path']}"
                    )
                    break
    # pesos normalizados
    for mesh in j.get("meshes", []):
        for prim in mesh.get("primitives", []):
            attrs = prim.get("attributes", {})
            if "WEIGHTS_0" not in attrs:
                continue
            ws = accessor(j, data, boff, attrs["WEIGHTS_0"])
            for w in ws[:: max(1, len(ws) // 200)]:
                s = sum(w)
                if abs(s - 1.0) > 0.02:
                    errors.append(
                        f"pesos no normalizados en {mesh.get('name')}: {s:.3f}"
                    )
                    break
    # manifiesto de fuentes
    if MANIFEST.exists():
        manifest = json.loads(MANIFEST.read_text(encoding="utf-8"))
        for rel, expected in manifest.get("files", {}).items():
            path = ROOT / rel
            if not path.exists():
                errors.append(f"MANIFEST falta {rel}")
            elif sha256(path) != expected:
                errors.append(f"MANIFEST hash distinto {rel}")
    else:
        errors.append("falta SOURCE_MANIFEST.json")
    summary = {
        "file": str(glb),
        "bytes": len(data),
        "nodes": len(j.get("nodes", [])),
        "meshes": len(j.get("meshes", [])),
        "morphs": len(morphs),
        "joints": len(joints),
        "animations": len(anims),
        "faces": sum(1 for n in anames if n.startswith("face_")),
        "valid": not errors,
        "errors": errors,
    }
    print(json.dumps(summary, indent=2, ensure_ascii=False))
    return 1 if errors else 0


if __name__ == "__main__":
    raise SystemExit(main())
