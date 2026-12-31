#!/usr/bin/env python3
"""Validador de contrato del GLB de Pip V4 / Meli (Fase 7).

Comprueba estructura, presupuestos, esqueleto/skin, morphs, las 51
animaciones (28 corporales + 23 faciales portables), duraciones contra
`CLIPS` (performance.ts), bucles, velocidades máximas, pesos, canales
`weights` portables y texturas. Sin dependencias externas.

Uso: python3 verify_glb.py [ruta.glb] [--require a,b]
Salida: JSON con `valid`, `errors`, `warnings` y métricas; exit 0/1.
"""

import argparse
import json
import math
import os
import re
import struct
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
DEFAULT_GLB = os.path.join(HERE, "pip_baby_v4_rig.glb")
DEFAULT_TS = os.path.normpath(
    os.path.join(
        HERE, "..", "..", "..", "apps", "web", "src", "pet3d", "performance.ts"
    )
)

EXPECTED_JOINTS = {
    "root",
    "hips",
    "spine",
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
    "scarf_1",
    "scarf_2",
    "scarf_3",
    "arm_L_1",
    "arm_L_2",
    "hand_L",
    "arm_L_twist",
    "arm_R_1",
    "arm_R_2",
    "hand_R",
    "arm_R_twist",
    "leg_L_1",
    "leg_L_2",
    "foot_L",
    "toe_L",
    "leg_L_twist",
    "leg_R_1",
    "leg_R_2",
    "foot_R",
    "toe_R",
    "leg_R_twist",
}
TWIST_JOINTS = {"arm_L_twist", "arm_R_twist", "leg_L_twist", "leg_R_twist"}
EXPECTED_MORPHS = {
    "blink",
    "brow_down",
    "brow_inner_up",
    "brow_up",
    "droop",
    "frown",
    "gaze_down",
    "gaze_left",
    "gaze_right",
    "gaze_up",
    "half",
    "jaw_open",
    "joy",
    "lid_raise",
    "o",
    "open_happy",
    "perk",
    "sad",
    "sleepy",
    "smile",
    "tiny",
    "viseme_a",
    "viseme_e",
    "viseme_fv",
    "viseme_i",
    "viseme_m",
    "viseme_o",
    "viseme_u",
    "wavy",
    "yawn",
}
VISEME_MORPHS = {
    "viseme_a",
    "viseme_e",
    "viseme_i",
    "viseme_o",
    "viseme_u",
    "viseme_m",
    "viseme_fv",
}
EXPECTED_BODY_ANIMS = {
    "idle_breath",
    "idle_bored",
    "idle_look",
    "idle_shift",
    "idle_yawn",
    "idle_stretch",
    "greet_wave",
    "happy_bounce",
    "learn_eureka",
    "curious_tilt",
    "confused_hmm",
    "think_paw",
    "speaking_base",
    "listening_base",
    "error_deflate",
    "sleep_enter",
    "sleep_loop",
    "wake_stretch",
    "eat_chew",
    "play_jump",
    "affection_nuzzle",
    "stand_idle",
    "sit_to_stand",
    "stand_to_sit",
    "walk_loop",
    "trot_loop",
    "turn_left",
    "turn_right",
}
EXPECTED_FACE_ANIMS = {
    "face_idle",
    "face_listening",
    "face_thinking",
    "face_speaking",
    "face_happy",
    "face_learn",
    "face_curious",
    "face_confused",
    "face_eat",
    "face_play",
    "face_affection",
    "face_sleep",
    "face_error",
    "face_surprise",
    "face_delight",
    "face_yawn",
}
EXPECTED_VISEME_ANIMS = {
    "viseme_a",
    "viseme_e",
    "viseme_i",
    "viseme_o",
    "viseme_u",
    "viseme_m",
    "viseme_fv",
}
EXPECTED_ANIMS = EXPECTED_BODY_ANIMS | EXPECTED_FACE_ANIMS | EXPECTED_VISEME_ANIMS
EXPECTED_MATERIALS = {
    "PipV4_Mat_EarOuter",
    "PipV4_Mat_PlushBody",
    "PipV4_Mat_Brow",
    "PipV4_Mat_PlushTail",
    "PipV4_Mat_EarInner",
    "PipV4_Mat_Eye",
    "PipV4_Mat_Glint",
    "PipV4_Mat_GlintSmall",
    "PipV4_Mat_Head",
    "PipV4_Mat_LidLower",
    "PipV4_Mat_Lip",
    "PipV4_Mat_Mouth",
    "PipV4_Mat_Nose",
    "PipV4_Mat_Orb",
    "PipV4_Mat_ScarfKnit",
    "PipV4_Mat_ScarfTealYarn",
    "PipV4_Mat_Tongue",
    "PipV4_Mat_LidDark",
    "PipV4_Mat_LidSkin",
}
EXPECTED_IMAGES = {
    "inner_ear",
    "eye_albedo",
    "head_albedo",
    "scarf_normal",
    "scarf_albedo",
}
BUDGETS = {
    "bytes": 5_500_000,
    "tris": 60_000,
    "verts": 30_000,
    "meshes": 25,
    "prims": 25,
    "image_bytes": 450_000,
}
# trot_loop (0.6 s) alcanza 33.03 deg/frame en foot_R por diseño; el resto <=13.6
MAX_STEP_DEG = 35.0
MAX_DURATION_ERR_S = 0.035
LOOP_ROT_DEG = 0.25
LOOP_TRANS = 0.002
LOOP_SCALE = 0.002
WEIGHT_NORM_TOL = 0.02

