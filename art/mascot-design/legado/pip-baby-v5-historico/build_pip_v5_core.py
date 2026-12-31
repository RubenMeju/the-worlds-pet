#!/usr/bin/env python3
"""Pip V5 — núcleo del activo: cuerpo cuadrúpedo orgánico, 4 patas, cola
recolocada, esqueleto de 52 huesos, pesos y rig de control IK (autoría).

Entrada: piezas V4 de `../pip-baby-v4/pip_baby_v4_character.blend` (cabeza,
cara, orejas, antena, bufanda, materiales y morphs se conservan intactos).
Salida: `pip_baby_v5_base.blend` (escena base sin clips).
"""

import bpy
import bmesh
import math
import os
import sys
from mathutils import Vector, Matrix, Euler, Quaternion

HERE = os.path.dirname(os.path.abspath(__file__))
V4_DIR = os.path.normpath(os.path.join(HERE, "..", "pip-baby-v4"))
SRC_BLEND = os.path.join(V4_DIR, "pip_baby_v4_character.blend")
OUT_BLEND = os.path.join(HERE, "pip_baby_v5_base.blend")
RENDERS = os.path.join(HERE, "renders")

PREFIX = "PipV5_"
OLD_PREFIX = "PipV4_"
STUDIO = {"PipV4_Backdrop", "PipV4_Stage"}


# ---------------------------------------------------------------------------
# Helpers de malla
# ---------------------------------------------------------------------------
def add_ellipsoid_to_bm(bm, center, radii, nu=24, nv=16, rot=None):
    c = Vector(center)

    def v_at(d):
        p = Vector((d.x * radii[0], d.y * radii[1], d.z * radii[2]))
        if rot is not None:
            p = rot @ p
        return bm.verts.new(c + p)

    rings = []
    for j in range(1, nv):
        lat = -math.pi / 2 + math.pi * j / nv
        cl, sl = math.cos(lat), math.sin(lat)
        rings.append(
            [
                v_at(
                    Vector(
                        (
                            math.sin(2 * math.pi * i / nu) * cl,
                            -math.cos(2 * math.pi * i / nu) * cl,
                            sl,
                        )
                    )
                )
                for i in range(nu)
            ]
        )
    south = v_at(Vector((0.0, 0.0, -1.0)))
    north = v_at(Vector((0.0, 0.0, 1.0)))
    for j in range(len(rings) - 1):
        r0, r1 = rings[j], rings[j + 1]
        for i in range(nu):
            i2 = (i + 1) % nu
            bm.faces.new((r0[i], r0[i2], r1[i2], r1[i]))
    for i in range(nu):
        i2 = (i + 1) % nu
        bm.faces.new((south, rings[0][i2], rings[0][i]))
        bm.faces.new((north, rings[-1][i], rings[-1][i2]))


def add_tube_to_bm(bm, rings, nseg=24, layer=None):
    """Tubo articulado: anillos perpendiculares a la tangente de la cadena.

    Cada anillo lleva (centro, rx, ry). Los vértices guardan en `layer` el
    índice de anillo + 1 (0 = pieza auxiliar) para asignar pesos uniformes por
    anillo y que la malla doble sin cizallar alrededor de la circunferencia.
    """
    ring_verts = []
    right = Vector((1.0, 0.0, 0.0))
    fwd = Vector((0.0, 1.0, 0.0))
    for i, (center, rx, ry) in enumerate(rings):
        c = Vector(center)
        ring = []
        for k in range(nseg):
            a = 2.0 * math.pi * k / nseg
            v = bm.verts.new(c + right * (rx * math.cos(a)) + fwd * (ry * math.sin(a)))
            if layer is not None:
                v[layer] = i + 1
            ring.append(v)
        ring_verts.append(ring)
    for i in range(len(ring_verts) - 1):
        r0, r1 = ring_verts[i], ring_verts[i + 1]
        for k in range(nseg):
            k2 = (k + 1) % nseg
            bm.faces.new((r0[k], r0[k2], r1[k2], r1[k]))
    bm.faces.new(tuple(reversed(ring_verts[0])))
    bm.faces.new(tuple(ring_verts[-1]))
    return ring_verts


