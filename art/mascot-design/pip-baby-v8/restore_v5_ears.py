#!/usr/bin/env python3
"""Restaura las orejas redondeadas originales de V5 en la fuente canónica V8.

Uso:
    flatpak run org.blender.Blender -b -P art/mascot-design/pip-baby-v8/restore_v5_ears.py
    ... -- --in <blend V8> --out <blend salida>

Sustituye las orejas puntiagudas de V6 (`PipV4_Ear_L/R`) por las mallas
originales de V5 (anchas, laterales y de punta redonda), conservando:
- nombres de objeto, UV, pesos (`head`, `ear_L/R_1`, `ear_L/R_2`) y shape keys
  `perk`/`droop`;
- material exterior `PipV4_Mat_PlushBody` (unificación de V8) e interior
  `PipV4_Mat_EarInner`;
- huesos `ear_L/R_1/2` en la posición y roll originales de V5, para que las
  31 animaciones corporales y la física secundaria del runtime se comporten
  como antes de V6.

No toca el resto de malla, materiales, morphs ni clips. Es idempotente.
"""

import os
import sys

import bpy
from mathutils import Vector

HERE = os.path.dirname(os.path.abspath(__file__))
SRC = os.path.join(HERE, "sources", "pip_baby_v8_character.blend")
DST = SRC
V5 = os.path.join(
    HERE, "..", "legado", "pip-baby-v5-final", "sources", "pip_baby_v5_character.blend"
)
V5 = os.path.abspath(V5)

EAR_BONES = {
    "ear_L_1": ((0.20, 0.00, 0.86), (0.40, 0.01, 0.81)),
    "ear_L_2": ((0.40, 0.01, 0.81), (0.66, 0.01, 0.58)),
    "ear_R_1": ((-0.20, 0.00, 0.86), (-0.40, 0.01, 0.81)),
    "ear_R_2": ((-0.40, 0.01, 0.81), (-0.66, 0.01, 0.58)),
}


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
    rig = bpy.data.objects["PipV5_Rig"]

    scene.frame_set(0)
    if rig.animation_data:
        rig.animation_data.action = None
        for tr in rig.animation_data.nla_tracks:
            tr.mute = True
    for pb in rig.pose.bones:
        pb.location = (0, 0, 0)
        pb.rotation_quaternion = (1, 0, 0, 0)
        pb.rotation_euler = (0, 0, 0)
        pb.scale = (1, 1, 1)

    # Cargar las dos orejas originales de V5 (con sus mallas, UV, pesos y
    # shape keys) sin arrastrar el rig ni los materiales de V5.
    known_actions = set(bpy.data.actions)
    with bpy.data.libraries.load(V5, link=False) as (data_from, data_to):
        data_to.objects = ["PipV4_Ear_L", "PipV4_Ear_R"]
    imported = [ob for ob in data_to.objects if ob is not None]
    if len(imported) != 2:
        raise RuntimeError(f"No se pudieron cargar las orejas V5: {imported}")

    body = bpy.data.materials["PipV4_Mat_PlushBody"]
    inner = bpy.data.materials["PipV4_Mat_EarInner"]

    for imp in imported:
        suffix = "L" if "_Ear_L" in imp.name else "R"
        target_name = f"PipV4_Ear_{suffix}"
        old = bpy.data.objects.get(target_name)
        if old is None:
            raise RuntimeError(f"Falta {target_name} en la fuente V8")
        collections = list(old.users_collection)
        old_mesh = old.data
        old_name = old.name

        # La oreja V5 importada toma el nombre final tras eliminar la V6.
        old.parent = None
        bpy.data.objects.remove(old, do_unlink=True)
        if old_mesh.users == 0:
            bpy.data.meshes.remove(old_mesh)
        imp.name = old_name
        imp.data.name = f"PipV4_Ear_{suffix}_Mesh"
        imp.animation_data_clear()
        for col in collections:
            if imp.name not in col.objects:
                col.objects.link(imp)

        imp.parent = rig
        imp.parent_type = "OBJECT"
        imp.matrix_parent_inverse.identity()
        imp.location = (0.0, 0.0, 0.0)
        imp.rotation_euler = (0.0, 0.0, 0.0)
        imp.scale = (1.0, 1.0, 1.0)
        for mod in list(imp.modifiers):
            imp.modifiers.remove(mod)
        mod = imp.modifiers.new(name="Armature", type="ARMATURE")
        mod.object = rig

        # Materiales V8: exterior unificado al peluche, interior original.
        if len(imp.material_slots) != 2:
            raise RuntimeError(f"{imp.name}: se esperaban 2 materiales V5")
        imp.material_slots[0].material = body
        imp.material_slots[1].material = inner
        if imp.data.shape_keys:
            for kb in imp.data.shape_keys.key_blocks:
                if kb.name != "Basis":
                    kb.value = 0.0
        tris = sum(len(p.vertices) - 2 for p in imp.data.polygons)
        print(
            "EARS",
            imp.name,
            "verts",
            len(imp.data.vertices),
            "tris",
            tris,
            "sk",
            [k.name for k in imp.data.shape_keys.key_blocks]
            if imp.data.shape_keys
            else None,
            "vg",
            [g.name for g in imp.vertex_groups],
        )

    # Limpiar materiales y acciones duplicadas que haya podido traer la
    # librería V5 (las orejas dependen de las acciones del rig original).
    for mat in list(bpy.data.materials):
        if mat.name == "PipV4_Mat_EarOuter" and mat.users == 0:
            bpy.data.materials.remove(mat)
        elif mat.name.startswith("PipV4_Mat_EarInner.") and mat.users == 0:
            bpy.data.materials.remove(mat)
    for action in list(bpy.data.actions):
        if action not in known_actions:
            bpy.data.actions.remove(action)

    # Restaurar posición y roll originales de los huesos de oreja (V5).
    bpy.context.view_layer.objects.active = rig
    rig.select_set(True)
    bpy.ops.object.mode_set(mode="EDIT")
    ebs = rig.data.edit_bones
    for name, (head, tail) in EAR_BONES.items():
        eb = ebs[name]
        eb.head = Vector(head)
        eb.tail = Vector(tail)
        eb.roll = 0.0
    bpy.ops.object.mode_set(mode="OBJECT")
    rig.select_set(False)

    scene["pip_ears"] = "v5-rounded"
    scene.frame_set(0)
    bpy.context.view_layer.update()

    bpy.ops.wm.save_as_mainfile(filepath=dst)
    print("SAVED", dst)


if __name__ == "__main__":
    main()
