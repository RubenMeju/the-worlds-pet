#!/usr/bin/env python3
"""Autoría V7: peluche con normal map, mejillas con huesos, brillos unificados.

Uso:
    flatpak run org.blender.Blender -b -P art/mascot-design/pip-baby-v7/author_v7.py
    ... -- --in <blend V6> --out <blend V7>

Parte de `sources/pip_baby_v7_character.blend` (copia de V6) y aplica:

1. Normal map de peluche tileable (`sources/textures/plush_fuzz_normal.jpg`,
   generado por `make_plush_textures.py`) en los materiales de peluche:
   Body, Tail, EarOuter, Head, Brow, LidSkin y LidLower. Añade UVs box a las
   mallas de peluche que no tenían capa UV.
2. Mechones de mejilla (`PipV4_CheekTufts`, 6 lóbulos) con dos huesos nuevos
   `cheek_L`/`cheek_R` (hijos de `head`) y pesos 1.0; el runtime les aplica
   una secundaria suave.
3. Fusiona los 4 brillos (`GlintMain/Small L/R`) en una sola malla
   `PipV4_Glints` con un único material emisivo: 4 mallas/40 targets de morph
   → 1 malla/10 targets.

No cambia clips, morphs canónicos ni los 47 huesos deformantes existentes.
Se niega a reaplicarse si `pip_anim_version >= 7.0`.
"""

import math
import os
import sys

import bpy
import bmesh
from mathutils import Vector

HERE = os.path.dirname(os.path.abspath(__file__))
SRC = os.path.join(HERE, "sources", "pip_baby_v7_character.blend")
DST = SRC
RIG_NAME = "PipV5_Rig"
PLUSH_NORMAL = os.path.join(HERE, "sources", "textures", "plush_fuzz_normal.jpg")
PLUSH_MATS = [
    "PipV4_Mat_PlushBody",
    "PipV4_Mat_PlushTail",
    "PipV4_Mat_EarOuter",
    "PipV4_Mat_Head",
]
# El peluche del cuerpo admite más relieve que la cara; los párpados/cejas se
# dejan lisos para no volver "pedregosa" la expresión.
PLUSH_STRENGTH = {
    "PipV4_Mat_PlushBody": 0.34,
    "PipV4_Mat_PlushTail": 0.38,
    "PipV4_Mat_EarOuter": 0.22,
    "PipV4_Mat_Head": 0.16,
}


def parse_args(argv):
    args = argv[argv.index("--") + 1 :] if "--" in argv else []
    src, dst = SRC, DST
    if "--in" in args:
        src = os.path.abspath(args[args.index("--in") + 1])
    if "--out" in args:
        dst = os.path.abspath(args[args.index("--out") + 1])
    return src, dst


def select_only(objs, active=None):
    for ob in bpy.context.view_layer.objects:
        ob.select_set(False)
    for ob in objs:
        ob.select_set(True)
    bpy.context.view_layer.objects.active = active or objs[0]


# ---------------------------------------------------------------------------
# 1. Normal map de peluche + UVs
# ---------------------------------------------------------------------------
def ensure_box_uv(ob, scale=7.0):
    me = ob.data
    if me.uv_layers:
        return False
    uv = me.uv_layers.new(name="UVMap")
    for poly in me.polygons:
        n = poly.normal
        ax = max(range(3), key=lambda i: abs(n[i]))
        for li in poly.loop_indices:
            co = me.vertices[me.loops[li].vertex_index].co
            if ax == 0:
                u, v = co.y, co.z
            elif ax == 1:
                u, v = co.x, co.z
            else:
                u, v = co.x, co.y
            uv.data[li].uv = (u * scale + 0.5, v * scale + 0.5)
    return True


