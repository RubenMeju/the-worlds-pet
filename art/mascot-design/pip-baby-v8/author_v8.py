#!/usr/bin/env python3
"""Autoría V8: unificación de material de orejas/antena y cierre de arte.

Uso:
    flatpak run org.blender.Blender -b -P art/mascot-design/pip-baby-v8/author_v8.py
    ... -- --in <blend V7> --out <blend V8>

Parte de la fuente V7 (`pip_anim_version = 7.0`) y:
1. Unifica `PipV4_Mat_EarOuter` en `PipV4_Mat_PlushBody` (colores casi
   idénticos; orejas externas y antena pasan al material de peluche del cuerpo,
   que ya lleva el normal map). Materiales 19 → 18.
2. Marca `pip_anim_version = 8.0` / `pip_asset_version = pip-v8`.

No cambia geometría, huesos, pesos, morphs ni clips. El LOD de cara se genera
en `build_glb.py --lod` (decimación con transferencia de shape keys).
"""

import os
import sys

import bpy

HERE = os.path.dirname(os.path.abspath(__file__))
SRC = os.path.join(HERE, "sources", "pip_baby_v8_character.blend")
DST = SRC


def parse_args(argv):
    args = argv[argv.index("--") + 1 :] if "--" in argv else []
    src, dst = SRC, DST
    if "--in" in args:
        src = os.path.abspath(args[args.index("--in") + 1])
    if "--out" in args:
        dst = os.path.abspath(args[args.index("--out") + 1])
    return src, dst


def main():
    src, dst = parse_args(sys.argv)
    bpy.ops.wm.open_mainfile(filepath=src)
    scene = bpy.context.scene
    if float(scene.get("pip_anim_version", 0) or 0) >= 8.0:
        print("V8 ALREADY 8.0: nothing to do")
        return
    rig = bpy.data.objects["PipV5_Rig"]
    if rig.animation_data:
        rig.animation_data.action = None
        for tr in rig.animation_data.nla_tracks:
            tr.mute = True
    scene.frame_set(0)
    for pb in rig.pose.bones:
        pb.location = (0, 0, 0)
        pb.rotation_quaternion = (1, 0, 0, 0)
        pb.scale = (1, 1, 1)

    body = bpy.data.materials["PipV4_Mat_PlushBody"]
    changed = []
    for ob in scene.objects:
        if ob.type != "MESH" or ob.parent != rig:
            continue
        for slot in ob.material_slots:
            if slot.material and slot.material.name == "PipV4_Mat_EarOuter":
                slot.material = body
                changed.append(ob.name)
    old = bpy.data.materials.get("PipV4_Mat_EarOuter")
    if old is not None and old.users == 0:
        bpy.data.materials.remove(old)
    print("V8 MATERIAL EarOuter -> PlushBody en", changed)

    scene["pip_anim_version"] = "8.0"
    scene["pip_asset_version"] = "pip-v8"
    scene.frame_set(0)
    bpy.context.view_layer.update()
    bpy.ops.wm.save_as_mainfile(filepath=dst)
    print("V8 SAVED", dst)


if __name__ == "__main__":
    main()
