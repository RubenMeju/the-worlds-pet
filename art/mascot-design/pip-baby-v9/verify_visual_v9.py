#!/usr/bin/env python3
"""Contrato visual/estructural automático de Pip V9 (sin Blender, apto CI).

Comprueba en los GLB publicados (principal + LOD móvil):
- presupuesto y proporciones de silueta (orejas V5 anchas y redondeadas,
  cabeza vs torso, ojos, cola, mejillas);
- materiales de peluche con normal map, sin materiales retirados y con los
  brillos unificados;
- que el LOD conserva los mismos morphs por malla, rig y clips, con ≤55 % de
  triángulos y menos bytes que el principal.

Uso: python3 art/mascot-design/pip-baby-v9/verify_visual_v9.py
"""

import json
import math
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]
sys.path.insert(0, str(HERE))
import verify_glb_v9 as V  # noqa: E402

MAIN = ROOT / "apps/web/public/pet/pip-baby-v9-rig.glb"
LOD = ROOT / "apps/web/public/pet/pip-baby-v9-lod.glb"


def quat_matrix(q):
    x, y, z, w = q
    return [
        [1 - 2 * (y * y + z * z), 2 * (x * y - z * w), 2 * (x * z + y * w)],
        [2 * (x * y + z * w), 1 - 2 * (x * x + z * z), 2 * (y * z - x * w)],
        [2 * (x * z - y * w), 2 * (y * z + x * w), 1 - 2 * (x * x + y * y)],
    ]


def node_local(n):
    if "matrix" in n:
        m = n["matrix"]
        return [[m[c * 4 + r] for c in range(4)] for r in range(4)]
    t = n.get("translation", [0, 0, 0])
    r = quat_matrix(n.get("rotation", [0, 0, 0, 1]))
    s = n.get("scale", [1, 1, 1])
    return [
        [r[0][0] * s[0], r[0][1] * s[1], r[0][2] * s[2], t[0]],
        [r[1][0] * s[0], r[1][1] * s[1], r[1][2] * s[2], t[1]],
        [r[2][0] * s[0], r[2][1] * s[1], r[2][2] * s[2], t[2]],
        [0, 0, 0, 1],
    ]


def matmul(a, b):
    return [
        [sum(a[r][k] * b[k][c] for k in range(4)) for c in range(4)] for r in range(4)
    ]


def world_matrices(j):
    nodes = j["nodes"]
    parent = {}
    for i, n in enumerate(nodes):
        for c in n.get("children", []):
            parent[c] = i
    cache = {}

    def world(i):
        if i in cache:
            return cache[i]
        m = node_local(nodes[i])
        if i in parent:
            m = matmul(world(parent[i]), m)
        cache[i] = m
        return m

    return {i: world(i) for i in range(len(nodes))}