def pass_plush_texture(rig):
    img = bpy.data.images.load(PLUSH_NORMAL, check_existing=True)
    img.colorspace_settings.name = "Non-Color"
    img.pack()
    img.filepath = "//textures/plush_fuzz_normal.jpg"

    for mat_name in PLUSH_MATS:
        mat = bpy.data.materials.get(mat_name)
        if not mat or not mat.use_nodes:
            continue
        nt = mat.node_tree
        bs = next((n for n in nt.nodes if n.type == "BSDF_PRINCIPLED"), None)
        if not bs:
            continue
        # Eliminar un normal map previo si lo hubiera
        for n in list(nt.nodes):
            if n.type in {"NORMAL_MAP", "TEX_IMAGE"} and n.label == "V7_FUZZ":
                nt.nodes.remove(n)
        tex = nt.nodes.new("ShaderNodeTexImage")
        tex.label = "V7_FUZZ"
        tex.image = img
        tex.interpolation = "Linear"
        tex.extension = "REPEAT"
        tex.location = (bs.location.x - 520, bs.location.y - 240)
        nm = nt.nodes.new("ShaderNodeNormalMap")
        nm.label = "V7_FUZZ"
        nm.space = "TANGENT"
        nm.inputs["Strength"].default_value = PLUSH_STRENGTH.get(mat_name, 0.25)
        nm.location = (bs.location.x - 240, bs.location.y - 240)
        nt.links.new(tex.outputs["Color"], nm.inputs["Color"])
        nt.links.new(nm.outputs["Normal"], bs.inputs["Normal"])

    # UVs en todas las mallas que usan materiales de peluche
    target_mats = set(PLUSH_MATS)
    added = []
    for ob in bpy.context.scene.objects:
        if ob.type != "MESH" or ob.parent != rig:
            continue
        mats = {s.material.name for s in ob.material_slots if s.material}
        if mats & target_mats:
            if ensure_box_uv(ob):
                added.append(ob.name)
    print("V7 PLUSH TEXTURE packed; UVs added:", added)


# ---------------------------------------------------------------------------
# 2. Mechones de mejilla + huesos cheek_L/R
# ---------------------------------------------------------------------------
def add_cheek_bones(rig):
    bpy.context.view_layer.objects.active = rig
    rig.select_set(True)
    bpy.ops.object.mode_set(mode="EDIT")
    ebs = rig.data.edit_bones
    for side, sfx in ((1, "L"), (-1, "R")):
        name = f"cheek_{sfx}"
        old = ebs.get(name)
        if old is not None:
            ebs.remove(old)
        eb = ebs.new(name)
        eb.head = Vector((side * 0.285, -0.030, 0.790))
        eb.tail = Vector((side * 0.420, -0.070, 0.790))
        eb.parent = ebs["head"]
        eb.use_deform = True
        eb.use_connect = False
        eb.align_roll(Vector((0.0, 0.0, 1.0)))
    bpy.ops.object.mode_set(mode="OBJECT")


