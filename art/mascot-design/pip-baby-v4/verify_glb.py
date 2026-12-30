#!/usr/bin/env python3
"""Verifica la validez básica del GLB de Pip V4 / su rig facial (sin dependencias externas).

Uso:
    python3 verify_glb.py [ruta.glb] [--require blink,half,...]

Si el nombre del archivo contiene "rig" se exige por defecto el juego de
morphs canónicos del rig de Pip V4. `--require` permite exigir otro conjunto.
"""

import argparse
import json
import os
import struct
import sys

RIG_REQUIRED_BONES = (
    "leg_L_1",
    "leg_L_2",
    "foot_L",
    "toe_L",
    "leg_R_1",
    "leg_R_2",
    "foot_R",
    "toe_R",
    "hand_L",
    "hand_R",
)
RIG_REQUIRED_ANIMATIONS = (
    "walk_loop",
    "trot_loop",
    "stand_idle",
    "sit_to_stand",
    "stand_to_sit",
    "turn_left",
    "turn_right",
)
RIG_REQUIRED_MORPHS = (
    "blink",
    "half",
    "sleepy",
    "sad",
    "lid_raise",
    "brow_up",
    "brow_inner_up",
    "brow_down",
    "smile",
    "open_happy",
    "o",
    "frown",
    "wavy",
    "tiny",
    "yawn",
    "joy",
    "perk",
    "droop",
    "gaze_left",
    "gaze_right",
    "gaze_up",
    "gaze_down",
)

parser = argparse.ArgumentParser()
parser.add_argument(
    "path",
    nargs="?",
    default=os.path.join(os.path.dirname(os.path.abspath(__file__)), "pip_baby_v4.glb"),
)
parser.add_argument("--require", default="", help="lista separada por comas")
args = parser.parse_args()
path = args.path

data = open(path, "rb").read()
magic, ver, length = struct.unpack("<4sII", data[:12])
assert magic == b"glTF" and ver == 2 and length == len(data), "cabecera GLB inválida"
off = 12
chunks = []
while off < len(data):
    clen, ctype = struct.unpack("<I4s", data[off : off + 8])
    chunks.append((ctype, data[off + 8 : off + 8 + clen]))
    off += 8 + clen
assert chunks[0][0] == b"JSON" and chunks[1][0] == b"BIN\x00", "chunks GLB inválidos"
j = json.loads(chunks[0][1])
nodes = j.get("nodes", [])
meshes = j.get("meshes", [])
tris = 0
attrs = set()
for m in meshes:
    for pr in m["primitives"]:
        attrs.update(pr["attributes"].keys())
        if "indices" in pr:
            tris += j["accessors"][pr["indices"]]["count"] // 3

morphs = set()
morph_meshes = []
for m in meshes:
    target_names = m.get("extras", {}).get("targetNames", [])
    has_targets = any(pr.get("targets") for pr in m["primitives"])
    if target_names and has_targets:
        morph_meshes.append(m.get("name", ""))
        morphs.update(target_names)

required = [n.strip() for n in args.require.split(",") if n.strip()]
if not required and "rig" in os.path.basename(path).lower():
    required = list(RIG_REQUIRED_MORPHS)
missing_required = sorted(set(required) - morphs)