def glb_stats(path):
    data, j, boff = V.read_glb(path)
    nodes = j["nodes"]
    wm = world_matrices(j)
    meshes = {}
    tris = 0
    morph_map = {}
    for i, n in enumerate(nodes):
        if "mesh" not in n:
            continue
        m = j["meshes"][n["mesh"]]
        name = m.get("name", "")
        pts = []
        mtris = 0
        for prim in m["primitives"]:
            pos = V.accessor(j, data, boff, prim["attributes"]["POSITION"])
            M = wm[i]
            for p in pos:
                x, y, z = p
                pts.append(
                    (
                        M[0][0] * x + M[0][1] * y + M[0][2] * z + M[0][3],
                        M[1][0] * x + M[1][1] * y + M[1][2] * z + M[1][3],
                        M[2][0] * x + M[2][1] * y + M[2][2] * z + M[2][3],
                    )
                )
            idx = prim.get("indices")
            mtris += (
                (j["accessors"][idx]["count"] // 3)
                if idx is not None
                else len(pos) // 3
            )
        tris += mtris
        mn = tuple(min(p[k] for p in pts) for k in range(3))
        mx = tuple(max(p[k] for p in pts) for k in range(3))
        meshes[name] = {"min": mn, "max": mx, "verts": len(pts), "tris": mtris}
        morph_map[name] = tuple((m.get("extras") or {}).get("targetNames", []) or [])
    materials = {}
    for mat in j.get("materials", []):
        materials.setdefault(mat.get("name", ""), []).append(mat)
    images = [im.get("name", "") for im in j.get("images", [])]
    anims = [a.get("name") for a in j.get("animations", [])]
    joints = [nodes[x].get("name", "") for x in j["skins"][0]["joints"]]
    return {
        "bytes": len(data),
        "json": j,
        "tris": tris,
        "meshes": meshes,
        "morphs": morph_map,
        "materials": materials,
        "images": images,
        "anims": anims,
        "joints": joints,
    }


def main():
    errs = []
    main = glb_stats(MAIN)
    lod = glb_stats(LOD)
    mm = main["meshes"]
    for tag, g in (("main", main), ("lod", lod)):
        limit = 4_500_000 if tag == "main" else 3_200_000
        if g["bytes"] > limit:
            errs.append(f"{tag}: presupuesto {g['bytes']} > {limit / 1e6:.1f}MB")
        if (
            len(g["joints"]) != 53
            or "cheek_L" not in g["joints"]
            or "cheek_R" not in g["joints"]
        ):
            errs.append(f"{tag}: esqueleto inesperado ({len(g['joints'])} joints)")
        if len(g["anims"]) != 54:
            errs.append(f"{tag}: animaciones {len(g['anims'])} != 54")
        if len(g["morphs"]) != 25:
            errs.append(f"{tag}: mallas {len(g['morphs'])} != 25")
    # Materiales y texturas
    for mname in ("PipV4_Mat_PlushBody", "PipV4_Mat_PlushTail", "PipV4_Mat_Head"):
        insts = main["materials"].get(mname, [])
        if not insts:
            errs.append(f"main: falta material {mname}")
        elif any("normalTexture" not in m for m in insts):
            errs.append(f"main: {mname} sin normalTexture de peluche")
    for gone in ("PipV4_Mat_EarOuter", "PipV4_Mat_GlintSmall"):
        if gone in main["materials"]:
            errs.append(f"main: material retirado presente: {gone}")
    if "plush_fuzz_normal" not in main["images"]:
        errs.append("main: falta imagen plush_fuzz_normal")
    if len(main["images"]) != 6:
        errs.append(f"main: imágenes {len(main['images'])} != 6")
    if "PipV4_Glints_Mesh" not in mm:
        errs.append("main: falta PipV4_Glints_Mesh")
    for gone in ("PipV4_GlintMain_L_Mesh", "PipV4_GlintSmall_L_Mesh"):
        if gone in mm:
            errs.append(f"main: malla de brillo duplicada: {gone}")
    if len(main["materials"]) > 18:
        errs.append(f"main: demasiados materiales ({len(main['materials'])})")
    # Silueta (glTF: X ancho, Y arriba, Z fondo)
    head = mm["PipV4_Head_Mesh"]
    torso = mm["PipV9_Body_Mesh"]
    ear_l = mm["PipV4_Ear_L_Mesh"]
    ear_r = mm["PipV4_Ear_R_Mesh"]
    eye = mm["PipV4_Eye_L_Mesh"]
    torso_w = torso["max"][0] - torso["min"][0]
    head_w = head["max"][0] - head["min"][0]
    eye_w = eye["max"][0] - eye["min"][0]
    if head_w < 1.15 * torso_w:
        errs.append(f"silueta: cabeza/ancho cuerpo {head_w / torso_w:.2f} < 1.15")
    if eye_w / head_w < 0.25:
        errs.append(f"silueta: ojo/cabeza {eye_w / head_w:.2f} < 0.25")
    # Orejas V5 restauradas: anchas, laterales y de punta redondeada (más
    # anchas que altas), no las puntiagudas de V6.
    for nm, e in (("L", ear_l), ("R", ear_r)):
        h = e["max"][1] - e["min"][1]
        w = e["max"][0] - e["min"][0]
        if w < 1.05 * h or w < 0.42 or h > 0.50:
            errs.append(
                f"silueta: oreja {nm} no redondeada/ancha (h={h:.2f}, w={w:.2f})"
            )
    if ear_l["max"][0] < 0.60 or ear_r["min"][0] > -0.60:
        errs.append("silueta: orejas poco laterales")
    if ear_l["min"][0] < 0.10 or ear_r["max"][0] > -0.10:
        errs.append("silueta: orejas cruzan el centro")
    cheek = mm["PipV4_CheekTufts_Mesh"]
    if (
        abs(cheek["max"][0] + cheek["min"][0]) > 0.03
        or (cheek["max"][0] - cheek["min"][0]) < 0.70
    ):
        errs.append("silueta: mejillas asimétricas o ausentes")
    tail = mm["PipV4_Tail_Mesh.001"]
    if (tail["max"][0] - tail["min"][0]) < 0.45 or (
        tail["max"][1] - tail["min"][1]
    ) < 0.40:
        errs.append("silueta: cola demasiado pequeña")
    # LOD: mismos morphs por malla, menos triángulos y bytes
    if set(lod["morphs"]) != set(main["morphs"]):
        errs.append("LOD: conjunto de mallas distinto")
    for name, names in main["morphs"].items():
        if lod["morphs"].get(name) != names:
            errs.append(f"LOD: morphs distintos en {name}")
    if lod["tris"] > 0.55 * main["tris"]:
        errs.append(f"LOD: triángulos {lod['tris']} > 55% de {main['tris']}")
    if lod["bytes"] >= main["bytes"]:
        errs.append("LOD: no reduce bytes")
    if lod["meshes"]["PipV4_Head_Mesh"]["verts"] >= head["verts"]:
        errs.append("LOD: cabeza sin decimar")
    if lod["meshes"]["PipV9_Body_Mesh"]["verts"] >= torso["verts"]:
        errs.append("LOD: cuerpo sin decimar")
    for nm, e in (("PipV4_Ear_L_Mesh", ear_l), ("PipV4_Ear_R_Mesh", ear_r)):
        if lod["meshes"][nm]["verts"] >= e["verts"]:
            errs.append(f"LOD: {nm} sin decimar")

    print(
        json.dumps(
            {
                "main_bytes": main["bytes"],
                "main_tris": main["tris"],
                "lod_bytes": lod["bytes"],
                "lod_tris": lod["tris"],
                "lod_ratio": round(lod["tris"] / main["tris"], 3),
                "head_width": round(head_w, 3),
                "torso_width": round(torso_w, 3),
                "eye_head_ratio": round(eye_w / head_w, 3),
                "ear_width": round(ear_l["max"][0] - ear_l["min"][0], 3),
                "ear_height": round(ear_l["max"][1] - ear_l["min"][1], 3),
                "materials": len(main["materials"]),
                "images": main["images"],
            },
            ensure_ascii=False,
            indent=2,
        )
    )
    if errs:
        print("VISUAL_CONTRACT_FAIL", file=sys.stderr)
        for e in errs:
            print(" -", e, file=sys.stderr)
        return 1
    print("VISUAL_CONTRACT_OK")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