def build_cheek_tufts(rig, mat):
    old = bpy.data.objects.get("PipV4_CheekTufts")
    if old is not None:
        me = old.data
        bpy.data.objects.remove(old, do_unlink=True)
        if me.users == 0:
            bpy.data.meshes.remove(me)

    # Icósfera base para cada lóbulo
    bm = bmesh.new()
    bmesh.ops.create_icosphere(bm, subdivisions=2, radius=1.0)
    bm.verts.ensure_lookup_table()
    base_v = [v.co.copy() for v in bm.verts]
    base_f = [[v.index for v in f.verts] for f in bm.faces]
    bm.free()

    lobes = [
        # (z_center, dir relativo, length, width, height)
        (0.825, (0.80, -0.25, 0.45), 0.075, 0.050, 0.040),
        (0.795, (0.92, -0.28, 0.08), 0.085, 0.052, 0.042),
        (0.762, (0.80, -0.25, -0.32), 0.070, 0.046, 0.038),
    ]
    verts = []
    faces = []
    side_of_vertex = []
    for side, sfx in ((1, "L"), (-1, "R")):
        for zc, d, length, width, height in lobes:
            d = Vector((side * d[0], d[1], d[2])).normalized()
            ref = Vector((0.0, 0.0, 1.0))
            if abs(d.dot(ref)) > 0.95:
                ref = Vector((0.0, 1.0, 0.0))
            right = d.cross(ref).normalized()
            up2 = right.cross(d).normalized()
            center = Vector((side * 0.326, -0.050, zc))
            base = len(verts)
            for p in base_v:
                t = p.x
                taper = 1.0 - 0.42 * max(0.0, t) ** 1.5
                pos = center + d * (length * t) + right * (width * p.y * taper) + up2 * (height * p.z * taper)
                verts.append(pos)
                side_of_vertex.append(sfx)
            for f in base_f:
                faces.append(tuple(base + i for i in f))

    me = bpy.data.meshes.new("PipV4_CheekTufts_Mesh")
    me.from_pydata(verts, [], faces)
    me.update()
    ob = bpy.data.objects.new("PipV4_CheekTufts", me)
    bpy.context.scene.collection.objects.link(ob)
    ob.parent = rig
    ob.matrix_parent_inverse.identity()
    me.materials.append(mat)
    for poly in me.polygons:
        poly.use_smooth = True
    bm = bmesh.new()
    bm.from_mesh(me)
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    bm.to_mesh(me)
    bm.free()
    me.update()
    vg_l = ob.vertex_groups.new(name="cheek_L")
    vg_r = ob.vertex_groups.new(name="cheek_R")
    for i, sfx in enumerate(side_of_vertex):
        (vg_l if sfx == "L" else vg_r).add([i], 1.0, "REPLACE")
    mod = ob.modifiers.new(name="Armature", type="ARMATURE")
    mod.object = rig
    print("V7 CHEEK TUFTS verts", len(verts), "faces", len(faces))


# ---------------------------------------------------------------------------
# 3. Fusionar brillos
# ---------------------------------------------------------------------------
def merge_glints(rig):
    names = ["PipV4_GlintMain_L", "PipV4_GlintMain_R", "PipV4_GlintSmall_L", "PipV4_GlintSmall_R"]
    objs = [bpy.data.objects.get(n) for n in names]
    if not all(objs):
        print("V7 GLINTS already merged or missing")
        return
    mat = bpy.data.materials["PipV4_Mat_Glint"]
    for ob in objs:
        ob.data.materials.clear()
        ob.data.materials.append(mat)
    select_only(objs, objs[0])
    bpy.ops.object.join()
    merged = bpy.context.view_layer.objects.active
    merged.name = "PipV4_Glints"
    merged.data.name = "PipV4_Glints_Mesh"
    print("V7 GLINTS merged", len(merged.data.vertices), "verts", len(merged.data.polygons), "polys",
          "keys", [k.name for k in merged.data.shape_keys.key_blocks])
    # El material pequeño ya no se usa
    sm = bpy.data.materials.get("PipV4_Mat_GlintSmall")
    if sm is not None and sm.users == 0:
        bpy.data.materials.remove(sm)


def main():
    src, dst = parse_args(sys.argv)
    bpy.ops.wm.open_mainfile(filepath=src)
    scene = bpy.context.scene
    scene.render.fps = 30
    scene.render.fps_base = 1.0
    if float(scene.get("pip_anim_version", 0) or 0) >= 7.0:
        print("V7 ALREADY 7.0: nothing to do")
        return
    rig = bpy.data.objects[RIG_NAME]
    ad = rig.animation_data
    if ad:
        ad.action = None
        for tr in ad.nla_tracks:
            tr.mute = True
    scene.frame_set(0)
    for pb in rig.pose.bones:
        pb.location = (0, 0, 0)
        pb.rotation_quaternion = (1, 0, 0, 0)
        pb.scale = (1, 1, 1)

    pass_plush_texture(rig)
    add_cheek_bones(rig)
    build_cheek_tufts(rig, bpy.data.materials["PipV4_Mat_PlushTail"])
    merge_glints(rig)

    scene["pip_anim_version"] = "7.0"
    scene["pip_asset_version"] = "pip-v7"
    scene.frame_set(0)
    bpy.context.view_layer.update()
    bpy.ops.wm.save_as_mainfile(filepath=dst)
    print("V7 SAVED", dst)


if __name__ == "__main__":
    main()
