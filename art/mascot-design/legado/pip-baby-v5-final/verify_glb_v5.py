#!/usr/bin/env python3
"""Verificador del activo Pip V5 (GLB público + manifiesto de fuentes).

Uso: python3 art/mascot-design/pip-baby-v5/verify_glb_v5.py [ruta.glb]
Comprueba presupuesto, morphs, animaciones, duraciones/loops contra
`performance.ts`, esqueleto de 52 huesos, ausencia de rig de control, pesos
normalizados y hashes de SOURCE_MANIFEST.json.
"""

import hashlib
import json
import math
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


# --- Pose de dormir (Fase 16): evalúa en el GLB la pose real que ve la app ----
def _mmul(a, b):
    return [
        sum(a[k * 4 + r] * b[c * 4 + k] for k in range(4))
        for c in range(4)
        for r in range(4)
    ]


def _mvec(m, v):
    x, y, z = v[0], v[1], v[2]
    return (
        m[0] * x + m[4] * y + m[8] * z + m[12],
        m[1] * x + m[5] * y + m[9] * z + m[13],
        m[2] * x + m[6] * y + m[10] * z + m[14],
    )


def _quat_mat34(q):
    x, y, z, w = q
    n = (x * x + y * y + z * z + w * w) ** 0.5 or 1.0
    x, y, z, w = x / n, y / n, z / n, w / n
    return [
        1 - 2 * (y * y + z * z),
        2 * (x * y + z * w),
        2 * (x * z - y * w),
        0.0,
        2 * (x * y - z * w),
        1 - 2 * (x * x + z * z),
        2 * (y * z + x * w),
        0.0,
        2 * (x * z + y * w),
        2 * (y * z - x * w),
        1 - 2 * (x * x + y * y),
        0.0,
        0.0,
        0.0,
        0.0,
        1.0,
    ]