def make_limb(name, rings, blobs, nseg, material):
    """Pata = tubo con anillos en las articulaciones + mano/pie + dedos.

    Sin remallado por voxel: la topología por anillos da bucles reales en
    hombro/codo/muñeca (y cadera/rodilla/tobillo) para doblar limpio.
    `blobs` son los elipsoides de mano/pie y dedos (mismo material).
    """
    old = bpy.data.objects.get(name)
    if old is not None:
        bpy.data.objects.remove(old, do_unlink=True)
    bm = bmesh.new()
    layer = bm.verts.layers.int.new("limb_ring")
    add_tube_to_bm(bm, rings, nseg=nseg, layer=layer)
    for center, radii in blobs:
        add_ellipsoid_to_bm(bm, center, radii, nu=20, nv=12)
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    me = bpy.data.meshes.new(name + "_Mesh")
    bm.to_mesh(me)
    bm.free()
    ob = bpy.data.objects.new(name, me)
    bpy.context.scene.collection.objects.link(ob)
    me.materials.clear()
    me.materials.append(material)
    for p in me.polygons:
        p.use_smooth = True
    ring_vals = [0] * len(me.vertices)
    attr = me.attributes.get("limb_ring")
    if attr is not None:
        for i in range(len(me.vertices)):
            ring_vals[i] = int(attr.data[i].value)
        me.attributes.remove(attr)
    tens = sum(len(p.vertices) - 2 for p in me.polygons)
    print(
        "V5 LIMB",
        name,
        "verts",
        len(me.vertices),
        "tris",
        tens,
        "rings",
        len(rings),
    )
    return ob, ring_vals


def limb_maps(ob, ring_vals, rings, chain, segdefs, power=2.5, extra_fn=None):
    """Pesos por anillo para el tubo (uniformes en la circunferencia) y por
    posición real para mano/pie/dedos. Sin fuga entre lados."""
    centers = {i + 1: Vector(r[0]) for i, r in enumerate(rings)}
    segs = {b: (Vector(segdefs[b][0]), Vector(segdefs[b][1])) for b in chain}
    maps = []
    for i, v in enumerate(ob.data.vertices):
        rid = ring_vals[i]
        p_eff = centers.get(rid, v.co)
        raw = {}
        for b in chain:
            a, c = segs[b]
            d = point_segment_distance(p_eff, a, c)
            raw[b] = 1.0 / ((d + 0.012) ** power)
        tot = sum(raw.values()) or 1.0
        wmap = {b: w / tot for b, w in raw.items()}
        if extra_fn is not None:
            wmap = extra_fn(v.co, p_eff, wmap)
        maps.append(wmap)
    assign_weights(ob, maps)
    return maps


def make_union(name, parts, voxel, smooth_iter, smooth_factor, target_tris, material):
    old = bpy.data.objects.get(name)
    if old is not None:
        bpy.data.objects.remove(old, do_unlink=True)
    bm = bmesh.new()
    for center, radii in parts:
        add_ellipsoid_to_bm(bm, center, radii)
    bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=1e-5)
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    me = bpy.data.meshes.new(name + "_Mesh")
    bm.to_mesh(me)
    bm.free()
    ob = bpy.data.objects.new(name, me)
    bpy.context.scene.collection.objects.link(ob)
    bpy.context.view_layer.objects.active = ob
    ob.select_set(True)
    mod = ob.modifiers.new("VoxelRemesh", "REMESH")
    mod.mode = "VOXEL"
    mod.voxel_size = voxel
    mod.use_smooth_shade = True
    bpy.ops.object.modifier_apply(modifier=mod.name)
    sm = ob.modifiers.new("Smooth", "SMOOTH")
    sm.factor = smooth_factor
    sm.iterations = smooth_iter
    bpy.ops.object.modifier_apply(modifier=sm.name)
    tris = sum(len(p.vertices) - 2 for p in ob.data.polygons)
    if tris > target_tris:
        dec = ob.modifiers.new("Decimate", "DECIMATE")
        dec.ratio = max(0.05, target_tris / tris)
        bpy.ops.object.modifier_apply(modifier=dec.name)
    ob.data.materials.clear()
    ob.data.materials.append(material)
    for p in ob.data.polygons:
        p.use_smooth = True
    ob.select_set(False)
    print(
        "V5 MESH",
        name,
        "verts",
        len(ob.data.vertices),
        "tris",
        sum(len(p.vertices) - 2 for p in ob.data.polygons),
    )
    return ob