FORBIDDEN_NODE_PARTS = (
    "PipV4_ControlRig",
    "IK_foot",
    "IK_hand",
    "POLE_knee",
    "POLE_elbow",
    "F6TMP_",
    "Cube",
)

COMP = {
    5120: ("b", 1),
    5121: ("B", 1),
    5122: ("h", 2),
    5123: ("H", 2),
    5125: ("I", 4),
    5126: ("f", 4),
}
NCOMP = {"SCALAR": 1, "VEC2": 2, "VEC3": 3, "VEC4": 4, "MAT2": 4, "MAT3": 9, "MAT4": 16}


def parse_clips_ts(path):
    """Extrae {nombre: (duration_ms, loop)} de CLIPS en performance.ts."""
    try:
        text = open(path, encoding="utf-8").read()
    except OSError:
        return {}, False
    m = re.search(r"export const CLIPS[^=]*=\s*\{(.*?)\n\};", text, re.S)
    if not m:
        return {}, False
    block = m.group(1)
    out = {}
    for mm in re.finditer(
        r"(\w+):\s*\{\s*durationMs:\s*(\d+),\s*loop:\s*(true|false)", block
    ):
        out[mm.group(1)] = (int(mm.group(2)), mm.group(3) == "true")
    return out, True


def load_glb(path):
    data = open(path, "rb").read()
    magic, ver, length = struct.unpack("<4sII", data[:12])
    if magic != b"glTF" or ver != 2:
        raise ValueError("cabecera GLB inválida")
    if length != len(data):
        raise ValueError("longitud del GLB incoherente")
    off = 12
    chunks = []
    while off < len(data):
        clen, ctype = struct.unpack("<I4s", data[off : off + 8])
        chunks.append((ctype, data[off + 8 : off + 8 + clen]))
        off += 8 + clen
    if len(chunks) < 2 or chunks[0][0] != b"JSON" or chunks[1][0] != b"BIN\x00":
        raise ValueError("chunks GLB inválidos")
    j = json.loads(chunks[0][1])
    return j, chunks[1][1], len(data)


class GLBReader:
    def __init__(self, j, binary):
        self.j = j
        self.b = binary
        self.cache = {}
        self.errors = []

    def acc_info(self, idx):
        if idx < 0 or idx >= len(self.j.get("accessors", [])):
            raise IndexError(f"accessor {idx} fuera de rango")
        return self.j["accessors"][idx]

    def floats(self, idx):
        if idx in self.cache:
            return self.cache[idx]
        a = self.acc_info(idx)
        bv_idx = a.get("bufferView")
        if bv_idx is None:
            vals = [0.0] * (a["count"] * NCOMP[a["type"]])
            self.cache[idx] = vals
            return vals
        bv = self.j["bufferViews"][bv_idx]
        n = NCOMP[a["type"]]
        fmt, size = COMP[a["componentType"]]
        if a["componentType"] not in (5126,):
            # normalizado entero -> float
            raise ValueError(f"accessor {idx} no es float")
        stride = bv.get("byteStride", size * n)
        off = bv.get("byteOffset", 0) + a.get("byteOffset", 0)
        raw = self.b
        vals = []
        for i in range(a["count"]):
            vals.extend(struct.unpack_from("<" + fmt * n, raw, off + i * stride))
        self.cache[idx] = vals
        return vals

    def ints(self, idx):
        a = self.acc_info(idx)
        bv_idx = a.get("bufferView")
        if bv_idx is None:
            return [0] * (a["count"] * NCOMP[a["type"]])
        bv = self.j["bufferViews"][bv_idx]
        n = NCOMP[a["type"]]
        fmt, size = COMP[a["componentType"]]
        stride = bv.get("byteStride", size * n)
        off = bv.get("byteOffset", 0) + a.get("byteOffset", 0)
        vals = []
        for i in range(a["count"]):
            vals.extend(struct.unpack_from("<" + fmt * n, self.b, off + i * stride))
        return vals