def check_sleep_pose(j, data, boff):
    """Comprueba la pose de sleep_loop en t=0 sobre el GLB exportado.

    Reglas (coordenadas glTF, Y arriba): panza y cuatro patas apoyadas
    (≤ 0.02), cabeza baja descansando sobre las patas delanteras, cuerpo
    atravesado en 3/4 con la cabeza a la izquierda de pantalla (yaw entre
    -115° y -65°), sin penetración de suelo.
    """
    errs = []
    out = {}
    anims = {a.get("name"): a for a in j.get("animations", [])}
    anim = anims.get("sleep_loop")
    if anim is None:
        return ["sleep_loop ausente"], out
    nodes = j["nodes"]
    sk = j["skins"][0]
    joints = sk["joints"]
    jn = [nodes[i].get("name", "") for i in joints]
    ibm = accessor(j, data, boff, sk["inverseBindMatrices"])
    sample = {}
    for ch in anim["channels"]:
        smp = anim["samplers"][ch["sampler"]]
        outv = accessor(j, data, boff, smp["output"])
        sample[(ch["target"]["node"], ch["target"]["path"])] = outv[0]
    parent = {}

    def reg(ni, p):
        parent[ni] = p
        for c in nodes[ni].get("children", []):
            reg(c, ni)

    for r in j.get("scenes", [{}])[0].get("nodes", []):
        reg(r, None)

    W = {}

    def world(ni):
        if ni in W:
            return W[ni]
        n = nodes[ni]
        t = list(n.get("translation", (0, 0, 0)))
        r = list(n.get("rotation", (0, 0, 0, 1)))
        s = list(n.get("scale", (1, 1, 1)))
        if (ni, "translation") in sample:
            t = list(sample[(ni, "translation")])
        if (ni, "rotation") in sample:
            r = list(sample[(ni, "rotation")])
        if (ni, "scale") in sample:
            s = list(sample[(ni, "scale")])
        loc = list(_quat_mat34(r))
        loc[0] *= s[0]
        loc[4] *= s[1]
        loc[8] *= s[2]
        loc[12], loc[13], loc[14] = t
        p = parent.get(ni)
        W[ni] = _mmul(world(p), loc) if p is not None else loc
        return W[ni]

    JM = [_mmul(world(ni), ibm[k]) for k, ni in enumerate(joints)]
    jpos = {
        jn[k]: (world(ni)[12], world(ni)[13], world(ni)[14])
        for k, ni in enumerate(joints)
    }

    mesh_node = {}
    for n in nodes:
        if "mesh" in n and n.get("name"):
            mesh_node[n["mesh"]] = n["name"]
    part_joints = {
        "PipV5_Torso": ({"hips", "spine_01", "spine_02", "chest"}, "torso"),
        "PipV5_FrontLeg_L": (
            {"hand_L", "finger_L", "finger_L_in", "finger_L_out"},
            "front_L",
        ),
        "PipV5_FrontLeg_R": (
            {"hand_R", "finger_R", "finger_R_in", "finger_R_out"},
            "front_R",
        ),
        "PipV5_HindLeg_L": ({"foot_L", "toe_L", "toe_L_in", "toe_L_out"}, "hind_L"),
        "PipV5_HindLeg_R": ({"foot_R", "toe_R", "toe_R_in", "toe_R_out"}, "hind_R"),
    }
    parts = {}
    head_y = []
    paws = []
    gmin = 9.0
    for mi, m in enumerate(j.get("meshes", [])):
        nm = mesh_node.get(mi, "")
        for prim in m.get("primitives", []):
            attrs = prim.get("attributes", {})
            if "JOINTS_0" not in attrs:
                continue
            pos = accessor(j, data, boff, attrs["POSITION"])
            J = accessor(j, data, boff, attrs["JOINTS_0"])
            Wt = accessor(j, data, boff, attrs["WEIGHTS_0"])
            want = part_joints.get(nm)
            for i, p in enumerate(pos):
                js = J[i]
                ws = Wt[i]
                tot = (ws[0] + ws[1] + ws[2] + ws[3]) or 1.0
                x = y = z = 0.0
                dj = js[0]
                bw = -1.0
                for c in range(4):
                    w = ws[c] / tot
                    if w <= 0.0:
                        continue
                    if w > bw:
                        bw = w
                        dj = js[c]
                    q = _mvec(JM[js[c]], p)
                    x += q[0] * w
                    y += q[1] * w
                    z += q[2] * w
                if y < gmin:
                    gmin = y
                if nm == "PipV4_Head":
                    head_y.append((y, x, z))
                    if len(head_y) > 4000:
                        head_y.sort()
                        del head_y[400:]
                elif want and jn[dj] in want[0]:
                    k = want[1]
                    if k not in parts or y < parts[k]:
                        parts[k] = y
                    if k.startswith("front") and len(paws) < 6000:
                        paws.append((y, x, z))
    if head_y:
        head_min = min(v[0] for v in head_y)
        lowest = sorted(head_y)[:300]
        gap = 9.9
        for hy, hx, hz in lowest:
            for py, px, pz in paws[::3]:
                d = ((hx - px) ** 2 + (hy - py) ** 2 + (hz - pz) ** 2) ** 0.5
                if d < gap:
                    gap = d
        out["head_min_y"] = round(head_min, 4)
        out["head_paw_gap"] = round(gap, 4)
    for k, v in parts.items():
        out[f"{k}_min_y"] = round(v, 4)
    out["min_all_y"] = round(gmin, 4)
    d = (jpos["chest"][0] - jpos["hips"][0], jpos["chest"][2] - jpos["hips"][2])
    ang = math.degrees(math.atan2(d[0], d[1]))
    out["body_yaw_deg"] = round(ang, 1)
    for k in ("torso", "front_L", "front_R", "hind_L", "hind_R"):
        if parts.get(k, 9.0) > 0.02:
            errs.append(f"sleep_loop: {k} no apoya ({parts.get(k, 9.0):.4f})")
    if out.get("head_min_y", 9.0) > 0.26:
        errs.append(f"sleep_loop: cabeza alta ({out['head_min_y']})")
    if out.get("head_paw_gap", 9.0) > 0.05:
        errs.append(
            f"sleep_loop: cabeza no descansa en las patas ({out['head_paw_gap']})"
        )
    if gmin < -0.02:
        errs.append(f"sleep_loop: penetración de suelo ({gmin:.4f})")
    if not (-115.0 <= ang <= -65.0):
        errs.append(f"sleep_loop: cuerpo sin atravesar/girado (yaw {ang:.1f}°)")
    return errs, out