names = [n.get("name", "") for n in nodes]
is_rig = "rig" in os.path.basename(path).lower()
missing_required_bones = sorted(set(RIG_REQUIRED_BONES) - set(names)) if is_rig else []
animation_names = [a.get("name", "") for a in j.get("animations", [])]
missing_required_animations = (
    sorted(set(RIG_REQUIRED_ANIMATIONS) - set(animation_names)) if is_rig else []
)
summary = {
    "file": path,
    "bytes": len(data),
    "nodes": len(nodes),
    "meshes": len(meshes),
    "materials": len(j.get("materials", [])),
    "textures": len(j.get("textures", [])),
    "images": [(i.get("name"), i.get("mimeType")) for i in j.get("images", [])],
    "tris": tris,
    "attributes": sorted(attrs),
    "extensionsUsed": j.get("extensionsUsed", []),
    "skins": len(j.get("skins", [])),
    "animations": len(j.get("animations", [])),
    "cameras": len(j.get("cameras", [])),
    "has_lights": "KHR_lights_punctual" in j.get("extensionsUsed", []),
    "has_camera_node": any("camera" in n for n in nodes),
    "has_ghost_cube": any(n in ("Cube", "Cube.001") for n in names),
    "textured_materials": [
        m["name"]
        for m in j.get("materials", [])
        if "baseColorTexture" in m.get("pbrMetallicRoughness", {})
    ],
    "morphs": sorted(morphs),
    "morph_meshes": len(morph_meshes),
    "missing_required_morphs": missing_required,
    "missing_required_bones": missing_required_bones,
    "missing_required_animations": missing_required_animations,
}
# comprobar que las imágenes JPEG no llevan perfil ICC (Chromium rechaza el de OIIO)
bin_data = chunks[1][1]
icc_ok = True
for im in j.get("images", []):
    bv = j["bufferViews"][im["bufferView"]]
    raw = bin_data[bv.get("byteOffset", 0) : bv.get("byteOffset", 0) + bv["byteLength"]]
    if raw[:2] == b"\xff\xd8" and b"ICC_PROFILE" in raw:
        icc_ok = False
summary["images_without_icc"] = icc_ok


def _read_floats(gltf, binary, acc_idx, ncomp):
    import struct

    acc = gltf["accessors"][acc_idx]
    bv = gltf["bufferViews"][acc["bufferView"]]
    if acc.get("componentType") != 5126:
        return []
    start = bv.get("byteOffset", 0) + acc.get("byteOffset", 0)
    stride = bv.get("byteStride", 4 * ncomp)
    return [
        struct.unpack_from("<" + "f" * ncomp, binary, start + i * stride)
        for i in range(acc["count"])
    ]


def _angle_deg(q1, q2):
    import math

    dot = abs(sum(a * b for a, b in zip(q1, q2)))
    dot = min(1.0, max(-1.0, dot))
    return math.degrees(2.0 * math.acos(dot))


max_delta_by_bone = {}
for anim in j.get("animations", []):
    for ch in anim.get("channels", []):
        target = ch.get("target", {})
        if target.get("path") != "rotation":
            continue
        name = nodes[target.get("node", 0)].get("name", "")
        if name not in ("head", "neck", "chest", "spine", "hips", "root"):
            continue
        sampler = anim["samplers"][ch["sampler"]]
        vals = _read_floats(j, bin_data, sampler["output"], 4)
        if len(vals) < 2:
            continue
        delta = max(_angle_deg(vals[i - 1], vals[i]) for i in range(1, len(vals)))
        max_delta_by_bone[name] = max(max_delta_by_bone.get(name, 0.0), delta)
summary["max_rotation_delta_deg_by_bone"] = {
    k: round(v, 2) for k, v in sorted(max_delta_by_bone.items())
}
animation_sanity_ok = all(v <= 25.0 for v in max_delta_by_bone.values())
summary["animation_sanity_ok"] = animation_sanity_ok
rig_animation_ok = "rig" not in os.path.basename(path).lower() or (
    summary["skins"] >= 1 and summary["animations"] >= 1
)
summary["valid"] = (
    summary["meshes"] > 0
    and summary["textures"] == 5
    and summary["tris"] > 10000
    and not summary["has_ghost_cube"]
    and not summary["has_camera_node"]
    and not summary["has_lights"]
    and icc_ok
    and not missing_required
    and not missing_required_bones
    and not missing_required_animations
    and rig_animation_ok
    and animation_sanity_ok
)
print(json.dumps(summary, indent=2, ensure_ascii=False))
sys.exit(0 if summary["valid"] else 1)
