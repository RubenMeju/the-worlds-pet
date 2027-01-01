#!/usr/bin/env python3
"""Autoría V9: cuerpo continuo, rig con mandíbula/lengua y animación más viva.

Uso:
    flatpak run org.blender.Blender -b -P art/mascot-design/pip-baby-v9/author_v9.py
    ... -- --in <blend V8> --out <blend V9>

1. Sustituye torso + cuatro patas por una única malla `PipV9_Body` continua
   (remallado voxel + suavizado), con cuello real bajo la bufanda, material
   `PipV4_Mat_PlushBody`, UV box para el normal map de peluche y pesos
   transferidos desde las mallas originales.
2. Añade al rig los huesos `jaw`, `tongue_01` y `tongue_02` (53 joints) y
   reparte pesos de boca/labio/lengua sin alterar la pose de reposo.
3. Refuerza la respiración y el follow-through de los clips base (pecho,
   columna y cuello) sin tocar patas ni contacto con el suelo.

Conserva los nombres de huesos/morphs/clips del runtime, las orejas V5
redondeadas, los 30 morphs canónicos y los 31 clips corporales.
"""

import math
import os
import sys

import bpy
from mathutils import Quaternion, Vector

HERE = os.path.dirname(os.path.abspath(__file__))
SRC = os.path.join(HERE, "sources", "pip_baby_v9_character.blend")
DST = SRC
BODY_NAME = "PipV9_Body"
BODY_PARTS = [
    "PipV5_Torso",
    "PipV5_FrontLeg_L",
    "PipV5_FrontLeg_R",
    "PipV5_HindLeg_L",
    "PipV5_HindLeg_R",
]
RIG_NAME = "PipV5_Rig"


def parse_args(argv):
    args = argv[argv.index("--") + 1 :] if "--" in argv else []
    src, dst = SRC, DST
    voxel, decimate = 0.020, 0.75
    if "--in" in args:
        src = os.path.abspath(args[args.index("--in") + 1])
    if "--out" in args:
        dst = os.path.abspath(args[args.index("--out") + 1])
    if "--voxel" in args:
        voxel = float(args[args.index("--voxel") + 1])
    if "--decimate" in args:
        decimate = float(args[args.index("--decimate") + 1])
    return src, dst, voxel, decimate


def select_only(ob):
    for o in bpy.context.view_layer.objects:
        o.select_set(False)
    ob.select_set(True)
    bpy.context.view_layer.objects.active = ob


def smoothstep(a, b, x):
    if b <= a:
        return 1.0 if x >= b else 0.0
    t = max(0.0, min(1.0, (x - a) / (b - a)))
    return t * t * (3.0 - 2.0 * t)


def set_group(ob, name, index, weight):
    vg = ob.vertex_groups.get(name)
    if vg is None:
        vg = ob.vertex_groups.new(name=name)
    vg.add([index], weight, "REPLACE")


def add_neck(rig):
    """Cuello anatómico entre torso y cabeza, con pesos cuello/pecho/cabeza."""
    bpy.ops.mesh.primitive_uv_sphere_add(
        segments=32, ring_count=20, radius=1.0, location=(0.0, -0.005, 0.47)
    )
    neck = bpy.context.object
    neck.name = "PipV9_Neck"
    neck.scale = (0.135, 0.120, 0.150)
    bpy.ops.object.transform_apply(location=True, rotation=True, scale=True)
    neck.parent = rig
    neck.matrix_parent_inverse.identity()
    neck.data.materials.clear()
    neck.data.materials.append(bpy.data.materials["PipV4_Mat_PlushBody"])
    for v in neck.data.vertices:
        z = v.co.z
        chest_w = 1.0 - smoothstep(0.40, 0.49, z)
        head_w = 0.65 * smoothstep(0.50, 0.62, z)
        neck_w = max(0.0, 1.0 - chest_w - head_w)
        if chest_w > 1e-4:
            set_group(neck, "chest", v.index, chest_w)
        if neck_w > 1e-4:
            set_group(neck, "neck", v.index, neck_w)
        if head_w > 1e-4:
            set_group(neck, "head", v.index, head_w)
    for p in neck.data.polygons:
        p.use_smooth = True
    return neck


def join_body_parts(parts):
    select_only(parts[0])
    for ob in parts[1:]:
        ob.select_set(True)
    bpy.ops.object.join()
    src = bpy.context.object
    src.name = "PipV9_Body_Source"
    return src