def ang_between(q1, q2):
    dot = abs(sum(a * b for a, b in zip(q1, q2)))
    dot = min(1.0, max(-1.0, dot))
    return math.degrees(2.0 * math.acos(dot))


def qnorm(q):
    return math.sqrt(sum(x * x for x in q))


def validate(path, require_extra="", ts_path=DEFAULT_TS):
    errors = []
    warnings = []
    metrics = {}

    def err(code, msg):
        errors.append(f"{code}: {msg}")

    try:
        j, bin_data, size = load_glb(path)
    except Exception as exc:
        return {
            "file": path,
            "valid": False,
            "errors": [f"GLB_PARSE: {exc}"],
            "warnings": [],
        }
    r = GLBReader(j, bin_data)
    nodes = j.get("nodes", [])
    node_names = [n.get("name", "") for n in nodes]
    metrics["file"] = path
    metrics["bytes"] = size

    # ---------------- estructura / presupuestos ----------------
    if size > BUDGETS["bytes"]:
        err("BUDGET_BYTES", f"{size} > {BUDGETS['bytes']}")
    if len(j.get("buffers", [])) != 1:
        err("BUFFER_COUNT", "se esperaba exactamente 1 buffer")
    else:
        if j["buffers"][0].get("uri"):
            err("BUFFER_URI", "buffer externo no permitido")
        if j["buffers"][0].get("byteLength", -1) != len(bin_data):
            err("BUFFER_LEN", "buffers[0].byteLength != tamaño BIN")
    # bufferViews dentro de BIN y accessors dentro de bufferViews
    for bi, bv in enumerate(j.get("bufferViews", [])):
        off = bv.get("byteOffset", 0)
        ln = bv.get("byteLength", 0)
        if off < 0 or ln < 0 or off + ln > len(bin_data):
            err("BUFFERVIEW_BOUNDS", f"bufferView {bi} fuera de límites")
    for ai, a in enumerate(j.get("accessors", [])):
        bvi = a.get("bufferView")
        if bvi is not None:
            if (
                not isinstance(bvi, int)
                or bvi < 0
                or bvi >= len(j.get("bufferViews", []))
            ):
                err("ACCESSOR_BV", f"accessor {ai} bufferView inválido")
                continue
            n = NCOMP.get(a.get("type"))
            fmt_size = COMP.get(a.get("componentType"), (None, 0))[1]
            if n is None or fmt_size == 0:
                err("ACCESSOR_TYPE", f"accessor {ai} tipo/componente desconocido")
                continue
            need = a.get("count", 0) * n * fmt_size
            bv = j["bufferViews"][bvi]
            stride = bv.get("byteStride")
            avail = bv.get("byteLength", 0) - a.get("byteOffset", 0)
            if stride:
                avail = max(0, (a.get("count", 0) - 1) * stride + n * fmt_size)
            if need > avail + 4:
                err("ACCESSOR_BOUNDS", f"accessor {ai} excede bufferView")
        if not isinstance(a.get("count"), int) or a.get("count", 0) <= 0:
            err("ACCESSOR_COUNT", f"accessor {ai} count inválido")

    for nm in node_names:
        if any(part in nm for part in FORBIDDEN_NODE_PARTS):
            err("FORBIDDEN_NODE", f"nodo no permitido: {nm}")
    # ---------------- escena / mallas ----------------
    meshes = j.get("meshes", [])
    total_tris = 0
    total_verts = 0
    total_prims = 0
    used_materials = set()
    morph_union = set()
    morph_by_mesh = {}
    for mi, m in enumerate(meshes):
        names = m.get("extras", {}).get("targetNames", [])
        if len(set(names)) != len(names):
            err("MORPH_DUP", f"{m.get('name')} targetNames duplicados")
        morph_by_mesh[m.get("name", "")] = names
        morph_union.update(names)
        for pr in m.get("primitives", []):
            total_prims += 1
            at = pr.get("attributes", {})
            if "POSITION" not in at:
                err("PRIM_POS", f"{m.get('name')} sin POSITION")
                continue
            pc = j["accessors"][at["POSITION"]]["count"]
            total_verts += pc
            for k in ("NORMAL", "TEXCOORD_0", "JOINTS_0", "WEIGHTS_0"):
                if k in at and j["accessors"][at[k]]["count"] != pc:
                    err("PRIM_COUNT", f"{m.get('name')} {k} count != POSITION")
            if "indices" not in pr:
                err("PRIM_INDEX", f"{m.get('name')} sin indices")
            else:
                ic = j["accessors"][pr["indices"]]["count"]
                if ic % 3 != 0:
                    err("PRIM_TRIS", f"{m.get('name')} indices %3 != 0")
                total_tris += ic // 3
                idx_vals = r.ints(pr["indices"])
                if idx_vals and (min(idx_vals) < 0 or max(idx_vals) >= pc):
                    err("PRIM_INDEX_RANGE", f"{m.get('name')} índice fuera de rango")
            if "material" in pr:
                if pr["material"] < 0 or pr["material"] >= len(j.get("materials", [])):
                    err("PRIM_MAT", f"{m.get('name')} material inválido")
                else:
                    used_materials.add(j["materials"][pr["material"]].get("name"))
            raw_targets = pr.get("targets", [])
            if len(raw_targets) != len(names):
                err(
                    "MORPH_COUNT",
                    f"{m.get('name')} targets {len(raw_targets)} != targetNames {len(names)}",
                )
            for t in raw_targets:
                for attr, acc_idx in t.items():
                    a = j["accessors"][acc_idx]
                    if a["count"] != pc:
                        err(
                            "MORPH_ACCESSOR_COUNT",
                            f"{m.get('name')} target {attr} count != POSITION",
                        )
                    if a.get("min") and max(abs(x) for x in a["min"]) > 50:
                        err("MORPH_RANGE", f"{m.get('name')} morph out of range")
            # skinning weights
            if "WEIGHTS_0" in at and "JOINTS_0" in at:
                W = r.floats(at["WEIGHTS_0"])
                Ji = r.ints(at["JOINTS_0"])
                acc_w = j["accessors"][at["WEIGHTS_0"]]
                maxw = {5126: 1.0, 5123: 65535.0, 5121: 255.0}.get(
                    acc_w["componentType"], 1.0
                )
                unweighted = 0
                badnorm = 0
                badjoint = 0
                for vi in range(pc):
                    w = [x / maxw for x in W[vi * 4 : vi * 4 + 4]]
                    s = sum(w)
                    if s < 0.5:
                        unweighted += 1
                    elif abs(s - 1.0) > WEIGHT_NORM_TOL:
                        badnorm += 1
                    for k in range(4):
                        if w[k] > 0.01:
                            jn = Ji[vi * 4 + k]
                            if jn < 0 or jn >= len(
                                j.get("skins", [{}])[0].get("joints", [])
                            ):
                                badjoint += 1
                if unweighted or badnorm or badjoint:
                    err(
                        "WEIGHTS_INVALID",
                        f"{m.get('name')} unweighted={unweighted} badnorm={badnorm} badjoint={badjoint}",
                    )
            elif "JOINTS_0" in at or "WEIGHTS_0" in at:
                err("WEIGHTS_HALF", f"{m.get('name')} solo tiene uno de JOINTS/WEIGHTS")
        # morph critical per mesh
    for mn, req in {
        "PipV4_Head_Mesh": {"jaw_open", "joy", "perk", "droop"},
        "PipV4_Mouth_Mesh": VISEME_MORPHS | {"jaw_open"},
        "PipV4_LowerLip_Mesh": VISEME_MORPHS | {"jaw_open"},
        "PipV4_Tongue_Mesh": VISEME_MORPHS | {"jaw_open"},
    }.items():
        if mn not in morph_by_mesh:
            err("MESH_MISSING", f"falta malla {mn}")
        elif not req.issubset(set(morph_by_mesh[mn])):
            err(
                "MORPH_MESH", f"{mn} sin morphs: {sorted(req - set(morph_by_mesh[mn]))}"
            )
    if morph_union != EXPECTED_MORPHS:
        err(
            "MORPHS_SET",
            f"faltan={sorted(EXPECTED_MORPHS - morph_union)} sobran={sorted(morph_union - EXPECTED_MORPHS)}",
        )
    metrics["morphs"] = sorted(morph_union)

    # ---------------- materiales / texturas ----------------
    mats = [m.get("name") for m in j.get("materials", [])]
    if set(mats) != EXPECTED_MATERIALS or len(mats) != len(EXPECTED_MATERIALS):
        err("MATERIALS_SET", f"materiales distintos: {len(mats)}")
    metrics["materials"] = len(mats)
    images = j.get("images", [])
    img_names = [im.get("name", "") for im in images]
    if len(images) != 5 or set(img_names) != EXPECTED_IMAGES:
        err(
            "IMAGES_SET",
            f"imágenes esperadas 5 {sorted(EXPECTED_IMAGES)}, hay {len(images)} {img_names}",
        )
    img_bytes_total = 0
    for im in images:
        if im.get("uri"):
            err("IMAGE_URI", "imagen externa no permitida")
        bvi = im.get("bufferView")
        if bvi is None or bvi < 0 or bvi >= len(j.get("bufferViews", [])):
            err("IMAGE_BV", f"imagen {im.get('name')} sin bufferView válido")
            continue
        bv = j["bufferViews"][bvi]
        raw = bin_data[
            bv.get("byteOffset", 0) : bv.get("byteOffset", 0) + bv["byteLength"]
        ]
        img_bytes_total += len(raw)
        if raw[:2] != b"\xff\xd8":
            err("IMAGE_FORMAT", f"{im.get('name')} no es JPEG")
        if b"ICC_PROFILE" in raw:
            err("IMAGE_ICC", f"{im.get('name')} lleva perfil ICC")
    if img_bytes_total > BUDGETS["image_bytes"]:
        err("BUDGET_IMAGES", f"{img_bytes_total} > {BUDGETS['image_bytes']}")
    metrics["image_bytes"] = img_bytes_total

    # ---------------- skin / esqueleto ----------------
    skins = j.get("skins", [])
    if len(skins) != 1:
        err("SKIN_COUNT", f"skins={len(skins)}")
    joint_names = []
    if skins:
        sk = skins[0]
        joints = sk.get("joints", [])
        if len(joints) != len(EXPECTED_JOINTS):
            err("JOINT_COUNT", f"joints={len(joints)} != {len(EXPECTED_JOINTS)}")
        joint_names = [nodes[i].get("name", "") for i in joints if 0 <= i < len(nodes)]
        if set(joint_names) != EXPECTED_JOINTS:
            err(
                "JOINT_NAMES",
                f"faltan={sorted(EXPECTED_JOINTS - set(joint_names))} sobran={sorted(set(joint_names) - EXPECTED_JOINTS)}",
            )
        ibm = sk.get("inverseBindMatrices")
        if ibm is None or j["accessors"][ibm].get("count") != len(joints):
            err("IBM_COUNT", "inverseBindMatrices count != joints")
    if not any(nn == "PipV4_Orb" for nn in node_names):
        err("ORB_MISSING", "falta el nodo PipV4_Orb")
    metrics["joints"] = len(joint_names)

    # pesos usados por hueso (twist debe tener peso)
    used_joint = set()
    for m in meshes:
        for pr in m.get("primitives", []):
            at = pr.get("attributes", {})
            if "WEIGHTS_0" in at and "JOINTS_0" in at:
                W = r.floats(at["WEIGHTS_0"])
                Ji = r.ints(at["JOINTS_0"])
                acc_w = j["accessors"][at["WEIGHTS_0"]]
                maxw = {5126: 1.0, 5123: 65535.0, 5121: 255.0}.get(
                    acc_w["componentType"], 1.0
                )
                for vi in range(len(W) // 4):
                    for k in range(4):
                        if W[vi * 4 + k] / maxw > 0.01:
                            jn = Ji[vi * 4 + k]
                            if 0 <= jn < len(joint_names):
                                used_joint.add(joint_names[jn])
    if not TWIST_JOINTS.issubset(used_joint):
        err("TWIST_WEIGHTS", f"twist sin peso: {sorted(TWIST_JOINTS - used_joint)}")

    # ---------------- presupuestos geométricos ----------------
    metrics.update(
        {
            "tris": total_tris,
            "verts": total_verts,
            "prims": total_prims,
            "meshes": len(meshes),
            "nodes": len(nodes),
            "materials": len(mats),
        }
    )
    if total_tris > BUDGETS["tris"] or total_tris < 10_000:
        err("BUDGET_TRIS", f"tris={total_tris}")
    if total_verts > BUDGETS["verts"]:
        err("BUDGET_VERTS", f"verts={total_verts}")
    if len(meshes) > BUDGETS["meshes"]:
        err("BUDGET_MESHES", f"meshes={len(meshes)}")
    if total_prims > BUDGETS["prims"]:
        err("BUDGET_PRIMS", f"prims={total_prims}")

    # ---------------- animaciones ----------------
    clips_ts, clips_ok = parse_clips_ts(ts_path)
    if not clips_ok or len(clips_ts) < len(EXPECTED_BODY_ANIMS):
        err("CLIPS_PARSE", f"no se pudieron leer CLIPS de {ts_path} ({len(clips_ts)})")
    anims = j.get("animations", [])
    anim_names = [a.get("name", "") for a in anims]
    if set(anim_names) != EXPECTED_ANIMS or len(anim_names) != len(EXPECTED_ANIMS):
        err(
            "ANIMS_SET",
            f"faltan={sorted(EXPECTED_ANIMS - set(anim_names))} sobran={sorted(set(anim_names) - EXPECTED_ANIMS)}",
        )
    metrics["animations"] = len(anim_names)
    max_step_overall = 0.0
    max_step_bone = ""
    max_dur_err = 0.0
    loop_errors = 0
    for a in anims:
        name = a.get("name", "")
        is_body = name in EXPECTED_BODY_ANIMS
        is_face = name in EXPECTED_FACE_ANIMS or name in EXPECTED_VISEME_ANIMS
        channels = a.get("channels", [])
        samplers = a.get("samplers", [])
        if not channels or not samplers:
            err("ANIM_EMPTY", f"{name}")
            continue
        max_t = 0.0
        min_t = 1e9
        covered = set()
        weights_channels = 0
        for ch in channels:
            tgt = ch.get("target", {})
            ni = tgt.get("node", -1)
            path = tgt.get("path", "")
            if ni < 0 or ni >= len(nodes):
                err("ANIM_NODE", f"{name} nodo inválido")
                continue
            if ch.get("sampler", -1) < 0 or ch["sampler"] >= len(samplers):
                err("ANIM_SAMPLER", f"{name} sampler inválido")
                continue
            s = samplers[ch["sampler"]]
            times = r.floats(s["input"])
            if not times or any(not math.isfinite(t) for t in times):
                err("ANIM_TIME", f"{name} tiempos inválidos")
                continue
            if any(times[i] > times[i + 1] + 1e-6 for i in range(len(times) - 1)):
                err("ANIM_TIME_ORDER", f"{name} tiempos no crecientes")
            max_t = max(max_t, times[-1])
            min_t = min(min_t, times[0])
            nm = node_names[ni]
            if path == "weights":
                weights_channels += 1
                if is_body:
                    err("ANIM_WEIGHTS_BODY", f"{name} no debe animar weights")
                mesh_idx = nodes[ni].get("mesh")
                if mesh_idx is None or mesh_idx >= len(meshes):
                    err("ANIM_WEIGHTS_NODE", f"{name} weights sobre nodo sin mesh")
                    continue
                tn = meshes[mesh_idx].get("extras", {}).get("targetNames", [])
                if not tn:
                    err("ANIM_WEIGHTS_MORPHS", f"{name} weights sobre mesh sin morphs")
                vals = r.floats(s["output"])
                if len(vals) != len(times) * len(tn):
                    err(
                        "ANIM_WEIGHTS_COUNT",
                        f"{name}.{nm} output {len(vals)} != keys*morphs {len(times) * len(tn)}",
                    )
                if any(not math.isfinite(v) or v < -1e-4 or v > 1.0001 for v in vals):
                    err("ANIM_WEIGHTS_RANGE", f"{name}.{nm} valor fuera de [0,1]")
                continue
            if is_face:
                err(
                    "ANIM_FACE_NON_WEIGHT",
                    f"{name} solo debe animar weights (tiene {path})",
                )
                continue
            if path not in ("rotation", "translation", "scale"):
                err("ANIM_PATH", f"{name} path desconocido {path}")
                continue
            covered.add((nm, path))
            vals = r.floats(s["output"])
            ncomp = 4 if path == "rotation" else 3
            if len(vals) != len(times) * ncomp:
                err("ANIM_COUNT", f"{name}.{nm}.{path} count inválido")
                continue
            if any(not math.isfinite(v) for v in vals):
                err("ANIM_NAN", f"{name}.{nm}.{path} NaN/Inf")
                continue
            frames = [
                tuple(vals[i * ncomp : (i + 1) * ncomp]) for i in range(len(times))
            ]
            if path == "rotation":
                for q in frames:
                    if abs(qnorm(q) - 1.0) > 0.02:
                        err("ANIM_QUAT_NORM", f"{name}.{nm} cuaternión no normalizado")
                        break
                for i in range(1, len(frames)):
                    ang = ang_between(frames[i - 1], frames[i])
                    if ang > max_step_overall:
                        max_step_overall = ang
                        max_step_bone = f"{name}:{nm}"
                    if ang > MAX_STEP_DEG:
                        err("ANIM_STEP", f"{name}.{nm} salto {ang:.1f}°/frame")
                        break
            else:
                if path == "scale" and any(
                    min(q) <= 0.05 or max(q) >= 4.0 for q in frames
                ):
                    err("ANIM_SCALE", f"{name}.{nm} escala fuera de rango")
        if is_body:
            if weights_channels:
                pass
            missing_joints = EXPECTED_JOINTS - {nm for nm, _ in covered}
            if missing_joints:
                err(
                    "ANIM_JOINTS",
                    f"{name} sin canales para {sorted(missing_joints)[:5]}",
                )
            if clips_ok and name in clips_ts:
                dur_ms, loop = clips_ts[name]
                exp = dur_ms / 1000.0
                err_s = abs(max_t - exp)
                max_dur_err = max(max_dur_err, err_s)
                if err_s > MAX_DURATION_ERR_S:
                    err("ANIM_DURATION", f"{name} dur {max_t:.3f}s != CLIPS {exp:.3f}s")
                if loop:
                    # cierre de bucle en todos sus canales
                    for ch in channels:
                        tgt = ch.get("target", {})
                        path = tgt.get("path", "")
                        if path == "weights":
                            continue
                        s = samplers[ch["sampler"]]
                        vals = r.floats(s["output"])
                        ncomp = 4 if path == "rotation" else 3
                        if len(vals) < 2 * ncomp:
                            continue
                        first = vals[:ncomp]
                        last = vals[-ncomp:]
                        if path == "rotation":
                            d = ang_between(first, last)
                            if d > LOOP_ROT_DEG:
                                err(
                                    "ANIM_LOOP_ROT",
                                    f"{name}.{node_names[tgt['node']]} Δ={d:.2f}°",
                                )
                                loop_errors += 1
                                break
                        else:
                            d = max(abs(x - y) for x, y in zip(first, last))
                            lim = LOOP_TRANS if path == "translation" else LOOP_SCALE
                            if d > lim:
                                err(
                                    "ANIM_LOOP_XFORM",
                                    f"{name}.{node_names[tgt['node']]} Δ={d:.4f}",
                                )
                                loop_errors += 1
                                break
        if is_face and weights_channels == 0:
            err("ANIM_FACE_EMPTY", f"{name} sin canales weights")
    metrics["max_step_deg"] = round(max_step_overall, 2)
    metrics["max_step_bone"] = max_step_bone
    metrics["max_duration_err_s"] = round(max_dur_err, 4)
    metrics["loop_errors"] = loop_errors

    for extra in [x.strip() for x in require_extra.split(",") if x.strip()]:
        if extra not in morph_union:
            err("REQUIRED_MORPH", f"falta morph requerido {extra}")

    metrics["valid"] = len(errors) == 0
    metrics["errors"] = errors
    metrics["warnings"] = warnings
    return metrics


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("path", nargs="?", default=DEFAULT_GLB)
    ap.add_argument("--require", default="")
    ap.add_argument("--ts", default=DEFAULT_TS)
    args = ap.parse_args()
    summary = validate(args.path, args.require, args.ts)
    print(json.dumps(summary, indent=2, ensure_ascii=False))
    sys.exit(0 if summary.get("valid") else 1)


if __name__ == "__main__":
    main()