# ---------------------------------------------------------------------------
# Esqueleto V5 (coordenadas Blender: X derecha/izquierda, -Y frontal, Z arriba)
# ---------------------------------------------------------------------------
BONE_DEFS = [
    # Tronco horizontal cuadrúpedo; cuello y cabeza conservan las coordenadas V4
    ("root", (0.0, 0.0, 0.0), (0.0, 0.0, 0.12), None, False),
    ("hips", (0.0, 0.46, 0.35), (0.0, 0.34, 0.38), "root", False),
    ("spine_01", (0.0, 0.34, 0.38), (0.0, 0.20, 0.40), "hips", True),
    ("spine_02", (0.0, 0.20, 0.40), (0.0, 0.0, 0.42), "spine_01", True),
    ("chest", (0.0, 0.0, 0.42), (0.0, 0.0, 0.50), "spine_02", True),
    ("neck", (0.0, 0.0, 0.50), (0.0, 0.0, 0.56), "chest", True),
    ("head", (0.0, 0.0, 0.56), (0.0, 0.0, 0.98), "neck", True),
    # Orejas y antena (idénticas a V4)
    ("ear_L_1", (0.20, 0.00, 0.86), (0.40, 0.01, 0.81), "head", False),
    ("ear_L_2", (0.40, 0.01, 0.81), (0.66, 0.01, 0.58), "ear_L_1", True),
    ("ear_R_1", (-0.20, 0.00, 0.86), (-0.40, 0.01, 0.81), "head", False),
    ("ear_R_2", (-0.40, 0.01, 0.81), (-0.66, 0.01, 0.58), "ear_R_1", True),
    ("antenna_1", (-0.005, 0.010, 0.985), (0.075, 0.020, 1.120), "head", False),
    ("antenna_2", (0.075, 0.020, 1.120), (0.185, 0.008, 1.255), "antenna_1", True),
    ("antenna_3", (0.185, 0.008, 1.255), (0.275, 0.000, 1.176), "antenna_2", True),
    # Cola recolocada (5 huesos a lo largo del tubo desplazado)
    ("tail_1", (-0.04, 0.51, 0.31), (-0.14, 0.56, 0.38), "hips", False),
    ("tail_2", (-0.14, 0.56, 0.38), (-0.26, 0.57, 0.46), "tail_1", True),
    ("tail_3", (-0.26, 0.57, 0.46), (-0.37, 0.54, 0.55), "tail_2", True),
    ("tail_4", (-0.37, 0.54, 0.55), (-0.45, 0.50, 0.61), "tail_3", True),
    ("tail_5", (-0.45, 0.50, 0.61), (-0.49, 0.45, 0.64), "tail_4", True),
    # Bufanda (idéntica a V4)
    ("scarf_1", (0.150, -0.210, 0.52), (0.155, -0.220, 0.40), "chest", False),
    ("scarf_2", (0.155, -0.220, 0.40), (0.170, -0.215, 0.28), "scarf_1", True),
    ("scarf_3", (0.170, -0.215, 0.28), (0.180, -0.210, 0.13), "scarf_2", True),
]
for side, sgn in (("L", 1.0), ("R", -1.0)):
    x = sgn * 0.145
    hx = sgn * 0.185
    BONE_DEFS += [
        # Pata delanteras: escápula -> hombro -> codo -> muñeca -> mano -> 3 dedos
        (
            f"shoulder_{side}",
            (sgn * 0.06, -0.03, 0.40),
            (x, -0.05, 0.34),
            "chest",
            False,
        ),
        (
            f"arm_{side}_1",
            (x, -0.05, 0.34),
            (x, -0.07, 0.225),
            f"shoulder_{side}",
            True,
        ),
        (f"arm_{side}_2", (x, -0.07, 0.225), (x, -0.095, 0.095), f"arm_{side}_1", True),
        (f"hand_{side}", (x, -0.095, 0.095), (x, -0.145, 0.04), f"arm_{side}_2", True),
        (
            f"finger_{side}",
            (x, -0.145, 0.042),
            (x, -0.235, 0.035),
            f"hand_{side}",
            True,
        ),
        (
            f"finger_{side}_in",
            (x - sgn * 0.048, -0.145, 0.042),
            (x - sgn * 0.048, -0.228, 0.035),
            f"hand_{side}",
            False,
        ),
        (
            f"finger_{side}_out",
            (x + sgn * 0.048, -0.145, 0.042),
            (x + sgn * 0.048, -0.228, 0.035),
            f"hand_{side}",
            False,
        ),
        (
            f"arm_{side}_twist",
            (x, -0.05, 0.34),
            (x, -0.07, 0.225),
            f"shoulder_{side}",
            False,
        ),
        # Pata trasera: muslo -> rodilla -> caña -> talón -> pie -> 3 dedos
        (f"leg_{side}_1", (hx, 0.455, 0.32), (hx, 0.44, 0.20), "hips", False),
        (f"leg_{side}_2", (hx, 0.44, 0.20), (hx, 0.42, 0.09), f"leg_{side}_1", True),
        (f"foot_{side}", (hx, 0.42, 0.09), (hx, 0.365, 0.04), f"leg_{side}_2", True),
        (f"toe_{side}", (hx, 0.365, 0.04), (hx, 0.285, 0.03), f"foot_{side}", True),
        (
            f"toe_{side}_in",
            (hx - sgn * 0.048, 0.35, 0.042),
            (hx - sgn * 0.048, 0.272, 0.032),
            f"foot_{side}",
            False,
        ),
        (
            f"toe_{side}_out",
            (hx + sgn * 0.048, 0.35, 0.042),
            (hx + sgn * 0.048, 0.272, 0.032),
            f"foot_{side}",
            False,
        ),
        (f"leg_{side}_twist", (hx, 0.455, 0.32), (hx, 0.44, 0.20), "hips", False),
    ]