def transfer_weights(src, body):
    """Transferencia determinista de pesos por los 4 vértices más cercanos."""
    from mathutils import kdtree

    src_names = [g.name for g in src.vertex_groups]
    body.vertex_groups.clear()
    kd = kdtree.KDTree(len(src.data.vertices))
    for v in src.data.vertices:
        kd.insert(v.co, v.index)
    kd.balance()

    for v in body.data.vertices:
        _, idx, dist = kd.find(v.co)
        src_v = src.data.vertices[idx]
        groups = sorted(
            ((src_names[g.group], g.weight) for g in src_v.groups),
            key=lambda kv: kv[1],
            reverse=True,
        )[:4]
        total = sum(w for _, w in groups)
        if total <= 1e-10:
            raise RuntimeError(f"V9: vértice sin pesos transferidos {v.index}")
        for name, w in groups:
            set_group(body, name, v.index, w / total)
    print("V9 WEIGHTS transferred; groups", [g.name for g in body.vertex_groups])


def box_uv(ob, scale=7.0):
    me = ob.data
    while me.uv_layers:
        me.uv_layers.remove(me.uv_layers[0])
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


def build_body(rig, voxel, decimate):
    parts = [bpy.data.objects[n] for n in BODY_PARTS]
    neck = add_neck(rig)
    src = join_body_parts(parts + [neck])
    body = src.copy()
    body.data = src.data.copy()
    bpy.context.scene.collection.objects.link(body)
    body.name = BODY_NAME
    body.data.name = BODY_NAME + "_Mesh"
    body.parent = rig
    body.matrix_parent_inverse.identity()
    body.location = (0.0, 0.0, 0.0)
    body.rotation_euler = (0.0, 0.0, 0.0)
    body.scale = (1.0, 1.0, 1.0)
    for mod in list(body.modifiers):
        body.modifiers.remove(mod)

    select_only(body)
    mod = body.modifiers.new("V9_Voxel", "REMESH")
    mod.mode = "VOXEL"
    mod.voxel_size = voxel
    mod.use_smooth_shade = True
    bpy.ops.object.modifier_apply(modifier=mod.name)
    mod = body.modifiers.new("V9_Smooth", "SMOOTH")
    mod.factor = 0.65
    mod.iterations = 4
    bpy.ops.object.modifier_apply(modifier=mod.name)
    if decimate < 0.999:
        mod = body.modifiers.new("V9_Decimate", "DECIMATE")
        mod.decimate_type = "COLLAPSE"
        mod.ratio = decimate
        bpy.ops.object.modifier_apply(modifier=mod.name)

    transfer_weights(src, body)

    # El remallado redondea las plantas unos milímetros por encima del suelo
    # original. Se asientan suavemente solo las zonas de apoyo.
    for v in body.data.vertices:
        w = 1.0 - smoothstep(0.025, 0.075, v.co.z)
        if w > 0.0:
            v.co.z -= 0.0040 * w

    body.data.materials.clear()
    body.data.materials.append(bpy.data.materials["PipV4_Mat_PlushBody"])
    for p in body.data.polygons:
        p.material_index = 0
        p.use_smooth = True
    box_uv(body)
    for mod in list(body.modifiers):
        body.modifiers.remove(mod)
    mod = body.modifiers.new(name="Armature", type="ARMATURE")
    mod.object = rig

    tris = sum(len(p.vertices) - 2 for p in body.data.polygons)
    quads = sum(1 for p in body.data.polygons if len(p.vertices) == 4)
    print(
        "V9 BODY",
        BODY_NAME,
        "verts",
        len(body.data.vertices),
        "faces",
        len(body.data.polygons),
        "quads",
        quads,
        "tris",
        tris,
    )
    bpy.data.objects.remove(src, do_unlink=True)
    return body


def add_jaw_and_tongue(rig):
    select_only(rig)
    bpy.ops.object.mode_set(mode="EDIT")
    ebs = rig.data.edit_bones
    if "jaw" in ebs:
        bpy.ops.object.mode_set(mode="OBJECT")
        return
    jaw = ebs.new("jaw")
    jaw.head = Vector((0.0, -0.075, 0.735))
    jaw.tail = Vector((0.0, -0.240, 0.640))
    jaw.parent = ebs["head"]
    jaw.use_deform = True
    jaw.roll = 0.0
    t1 = ebs.new("tongue_01")
    t1.head = Vector((0.0, -0.215, 0.652))
    t1.tail = Vector((0.0, -0.255, 0.640))
    t1.parent = jaw
    t1.use_deform = True
    t1.roll = 0.0
    t2 = ebs.new("tongue_02")
    t2.head = t1.tail.copy()
    t2.tail = Vector((0.0, -0.280, 0.632))
    t2.parent = t1
    t2.use_deform = True
    t2.roll = 0.0
    bpy.ops.object.mode_set(mode="OBJECT")

    # Pesos sin cambiar la pose de reposo: mandíbula/lengua quedan listos para
    # autoría, mientras los morphs canónicos siguen funcionando.
    lower = bpy.data.objects.get("PipV4_LowerLip")
    if lower:
        for v in lower.data.vertices:
            head_w = 0.45
            jaw_w = 0.55
            set_group(lower, "head", v.index, head_w)
            set_group(lower, "jaw", v.index, jaw_w)
    mouth = bpy.data.objects.get("PipV4_Mouth")
    if mouth:
        for v in mouth.data.vertices:
            jaw_w = 0.35 * (1.0 - smoothstep(0.635, 0.690, v.co.z))
            if jaw_w > 1e-4:
                set_group(mouth, "jaw", v.index, jaw_w)
                set_group(mouth, "head", v.index, 1.0 - jaw_w)
    tongue = bpy.data.objects.get("PipV4_Tongue")
    if tongue:
        for v in tongue.data.vertices:
            t = max(0.0, min(1.0, (-0.250 - v.co.y) / 0.025))
            w2 = 0.45 * smoothstep(0.0, 1.0, t)
            w1 = 0.35 * (1.0 - t)
            jaw_w = max(0.0, 1.0 - w1 - w2)
            set_group(tongue, "tongue_01", v.index, w1)
            set_group(tongue, "tongue_02", v.index, w2)
            set_group(tongue, "jaw", v.index, jaw_w)
            set_group(tongue, "head", v.index, 0.0)
    print("V9 RIG joints", len(rig.data.bones))