def validate_accessor_refs(j):
    """Comprueba bufferViews y rangos, incluidos los accessors sparse.

    Un GLB puede pasar una inspección superficial y fallar en GLTFLoader si un
    accessor sparse apunta a un bufferView inexistente o a un rango demasiado
    corto. Esta comprobación cubre bufferView principal, sparse.indices y
    sparse.values.
    """
    errs = []
    bvs = j.get("bufferViews", [])
    accs = j.get("accessors", [])
    bufs = j.get("buffers", [])
    comp_size = {5120: 1, 5121: 1, 5122: 2, 5123: 2, 5125: 4, 5126: 4}
    ncomp = {
        "SCALAR": 1,
        "VEC2": 2,
        "VEC3": 3,
        "VEC4": 4,
        "MAT2": 4,
        "MAT3": 9,
        "MAT4": 16,
    }

    def check_bv(idx, ctx):
        if not isinstance(idx, int) or idx < 0 or idx >= len(bvs):
            errs.append(f"{ctx}: bufferView fuera de rango ({idx})")
            return None
        bv = bvs[idx]
        bidx = bv.get("buffer", 0)
        if not isinstance(bidx, int) or bidx < 0 or bidx >= len(bufs):
            errs.append(f"{ctx}: buffer fuera de rango ({bidx})")
            return None
        start = bv.get("byteOffset", 0)
        size = bv.get("byteLength", 0)
        if start < 0 or size <= 0 or start + size > bufs[bidx].get("byteLength", 0):
            errs.append(f"{ctx}: rango de bufferView inválido")
        return bv

    for i, a in enumerate(accs):
        ctx = f"accessor {i}"
        csize = comp_size.get(a.get("componentType"))
        n = ncomp.get(a.get("type"))
        if csize is None or n is None:
            continue
        elem = csize * n
        count = a.get("count", 0)
        if "bufferView" in a:
            bv = check_bv(a["bufferView"], ctx)
            if bv is not None and count > 0:
                stride = bv.get("byteStride", elem)
                needed = a.get("byteOffset", 0) + stride * (count - 1) + elem
                if needed > bv.get("byteLength", 0):
                    errs.append(
                        f"{ctx}: excede su bufferView ({needed} > {bv.get('byteLength')})"
                    )
        sparse = a.get("sparse")
        if sparse is not None:
            sc = sparse.get("count", 0)
            ind = sparse.get("indices", {})
            val = sparse.get("values", {})
            ibv = check_bv(ind.get("bufferView"), ctx + " sparse.indices")
            vbv = check_bv(val.get("bufferView"), ctx + " sparse.values")
            isize = comp_size.get(ind.get("componentType"))
            if ibv is not None and isize is not None:
                needed = ind.get("byteOffset", 0) + sc * isize
                if needed > ibv.get("byteLength", 0):
                    errs.append(f"{ctx}: sparse.indices excede su bufferView")
            if vbv is not None:
                needed = val.get("byteOffset", 0) + sc * elem
                if needed > vbv.get("byteLength", 0):
                    errs.append(f"{ctx}: sparse.values excede su bufferView")
    for i, im in enumerate(j.get("images", [])):
        if "bufferView" in im:
            check_bv(im["bufferView"], f"image {i}")
    return errs


def main():
    glb = Path(sys.argv[1]).resolve() if len(sys.argv) > 1 else DEFAULT_GLB
    data, j, boff = read_glb(glb)
    errors = []
    errors.extend(validate_accessor_refs(j))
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
    expected_total = len(clips) + 16 + 7
    if len(anims) != expected_total:
        errors.append(f"animaciones {len(anims)} != {expected_total}")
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
    # Raíz por clip: sin jitter ni flotación/hundimiento extremos (sin Blender)
    root_idx = next(
        (i for i, n in enumerate(j.get("nodes", [])) if n.get("name") == "root"), None
    )
    airborne = {"happy_bounce", "learn_eureka", "play_jump"}
    if root_idx is not None:
        for anim in anims:
            nm = anim.get("name")
            if nm not in clips:
                continue
            tr = None
            for ch in anim["channels"]:
                if (
                    ch["target"].get("node") == root_idx
                    and ch["target"].get("path") == "translation"
                ):
                    tr = anim["samplers"][ch["sampler"]]
                    break
            if tr is None:
                errors.append(f"raíz sin traslación animada en {nm}")
                continue
            ts = accessor(j, data, boff, tr["input"])
            vs = accessor(j, data, boff, tr["output"])
            ys = [v[1] for v in vs]
            zs = [v[2] for v in vs]
            if max(abs(z) for z in zs) > 0.08:
                errors.append(f"raíz desplazada en horizontal {nm}")
            y_min, y_max = min(ys), max(ys)
            if nm in airborne:
                if y_min < -0.05 or y_max > 0.40:
                    errors.append(
                        f"salto fuera de rango {nm}: {y_min:.3f}..{y_max:.3f}"
                    )
            elif y_min < -0.22 or y_max > 0.08:
                errors.append(
                    f"raíz vertical fuera de rango {nm}: {y_min:.3f}..{y_max:.3f}"
                )
            dev = 0.0
            for i in range(1, len(ys) - 1):
                den = ts[i + 1] - ts[i - 1]
                t = (ts[i] - ts[i - 1]) / den if den > 1e-9 else 0.5
                dev = max(dev, abs(ys[i] - (ys[i - 1] + (ys[i + 1] - ys[i - 1]) * t)))
            if dev > 0.02:
                errors.append(f"jitter de raíz en {nm}: {dev:.4f}")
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
    # pose de dormir real en el GLB (lo que renderiza la app)
    sleep_errs, sleep_info = check_sleep_pose(j, data, boff)
    errors.extend(sleep_errs)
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
        "sleep_pose": sleep_info,
        "valid": not errors,
        "errors": errors,
    }
    print(json.dumps(summary, indent=2, ensure_ascii=False))
    return 1 if errors else 0


if __name__ == "__main__":
    raise SystemExit(main())