TWIST_DEFS = {
    "arm_L_twist": ("arm_L_1", 0.5),
    "arm_R_twist": ("arm_R_1", 0.5),
    "leg_L_twist": ("leg_L_1", 0.5),
    "leg_R_twist": ("leg_R_1", 0.5),
}


# ---------------------------------------------------------------------------
# Utilidades de pesos
# ---------------------------------------------------------------------------
def point_segment_distance(p, a, b):
    ab = b - a
    denom = ab.length_squared
    if denom <= 1e-12:
        return (p - a).length
    t = max(0.0, min(1.0, (p - a).dot(ab) / denom))
    return (p - (a + ab * t)).length


def smoothstep(e0, e1, x):
    if e0 == e1:
        return 0.0 if x < e0 else 1.0
    t = max(0.0, min(1.0, (x - e0) / (e1 - e0)))
    return t * t * (3.0 - 2.0 * t)


def assign_weights(ob, maps):
    ob.vertex_groups.clear()
    groups = {}
    for i, wmap in enumerate(maps):
        items = [(b, w) for b, w in wmap.items() if w > 0.004]
        items.sort(key=lambda kv: kv[1], reverse=True)
        items = items[:4]
        total = sum(w for _, w in items) or 1.0
        for bone, w in items:
            vg = groups.get(bone)
            if vg is None:
                vg = ob.vertex_groups.new(name=bone)
                groups[bone] = vg
            vg.add([i], w / total, "REPLACE")


def smooth_maps(ob, maps, iterations=2, factor=0.45):
    adj = [[] for _ in ob.data.vertices]
    for e in ob.data.edges:
        a, b = e.vertices
        adj[a].append(b)
        adj[b].append(a)
    for _ in range(iterations):
        nxt = []
        for i, mi in enumerate(maps):
            nb = adj[i]
            if not nb:
                nxt.append(dict(mi))
                continue
            acc = {b: w * (1.0 - factor) for b, w in mi.items()}
            share = factor / len(nb)
            for j in nb:
                for b, w in maps[j].items():
                    acc[b] = acc.get(b, 0.0) + w * share
            nxt.append(acc)
        maps = nxt
    return maps