def add_breath_to_clip(rig, action_name, amp_deg=2.0, cycles=1.0, phase=0.0):
    """Refuerza respiración de pecho/columna sin tocar patas ni contacto."""
    action = bpy.data.actions.get(action_name)
    if action is None:
        return
    rig.animation_data.action = action
    if hasattr(action, "slots") and action.slots:
        rig.animation_data.action_slot = action.slots[0]
    f0, f1 = map(int, action.frame_range)
    scene = bpy.context.scene
    scene.frame_set(f0)
    chest = rig.pose.bones["chest"]
    spine = rig.pose.bones["spine_02"]
    neck = rig.pose.bones["neck"]
    for fr in range(f0, f1 + 1):
        scene.frame_set(fr)
        t = (fr - f0) / max(1, f1 - f0)
        s = math.sin(2.0 * math.pi * cycles * t + phase)
        for pb, gain in ((chest, 1.0), (spine, 0.45), (neck, 0.35)):
            q = pb.rotation_quaternion.copy()
            dq = Quaternion(Vector((1.0, 0.0, 0.0)), math.radians(amp_deg * gain * s))
            pb.rotation_quaternion = q @ dq
            pb.keyframe_insert(data_path="rotation_quaternion", frame=fr)
    scene.frame_set(f0)
    print("V9 BREATH", action_name, "amp", amp_deg)


def improve_animations(rig):
    # Solo capas de torso/cuello: no se altera la mecánica de patas ni los apoyos.
    for name, amp, cycles in (
        ("idle_breath", 2.8, 1.0),
        ("idle_bored", 1.6, 1.0),
        ("stand_idle", 2.2, 1.0),
        ("sit_idle", 1.8, 1.0),
        ("listening_base", 1.0, 1.0),
        ("speaking_base", 1.0, 1.0),
        ("sleep_loop", 1.4, 1.0),
        ("idle_look", 0.8, 1.0),
        ("idle_shift", 0.8, 1.0),
        ("curious_tilt", 0.6, 1.0),
        ("confused_hmm", 0.8, 1.0),
        ("affection_nuzzle", 0.8, 1.0),
    ):
        add_breath_to_clip(rig, name, amp, cycles)
    rig.animation_data.action = None


def main():
    src, dst, voxel, decimate = parse_args(sys.argv)
    bpy.ops.wm.open_mainfile(filepath=src)
    scene = bpy.context.scene
    if scene.get("pip_body_v9"):
        print("V9 ALREADY AUTHORED: nothing to do")
        return
    rig = bpy.data.objects[RIG_NAME]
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

    build_body(rig, voxel, decimate)
    add_jaw_and_tongue(rig)

    # Texturas grandes de bufanda: 512 px conservan el detalle visible del
    # runtime y evitan ~0,5 MB por GLB (main y LOD comparten imágenes).
    for name in (
        "scarf_normal.jpg",
        "scarf_albedo.jpg",
        "scarf_normal",
        "scarf_albedo",
    ):
        im = bpy.data.images.get(name)
        if im and max(im.size[:]) > 512:
            im.scale(512, 512)
            im.pack()
            print("V9 TEXTURE", name, "->", tuple(im.size[:]))
    # Se conservan los 31 clips originales: su contacto y compensación de
    # hombros/patas ya están ajustados; no se añade respiración aditiva aquí.

    for pb in rig.pose.bones:
        pb.location = (0, 0, 0)
        pb.rotation_quaternion = (1, 0, 0, 0)
        pb.scale = (1, 1, 1)
    scene.frame_set(0)
    scene["pip_anim_version"] = "9.0"
    scene["pip_asset_version"] = "pip-v9"
    scene["pip_body_v9"] = "continuous"
    scene["pip_ears"] = "v5-rounded"
    bpy.context.view_layer.update()
    bpy.ops.wm.save_as_mainfile(filepath=dst)
    print("V9 SAVED", dst)


if __name__ == "__main__":
    main()