def chain_weights(
    ob, bones, segdefs, power=2.5, smooth=2, smooth_factor=0.45, extra_fn=None
):
    """Pesos por distancia inversa a segmentos + opción de override por dedos."""
    segs = {b: (Vector(segdefs[b][0]), Vector(segdefs[b][1])) for b in bones}
    maps = []
    for v in ob.data.vertices:
        p = v.co
        raw = {}
        for b in bones:
            a, c = segs[b]
            d = point_segment_distance(p, a, c)
            raw[b] = 1.0 / ((d + 0.012) ** power)
        tot = sum(raw.values()) or 1.0
        wmap = {b: w / tot for b, w in raw.items()}
        if extra_fn is not None:
            wmap = extra_fn(p, wmap)
        maps.append(wmap)
    maps = smooth_maps(ob, maps, smooth, smooth_factor)
    assign_weights(ob, maps)
    return maps


# ---------------------------------------------------------------------------
# Construcción del activo
# ---------------------------------------------------------------------------
def main():
    bpy.ops.wm.open_mainfile(filepath=SRC_BLEND)
    scene = bpy.context.scene
    rig_old = bpy.data.objects.get("PipV4_Rig")
    ctrl_old = bpy.data.objects.get("PipV4_ControlRig")
    if rig_old is not None:
        for tr in rig_old.animation_data.nla_tracks if rig_old.animation_data else []:
            tr.mute = True
        rig_old.animation_data_clear()
    # 1) retirar rig/acciones viejas y cuerpo/patas/cola V4
    for ob in list(bpy.data.objects):
        if ob.type == "MESH":
            for mod in list(ob.modifiers):
                if mod.type == "ARMATURE":
                    ob.modifiers.remove(mod)
    for nm in ("PipV4_Body", "PipV4_FrontLeg_L", "PipV4_FrontLeg_R"):
        ob = bpy.data.objects.get(nm)
        if ob is not None:
            bpy.data.objects.remove(ob, do_unlink=True)
    for ob in (rig_old, ctrl_old):
        if ob is not None:
            bpy.data.objects.remove(ob, do_unlink=True)
    for arm in list(bpy.data.armatures):
        bpy.data.armatures.remove(arm)
    for act in list(bpy.data.actions):
        bpy.data.actions.remove(act)

    mat_body = bpy.data.materials["PipV4_Mat_PlushBody"]

    # 2) nuevas mallas orgánicas: torso + 4 patas + cola recolocada
    torso = make_union(
        "PipV5_Torso",
        [
            ((0.0, -0.05, 0.365), (0.195, 0.17, 0.155)),
            ((0.0, 0.17, 0.34), (0.215, 0.21, 0.16)),
            ((0.0, 0.41, 0.345), (0.205, 0.18, 0.16)),
            ((0.0, -0.01, 0.455), (0.155, 0.135, 0.09)),
        ],
        0.0105,
        8,
        0.7,
        9000,
        mat_body,
    )
    front_legs = {}
    hind_legs = {}
    front_rings = {}
    hind_rings = {}
    front_ring_vals = {}
    hind_ring_vals = {}
    for tag, sgn in (("L", 1), ("R", -1)):
        x = sgn * 0.145
        f_rings = [
            ((x, -0.050, 0.362), 0.060, 0.070),
            ((x, -0.055, 0.338), 0.080, 0.090),
            ((x, -0.062, 0.300), 0.081, 0.091),
            ((x, -0.068, 0.262), 0.076, 0.085),
            ((x, -0.072, 0.228), 0.070, 0.078),
            ((x, -0.077, 0.196), 0.068, 0.074),
            ((x, -0.083, 0.160), 0.066, 0.073),
            ((x, -0.091, 0.125), 0.072, 0.084),
            ((x, -0.100, 0.090), 0.080, 0.100),
            ((x, -0.105, 0.068), 0.085, 0.112),
        ]
        f_blobs = [
            ((x, -0.105, 0.062), (0.085, 0.115, 0.058)),
            ((x - 0.047, -0.180, 0.045), (0.033, 0.048, 0.042)),
            ((x, -0.196, 0.045), (0.035, 0.050, 0.043)),
            ((x + 0.047, -0.180, 0.045), (0.033, 0.048, 0.042)),
        ]
        ob, rv = make_limb(f"PipV5_FrontLeg_{tag}", f_rings, f_blobs, 24, mat_body)
        front_legs[tag] = ob
        front_rings[tag] = f_rings
        front_ring_vals[tag] = rv
        hx = sgn * 0.185
        h_rings = [
            ((hx, 0.455, 0.318), 0.085, 0.098),
            ((hx, 0.455, 0.290), 0.102, 0.116),
            ((hx, 0.450, 0.252), 0.093, 0.104),
            ((hx, 0.442, 0.214), 0.083, 0.091),
            ((hx, 0.440, 0.180), 0.076, 0.084),
            ((hx, 0.438, 0.145), 0.072, 0.079),
            ((hx, 0.436, 0.112), 0.070, 0.078),
            ((hx, 0.422, 0.082), 0.078, 0.096),
            ((hx, 0.402, 0.060), 0.086, 0.112),
        ]
        h_blobs = [
            ((hx, 0.395, 0.058), (0.088, 0.118, 0.056)),
            ((hx - 0.048, 0.315, 0.045), (0.034, 0.050, 0.042)),
            ((hx, 0.298, 0.045), (0.036, 0.052, 0.043)),
            ((hx + 0.048, 0.315, 0.045), (0.034, 0.050, 0.042)),
        ]
        ob, rv = make_limb(f"PipV5_HindLeg_{tag}", h_rings, h_blobs, 24, mat_body)
        hind_legs[tag] = ob
        hind_rings[tag] = h_rings
        hind_ring_vals[tag] = rv

    tail_src = bpy.data.objects.get("PipV4_Tail")
    if tail_src is None:
        raise RuntimeError("Falta PipV4_Tail en la fuente")
    tail = tail_src.copy()
    tail.data = tail_src.data.copy()
    tail.name = "PipV5_Tail"
    bpy.context.scene.collection.objects.link(tail)
    for mod in list(tail.modifiers):
        tail.modifiers.remove(mod)
    bpy.data.objects.remove(tail_src, do_unlink=True)
    tail.vertex_groups.clear()
    tail.shape_key_clear()
    tail.parent = None
    tail.matrix_world = Matrix.Identity(4)
    for v in tail.data.vertices:
        v.co += Vector((0.0, 0.39, 0.14))
    for p in tail.data.polygons:
        p.use_smooth = True
    tail.data.update()

    # 3) armadura V5
    arm = bpy.data.armatures.new("PipV5_Armature")
    rig = bpy.data.objects.new("PipV5_Rig", arm)
    scene.collection.objects.link(rig)
    bpy.context.view_layer.objects.active = rig
    rig.select_set(True)
    bpy.ops.object.mode_set(mode="EDIT")
    created = {}
    for name, head, tailp, parent, connect in BONE_DEFS:
        eb = arm.edit_bones.new(name)
        eb.head = Vector(head)
        eb.tail = Vector(tailp)
        eb.roll = 0.0
        if parent:
            eb.parent = created[parent]
            eb.use_connect = connect
        created[name] = eb
    bpy.ops.object.mode_set(mode="OBJECT")
    rig.show_in_front = True
    rig.display_type = "WIRE"
    print("V5 ARMATURE bones:", len(arm.bones))

    # 4) bind: piezas V4 conservan sus grupos; mallas nuevas reciben pesos V5
    segment_defs = {name: (h, t) for name, h, t, _p, _c in BONE_DEFS}
    creature_meshes = [
        ob
        for ob in bpy.data.objects
        if ob.type == "MESH"
        and ob.name not in STUDIO
        and (ob.name.startswith(OLD_PREFIX) or ob.name.startswith(PREFIX))
    ]
    for ob in creature_meshes:
        if (
            ob is torso
            or ob in list(front_legs.values()) + list(hind_legs.values())
            or ob is tail
        ):
            continue
        # piezas V4 con pesos válidos (cara, cabeza, orejas, antena, bufanda, orb)
        mod = ob.modifiers.new("Armature", "ARMATURE")
        mod.object = rig
        ob.parent = rig
        ob.matrix_parent_inverse = rig.matrix_world.inverted()

    def attach(ob):
        mod = ob.modifiers.new("Armature", "ARMATURE")
        mod.object = rig
        ob.parent = rig
        ob.matrix_parent_inverse = rig.matrix_world.inverted()

    # Torso: cadena hips/spine_01/spine_02/chest por banda Y
    maps = []
    for v in torso.data.vertices:
        y = v.co.y
        chest = 1.0 - smoothstep(-0.10, 0.10, y)
        spine2 = smoothstep(-0.10, 0.10, y) * (1.0 - smoothstep(0.10, 0.24, y))
        spine1 = smoothstep(0.10, 0.24, y) * (1.0 - smoothstep(0.30, 0.45, y))
        hips = smoothstep(0.30, 0.45, y)
        maps.append(
            {
                "chest": chest + 1e-4,
                "spine_02": spine2 + 1e-4,
                "spine_01": spine1 + 1e-4,
                "hips": hips + 1e-4,
            }
        )
    maps = smooth_maps(torso, maps, 2, 0.4)
    assign_weights(torso, maps)
    attach(torso)

    # Patas delanteras
    for tag, sgn in (("L", 1), ("R", -1)):
        ob = front_legs[tag]
        x = sgn * 0.145
        chain = [
            f"shoulder_{tag}",
            f"arm_{tag}_1",
            f"arm_{tag}_2",
            f"hand_{tag}",
            f"finger_{tag}",
            f"finger_{tag}_in",
            f"finger_{tag}_out",
        ]

        def front_extra(p, p_eff, wmap, tag=tag, sgn=sgn, x=x):
            w = dict(wmap)
            # dedos: zona delantera de la mano
            if p.z < 0.095 and p.y < -0.125:
                centers = [
                    (x - 0.047, f"finger_{tag}_in"),
                    (x, f"finger_{tag}"),
                    (x + 0.047, f"finger_{tag}_out"),
                ]
                digit = {}
                tot = 0.0
                for cx, bn in centers:
                    d = abs(p.x - cx)
                    val = math.exp(-(d * d) / (2 * 0.028 * 0.028))
                    digit[bn] = val
                    tot += val
                tot = tot or 1.0
                tip = smoothstep(0.150, 0.185, -p.y)
                base_hand = {k: v * (1.0 - tip) for k, v in w.items()}
                for bn, val in digit.items():
                    base_hand[bn] = base_hand.get(bn, 0.0) + tip * val / tot
                w = base_hand
            # parte alta: mezcla con el torso (shoulder) para que el casquete no se separe
            top = smoothstep(0.315, 0.365, p_eff.z)
            if top > 0.001:
                w = {k: v * (1.0 - top * 0.62) for k, v in w.items()}
                w[f"shoulder_{tag}"] = w.get(f"shoulder_{tag}", 0.0) + top * 0.62
            return w

        limb_maps(
            ob,
            front_ring_vals[tag],
            front_rings[tag],
            chain,
            segment_defs,
            power=2.5,
            extra_fn=front_extra,
        )
        attach(ob)

    # Patas traseras
    for tag, sgn in (("L", 1), ("R", -1)):
        ob = hind_legs[tag]
        hx = sgn * 0.185
        chain = [
            f"leg_{tag}_1",
            f"leg_{tag}_2",
            f"foot_{tag}",
            f"toe_{tag}",
            f"toe_{tag}_in",
            f"toe_{tag}_out",
        ]

        def hind_extra(p, p_eff, wmap, tag=tag, sgn=sgn, hx=hx):
            w = dict(wmap)
            if p.z < 0.095 and p.y < 0.39:
                centers = [
                    (hx - 0.048, f"toe_{tag}_in"),
                    (hx, f"toe_{tag}"),
                    (hx + 0.048, f"toe_{tag}_out"),
                ]
                digit = {}
                tot = 0.0
                for cx, bn in centers:
                    d = abs(p.x - cx)
                    val = math.exp(-(d * d) / (2 * 0.028 * 0.028))
                    digit[bn] = val
                    tot += val
                tot = tot or 1.0
                tip = 1.0 - smoothstep(0.285, 0.335, p.y)
                base_foot = {k: v * (1.0 - tip) for k, v in w.items()}
                for bn, val in digit.items():
                    base_foot[bn] = base_foot.get(bn, 0.0) + tip * val / tot
                w = base_foot
            top = smoothstep(0.325, 0.375, p_eff.z)
            if top > 0.001:
                w = {k: v * (1.0 - top * 0.58) for k, v in w.items()}
                w[f"leg_{tag}_1"] = w.get(f"leg_{tag}_1", 0.0) + top * 0.58
            return w

        limb_maps(
            ob,
            hind_ring_vals[tag],
            hind_rings[tag],
            chain,
            segment_defs,
            power=2.5,
            extra_fn=hind_extra,
        )
        attach(ob)

    # Cola: 5 huesos
    tail_chain = ["tail_1", "tail_2", "tail_3", "tail_4", "tail_5"]
    chain_weights(
        tail, tail_chain, segment_defs, power=2.2, smooth=3, smooth_factor=0.45
    )
    attach(tail)

    # 5) rig de control (autoría, no se exporta)
    ctrl_arm = bpy.data.armatures.new("PipV5_ControlArmature")
    ctrl = bpy.data.objects.new("PipV5_ControlRig", ctrl_arm)
    scene.collection.objects.link(ctrl)
    ctrl.show_in_front = True
    bpy.context.view_layer.objects.active = ctrl
    ctrl.select_set(True)
    bpy.ops.object.mode_set(mode="EDIT")
    cd = {
        "CTRL_root": ((0, 0, 0), (0, 0, 0.2)),
        "CTRL_pelvis": ((0, 0.46, 0.35), (0, 0.46, 0.5)),
        "CTRL_chest": ((0, 0.02, 0.42), (0, 0.02, 0.57)),
        "CTRL_head": ((0, 0, 0.7), (0, 0, 0.95)),
        "IK_F_L": ((0.145, -0.18, 0.04), (0.145, -0.18, 0.17)),
        "IK_F_R": ((-0.145, -0.18, 0.04), (-0.145, -0.18, 0.17)),
        "POLE_E_L": ((0.145, 0.12, 0.22), (0.145, 0.12, 0.32)),
        "POLE_E_R": ((-0.145, 0.12, 0.22), (-0.145, 0.12, 0.32)),
        "IK_H_L": ((0.185, 0.30, 0.04), (0.185, 0.30, 0.17)),
        "IK_H_R": ((-0.185, 0.30, 0.04), (-0.185, 0.30, 0.17)),
        "POLE_K_L": ((0.185, 0.15, 0.18), (0.185, 0.15, 0.28)),
        "POLE_K_R": ((-0.185, 0.15, 0.18), (-0.185, 0.15, 0.28)),
        "CTRL_tail": ((-0.04, 0.51, 0.31), (-0.04, 0.51, 0.46)),
    }
    made = {}
    for name, (h, t) in cd.items():
        eb = ctrl_arm.edit_bones.new(name)
        eb.head = Vector(h)
        eb.tail = Vector(t)
        made[name] = eb
    for name, parent in (
        ("CTRL_pelvis", "CTRL_root"),
        ("CTRL_chest", "CTRL_root"),
        ("CTRL_head", "CTRL_chest"),
        ("CTRL_tail", "CTRL_pelvis"),
    ):
        made[name].parent = made[parent]
    bpy.ops.object.mode_set(mode="OBJECT")
    # restricciones IK desactivadas por defecto (se activan con el conmutador de autoría)
    for tag in ("L", "R"):
        for bone, target, pole, prop in (
            (f"arm_{tag}_2", f"IK_F_{tag}", f"POLE_E_{tag}", f"ik_front_{tag}"),
            (f"leg_{tag}_2", f"IK_H_{tag}", f"POLE_K_{tag}", f"ik_hind_{tag}"),
        ):
            c = rig.pose.bones[bone].constraints.new("IK")
            c.name = "IK_" + prop
            c.target = ctrl
            c.subtarget = target
            c.pole_target = ctrl
            c.pole_subtarget = pole
            c.chain_count = 2
            c.influence = 0.0
    for prop in ("ik_front_L", "ik_front_R", "ik_hind_L", "ik_hind_R"):
        rig[prop] = 0.0
    print("V5 CONTROL RIG bones:", len(ctrl_arm.bones))

    # 6) ordenar colecciones/objetos y guardar
    for ob in bpy.context.selected_objects:
        ob.select_set(False)
    bpy.context.view_layer.objects.active = rig
    bpy.ops.wm.save_as_mainfile(filepath=OUT_BLEND)
    print("V5 BASE SAVED", OUT_BLEND)


if __name__ == "__main__":
    main()
