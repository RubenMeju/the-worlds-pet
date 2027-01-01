#!/usr/bin/env python3
"""Autoría V6: pasada de arte, anatomía de orejas, limpieza de rig y optimización.

Uso:
    flatpak run org.blender.Blender -b -P art/mascot-design/pip-baby-v6/author_v6.py
    ... -- --in <blend V5.1> --out <blend V6>

Parte de `sources/pip_baby_v6_character.blend` (copia de V5.1) y aplica:

1. Cabeza/cara: +6 % de cabeza y ojos +12 % (lids/glints solidarios), cejas,
   nariz y boca ligeramente mayores; copete visible; cola +18 %; se elimina el
   segundo anillo de bufanda (lectura de una sola vuelta).
2. Orejas nuevas paramétricas: erguidas, grandes y puntiagudas, con parche
   interno limpio (sin borde dentado), 2 materiales, UV, shape keys
   `perk`/`droop` y pesos head/ear_1/ear_2; huesos de oreja recolocados.
3. Materiales: paleta más clara/lila-rosada, roughness/sheen de peluche y
   backface culling en mallas cerradas.
4. Rig: se eliminan los 4 huesos twist inertes (y sus canales en las 31
   acciones) y el ControlRig decorativo; joints 52 → 48.
5. Optimización: se fusionan los 4 mechones en `PipV4_CrownTufts` y la bufanda
   en `PipV4_Scarf` (menos mallas/primitivas).

No cambia el número de clips (54), morphs canónicos (30) ni nombres de huesos
usados por el runtime. Se niega a reaplicarse si `pip_anim_version == "6.0"`.
"""

import math
import os
import sys

import bpy
import bmesh
from mathutils import Vector

HERE = os.path.dirname(os.path.abspath(__file__))
SRC = os.path.join(HERE, "sources", "pip_baby_v6_character.blend")
DST = SRC
RIG_NAME = "PipV5_Rig"
TWIST_BONES = ["arm_L_twist", "arm_R_twist", "leg_L_twist", "leg_R_twist"]


def parse_args(argv):
    args = argv[argv.index("--") + 1 :] if "--" in argv else []
    src, dst = SRC, DST
    if "--in" in args:
        src = os.path.abspath(args[args.index("--in") + 1])
    if "--out" in args:
        dst = os.path.abspath(args[args.index("--out") + 1])
    return src, dst


# ---------------------------------------------------------------------------
# Utilidades de malla / shape keys
# ---------------------------------------------------------------------------
def object_vertices(ob):
    return [v.co.copy() for v in ob.data.vertices]


def transform_object(ob, fn):
    me = ob.data
    me.vertices.foreach_set("co", [c for v in me.vertices for c in fn(v.co.copy())])
    if me.shape_keys:
        for kb in me.shape_keys.key_blocks:
            for i, d in enumerate(kb.data):
                d.co = fn(d.co.copy())
    me.update()


def center_of(ob):
    vs = object_vertices(ob)
    mn = Vector((min(v.x for v in vs), min(v.y for v in vs), min(v.z for v in vs)))
    mx = Vector((max(v.x for v in vs), max(v.y for v in vs), max(v.z for v in vs)))
    return (mn + mx) * 0.5


def scale_about(objs, pivot, factor, shift=(0.0, 0.0, 0.0)):
    if isinstance(factor, (int, float)):
        factor = (factor, factor, factor)
    pivot = Vector(pivot)
    shift = Vector(shift)

    def fn(p):
        d = p - pivot
        return Vector((pivot.x + d.x * factor[0], pivot.y + d.y * factor[1], pivot.z + d.z * factor[2])) + shift

    for ob in objs:
        transform_object(ob, fn)


def select_only(objs, active=None):
    for ob in bpy.context.view_layer.objects:
        ob.select_set(False)
    for ob in objs:
        ob.select_set(True)
    bpy.context.view_layer.objects.active = active or objs[0]


# ---------------------------------------------------------------------------
# 1. Cabeza, cara, copete, cola, bufanda
# ---------------------------------------------------------------------------
def pass_face_and_proportions(rig):
    head_pivot = Vector((0.0, 0.0, 0.55))
    head_group = [
        "PipV4_Head", "PipV4_Eye_L", "PipV4_Eye_R",
        "PipV4_UpperLid_L", "PipV4_UpperLid_R",
        "PipV4_UpperLidFold_L", "PipV4_UpperLidFold_R",
        "PipV4_LowerLid_L", "PipV4_LowerLid_R",
        "PipV4_GlintMain_L", "PipV4_GlintMain_R",
        "PipV4_GlintSmall_L", "PipV4_GlintSmall_R",
        "PipV4_Brow_L", "PipV4_Brow_R", "PipV4_Nose",
        "PipV4_Mouth", "PipV4_LowerLip", "PipV4_Tongue",
    ]
    objs = [bpy.data.objects[n] for n in head_group]
    scale_about(objs, head_pivot, 1.06)

    # Ojos + párpados + brillos: +12 % solidario alrededor del centro del ojo.
    for side, eye_name in (("L", "PipV4_Eye_L"), ("R", "PipV4_Eye_R")):
        eye_objs = [
            bpy.data.objects[eye_name],
            bpy.data.objects[f"PipV4_UpperLid_{side}"],
            bpy.data.objects[f"PipV4_UpperLidFold_{side}"],
            bpy.data.objects[f"PipV4_LowerLid_{side}"],
            bpy.data.objects[f"PipV4_GlintMain_{side}"],
            bpy.data.objects[f"PipV4_GlintSmall_{side}"],
        ]
        c = center_of(bpy.data.objects[eye_name])
        shift = Vector((0.006 if side == "L" else -0.006, -0.003, 0.004))
        scale_about(eye_objs, c, 1.12, shift)

    # Cejas algo mayores y separadas.
    for side, name in (("L", "PipV4_Brow_L"), ("R", "PipV4_Brow_R")):
        ob = bpy.data.objects[name]
        scale_about([ob], center_of(ob), 1.10, (0.004 if side == "L" else -0.004, -0.002, 0.004))

    # Nariz y conjunto boca/labio/lengua.
    nose = bpy.data.objects["PipV4_Nose"]
    scale_about([nose], center_of(nose), 1.07, (0.0, -0.003, 0.0))
    mouth_objs = [bpy.data.objects[n] for n in ("PipV4_Mouth", "PipV4_LowerLip", "PipV4_Tongue")]
    scale_about(mouth_objs, center_of(bpy.data.objects["PipV4_Mouth"]), 1.05)

    # Copete: sigue la escala de cabeza y se agranda para que se lea.
    tufts = [bpy.data.objects[f"PipV4_CrownTuft{i}"] for i in range(4)]
    scale_about(tufts, head_pivot, 1.06)
    tcenter = Vector((0.0, 0.0, 0.0))
    for ob in tufts:
        tcenter += center_of(ob) / 4.0
    scale_about(tufts, tcenter, 1.55, (0.0, -0.005, -0.012))

    # Cola: pluma más grande (pivote en la grupa).
    tail = bpy.data.objects["PipV5_Tail"]
    pivot = Vector((-0.04, 0.51, 0.31))
    # Se eleva 2 cm para que la pluma no penetre el suelo en las poses sentadas.
    scale_about([tail], pivot, (1.16, 1.12, 1.22), (0.0, 0.0, 0.020))

    # Bufanda: una sola vuelta (se elimina el anillo superior).
    up = bpy.data.objects.get("PipV4_ScarfLoopUp")
    if up is not None:
        me = up.data
        bpy.data.objects.remove(up, do_unlink=True)
        if me.users == 0:
            bpy.data.meshes.remove(me)
    low = bpy.data.objects["PipV4_ScarfLoopLow"]
    scale_about([low], Vector((0.0, 0.0, 0.52)), (1.02, 1.02, 1.10), (0.0, 0.0, -0.012))


# ---------------------------------------------------------------------------
# 2. Orejas nuevas
# ---------------------------------------------------------------------------
def ear_side_geometry(side, nv=17, nu=12, w0=0.150):
    """Devuelve (verts, faces, mat_idx, uvs, vinfo) de una oreja cerrada.

    side=+1 oreja izquierda (+X), side=-1 derecha. Coordenadas mundo.
    """
    base = Vector((side * 0.255, 0.0, 0.925))
    tip = Vector((side * 0.485, 0.035, 1.485))
    axis = tip - base
    h = axis.length
    axis.normalize()
    # Eje de ancho en el plano XZ, perpendicular al eje de la oreja.
    wdir = Vector((axis.z, 0.0, -axis.x))
    if wdir.x * side < 0:
        wdir = -wdir
    wdir.normalize()
    # Vector normal frontal (hacia -Y).
    front = Vector((0.0, -1.0, 0.0))

    def profile(v):
        # ancho: base ancha, punta afilada
        w = (1.0 - v ** 1.25) ** 0.72 * (1.0 + 0.10 * math.sin(math.pi * v))
        return max(0.012, w0 * w)

    def centerline(v):
        # ligera curva hacia fuera y adelante
        return base + axis * v + wdir * (side * 0.018 * math.sin(math.pi * v)) + Vector((0.0, -0.02 * v, 0.0))

    verts = []
    index = {}  # (j,k,fb) -> vertex idx, fb: 'F'/'B'

    def add_vertex(p):
        verts.append(Vector(p))
        return len(verts) - 1

    # filas j=0..nv-1 (la punta v=1 es un único vértice)
    for j in range(nv):
        v = j / nv
        c = centerline(v)
        w = profile(v)
        thick = 0.055 * (1.0 - 0.55 * v) + 0.018
        cup = 0.045 * math.sin(math.pi * min(1.0, v * 1.05)) ** 0.8
        for k in range(nu + 1):
            u = -1.0 + 2.0 * k / nu
            # borde (k=0 o k=nu) y base (j=0): un solo vértice compartido
            shared = (k == 0 or k == nu or j == 0)
            # hits: la superficie frontal se hunde hacia +Y en el centro (cuenca)
            y_rim = c.y
            if shared:
                p = c + wdir * (u * w) + Vector((0.0, 0.0, 0.0))
                index[(j, k, "S")] = add_vertex(p)
            else:
                bulge = (1.0 - u * u)
                dish = 0.010 * math.sin(math.pi * v) * bulge
                y_f = y_rim - 0.5 * thick + cup * bulge * (0.35 + 0.65 * math.sin(math.pi * v)) + 0.0
                y_b = y_rim + 0.5 * thick + dish
                base_p = c + wdir * (u * w)
                p_f = base_p + Vector((0.0, y_f - c.y, 0.0)) + front * 0.0
                p_b = base_p + Vector((0.0, y_b - c.y, 0.0))
                index[(j, k, "F")] = add_vertex(p_f)
                index[(j, k, "B")] = add_vertex(p_b)
    tip_idx = add_vertex(tip)
    # índices auxiliares
    def idx(j, k, fb):
        if j >= nv:
            return tip_idx
        if k == 0 or k == nu or j == 0:
            return index[(j, k, "S")]
        return index[(j, k, fb)]

    faces = []
    mat_idx = []
    face_uvs = []  # uv por loop

    def add_face(ids, mat, uv):
        faces.append(tuple(ids))
        mat_idx.append(mat)
        face_uvs.append(uv)

    for fb in ("F", "B"):
        for j in range(nv):
            v0 = j / nv
            v1 = (j + 1) / nv
            for k in range(nu):
                u0 = -1.0 + 2.0 * k / nu
                u1 = -1.0 + 2.0 * (k + 1) / nu
                a = idx(j, k, fb)
                b = idx(j, k + 1, fb)
                c = idx(j + 1, k + 1, fb)
                d = idx(j + 1, k, fb)
                ids = [a, b, c, d] if fb == "F" else [a, d, c, b]
                # orientación se recalcula con bmesh; material: parche interno en frente
                inner = (
                    fb == "F"
                    and 2 <= j <= nv - 4
                    and 1 <= k <= nu - 2
                )
                mat = 1 if inner else 0
                uvs = []
                for (uu, vv) in ((u0, v0), (u1, v0), (u1, v1), (u0, v1)):
                    if fb == "B":
                        uvs.append((uu, vv))
                    else:
                        uvs.append((uu, vv))
                if fb == "B":
                    uvs = [uvs[0], uvs[3], uvs[2], uvs[1]]
                # duplicados en la punta -> degradar a triángulo
                clean = []
                for x in ids:
                    if not clean or clean[-1] != x:
                        clean.append(x)
                if len(clean) > 1 and clean[0] == clean[-1]:
                    clean.pop()
                if len(set(clean)) < 3:
                    continue
                # uvs corresponden al orden original; reordenar si se quitó el último duplicado
                add_face(clean, mat, uvs[: len(clean)] if len(clean) == len(ids) else uvs[: len(clean)])

    # Añadir UVs más simples: construir después por coordenada paramétrica de cada vértice
    return verts, faces, mat_idx, face_uvs, tip_idx, nv, nu


def build_ear(rig, side, mat_outer, mat_inner):
    suffix = "L" if side > 0 else "R"
    name = f"PipV4_Ear_{suffix}"
    old = bpy.data.objects.get(name)
    if old is not None:
        me = old.data
        bpy.data.objects.remove(old, do_unlink=True)
        if me.users == 0:
            bpy.data.meshes.remove(me)

    nv, nu = 17, 12
    w0 = 0.150
    base = Vector((side * 0.255, 0.0, 0.925))
    tip = Vector((side * 0.485, 0.035, 1.485))
    axis = tip - base
    axis_n = axis.normalized()
    wdir = Vector((axis_n.z, 0.0, -axis_n.x))
    if wdir.x * side < 0:
        wdir = -wdir
    wdir.normalize()

    verts = []
    vparam = {}  # vertex index -> (u, v)
    index = {}

    def addv(p, u, v):
        verts.append(Vector(p))
        vparam[len(verts) - 1] = (u, v)
        return len(verts) - 1

    def profile(v):
        w = (1.0 - v ** 1.25) ** 0.72 * (1.0 + 0.10 * math.sin(math.pi * v))
        return max(0.012, w0 * w)

    def centerline(v):
        return base + axis * v + wdir * (side * 0.018 * math.sin(math.pi * v)) + Vector((0.0, -0.02 * v, 0.0))

    for j in range(nv):
        v = j / nv
        c = centerline(v)
        w = profile(v)
        thick = 0.055 * (1.0 - 0.55 * v) + 0.018
        cup = 0.045 * math.sin(math.pi * min(1.0, v * 1.05)) ** 0.8
        for k in range(nu + 1):
            u = -1.0 + 2.0 * k / nu
            if k == 0 or k == nu or j == 0:
                p = c + wdir * (u * w)
                index[(j, k, "S")] = addv(p, u, v)
            else:
                bulge = 1.0 - u * u
                y_f = -0.5 * thick + cup * bulge * (0.35 + 0.65 * math.sin(math.pi * v))
                y_b = 0.5 * thick + 0.010 * math.sin(math.pi * v) * bulge
                bp = c + wdir * (u * w)
                index[(j, k, "F")] = addv(bp + Vector((0.0, y_f, 0.0)), u, v)
                index[(j, k, "B")] = addv(bp + Vector((0.0, y_b, 0.0)), u, v)
    tip_idx = addv(tip, 0.0, 1.0)
    vparam[tip_idx] = (0.0, 1.0)

    def idx(j, k, fb):
        if j >= nv:
            return tip_idx
        if k == 0 or k == nu or j == 0:
            return index[(j, k, "S")]
        return index[(j, k, fb)]

    faces = []
    mat_idx = []
    uv_loops = []
    for fb in ("F", "B"):
        for j in range(nv):
            for k in range(nu):
                a = idx(j, k, fb)
                b = idx(j, k + 1, fb)
                c = idx(j + 1, k + 1, fb)
                d = idx(j + 1, k, fb)
                ids = [a, b, c, d] if fb == "F" else [a, d, c, b]
                clean = []
                for x in ids:
                    if x not in clean:
                        clean.append(x)
                if len(clean) < 3:
                    continue
                inner = fb == "F" and 2 <= j <= nv - 4 and 1 <= k <= nu - 2
                faces.append(tuple(clean))
                mat_idx.append(1 if inner else 0)
                uv_loops.append([vparam[x] for x in clean])

    me = bpy.data.meshes.new(name + "_Mesh")
    me.from_pydata(verts, [], faces)
    me.update()
    ob = bpy.data.objects.new(name, me)
    scene = bpy.context.scene
    scene.collection.objects.link(ob)
    ob.parent = rig
    ob.matrix_parent_inverse.identity()
    me.materials.append(mat_outer)
    me.materials.append(mat_inner)
    for poly, mi in zip(me.polygons, mat_idx):
        poly.material_index = mi
        poly.use_smooth = True
    # UVs
    uv = me.uv_layers.new(name="UVMap")
    for pidx, poly in enumerate(me.polygons):
        uvs = uv_loops[pidx]
        for li, co in zip(poly.loop_indices, uvs):
            uu, vv = co
            uv.data[li].uv = (0.06 + 0.88 * (uu * 0.5 + 0.5), 0.06 + 0.86 * vv)
    # normales consistentes hacia fuera
    bm = bmesh.new()
    bm.from_mesh(me)
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    bm.to_mesh(me)
    bm.free()
    me.update()

    # Pesos: head en la base, ear_1 en la mitad inferior, ear_2 en la superior.
    vg_head = ob.vertex_groups.new(name="head")
    vg_e1 = ob.vertex_groups.new(name=f"ear_{suffix}_1")
    vg_e2 = ob.vertex_groups.new(name=f"ear_{suffix}_2")
    for i, (u, v) in enumerate(vparam.values()):
        # base (v<0.18) anclada a head; resto repartido entre ear_1 y ear_2
        head_w = max(0.0, 1.0 - v / 0.20) * 0.7
        rem = 1.0 - head_w
        e2 = smoothstep(0.42, 0.78, v)
        w2 = rem * e2
        w1 = rem * (1.0 - e2)
        if head_w > 1e-4:
            vg_head.add([i], head_w, "REPLACE")
        if w1 > 1e-4:
            vg_e1.add([i], w1, "REPLACE")
        if w2 > 1e-4:
            vg_e2.add([i], w2, "REPLACE")

    # Armature modifier
    mod = ob.modifiers.new(name="Armature", type="ARMATURE")
    mod.object = rig

    # Shape keys relativas: Basis, perk, droop
    ob.shape_key_add(name="Basis", from_mix=False)
    perk = ob.shape_key_add(name="perk", from_mix=False)
    droop = ob.shape_key_add(name="droop", from_mix=False)
    basis = me.vertices
    for i in range(len(verts)):
        _, v = vparam[i]
        p = verts[i]
        # perk: estira hacia arriba y afuera, abre algo la oreja
        d_perk = axis_n * (0.045 * v ** 1.6) + Vector((side * 0.022 * v ** 1.5, 0.0, 0.020 * v ** 1.5))
        perk.data[i].co = p + d_perk
        # droop: la punta cae hacia fuera/adelante
        d_droop = Vector((side * 0.230 * v ** 1.7, -0.050 * v ** 1.4, -0.190 * v ** 1.8))
        droop.data[i].co = p + d_droop
    for kb in (perk, droop):
        kb.value = 0.0
    ob.active_shape_key_index = 0
    print("V6 EAR", name, "verts", len(verts), "faces", len(faces))
    return ob


def smoothstep(a, b, x):
    if b <= a:
        return 1.0 if x >= b else 0.0
    t = max(0.0, min(1.0, (x - a) / (b - a)))
    return t * t * (3.0 - 2.0 * t)


def update_ear_bones(rig):
    bpy.context.view_layer.objects.active = rig
    rig.select_set(True)
    bpy.ops.object.mode_set(mode="EDIT")
    ebs = rig.data.edit_bones
    for side, sfx in ((1, "L"), (-1, "R")):
        b1 = ebs[f"ear_{sfx}_1"]
        b2 = ebs[f"ear_{sfx}_2"]
        head = Vector((side * 0.250, 0.000, 0.930))
        mid = Vector((side * 0.360, 0.012, 1.205))
        tip = Vector((side * 0.482, 0.030, 1.470))
        b1.head = head
        b1.tail = mid
        b2.head = mid
        b2.tail = tip
        b1.align_roll(Vector((0.0, -1.0, 0.0)))
        b2.align_roll(Vector((0.0, -1.0, 0.0)))
    bpy.ops.object.mode_set(mode="OBJECT")


# ---------------------------------------------------------------------------
# 3. Materiales
# ---------------------------------------------------------------------------
def pass_materials():
    plush = {
        "PipV4_Mat_PlushBody": (0.500, 0.340, 0.800, 1.0),
        "PipV4_Mat_PlushTail": (0.545, 0.375, 0.830, 1.0),
        "PipV4_Mat_EarOuter": (0.520, 0.350, 0.820, 1.0),
        "PipV4_Mat_Head": (1.0, 1.0, 1.0, 1.0),
        "PipV4_Mat_Brow": (0.335, 0.195, 0.610, 1.0),
        "PipV4_Mat_LidSkin": (0.560, 0.390, 0.840, 1.0),
        "PipV4_Mat_LidLower": (0.820, 0.620, 0.790, 1.0),
    }
    for name, color in plush.items():
        mat = bpy.data.materials.get(name)
        if not mat or not mat.use_nodes:
            continue
        bs = next((n for n in mat.node_tree.nodes if n.type == "BSDF_PRINCIPLED"), None)
        if not bs:
            continue
        bs.inputs["Base Color"].default_value = color
        bs.inputs["Roughness"].default_value = 0.92 if name != "PipV4_Mat_Head" else 0.90
        if "Specular IOR Level" in bs.inputs:
            bs.inputs["Specular IOR Level"].default_value = 0.28
        if "Sheen Weight" in bs.inputs:
            bs.inputs["Sheen Weight"].default_value = 0.92
        if "Sheen Roughness" in bs.inputs:
            bs.inputs["Sheen Roughness"].default_value = 0.65
    ei = bpy.data.materials.get("PipV4_Mat_EarInner")
    if ei and ei.use_nodes:
        bs = next((n for n in ei.node_tree.nodes if n.type == "BSDF_PRINCIPLED"), None)
        if bs:
            bs.inputs["Roughness"].default_value = 0.80
            if "Sheen Weight" in bs.inputs:
                bs.inputs["Sheen Weight"].default_value = 0.30

    # Backface culling en materiales de mallas cerradas; se dejan a doble cara
    # solo los que tienen geometría abierta/ribbon (boca, bufanda, flecos).
    open_mats = {"PipV4_Mat_Mouth", "PipV4_Mat_ScarfKnit", "PipV4_Mat_ScarfTealYarn"}
    for mat in bpy.data.materials:
        if mat.name.startswith("PipV4_Mat_") and mat.name not in open_mats and not mat.name.endswith("Backdrop") and not mat.name.endswith("Floor"):
            mat.use_backface_culling = True
        elif mat.name in open_mats:
            mat.use_backface_culling = False


# ---------------------------------------------------------------------------
# 4. Limpieza de rig
# ---------------------------------------------------------------------------
def remove_action_fcurves_for_bones(actions, bones):
    tokens = [f'"{b}"' for b in bones]
    removed = 0
    for act in actions:
        for layer in act.layers:
            for strip in layer.strips:
                for cb in strip.channelbags:
                    for fc in list(cb.fcurves):
                        if any(t in fc.data_path for t in tokens):
                            cb.fcurves.remove(fc)
                            removed += 1
    print("V6 ACTION FCURVES REMOVED", removed)


def pass_rig_cleanup(rig):
    remove_action_fcurves_for_bones(list(bpy.data.actions), TWIST_BONES)
    for ob in list(bpy.data.objects):
        if ob.type == "ARMATURE" and ob is not rig:
            print("V6 REMOVE ARMATURE", ob.name)
            arm = ob.data
            bpy.data.objects.remove(ob, do_unlink=True)
            if arm.users == 0:
                bpy.data.armatures.remove(arm)
    bpy.context.view_layer.objects.active = rig
    rig.select_set(True)
    bpy.ops.object.mode_set(mode="EDIT")
    ebs = rig.data.edit_bones
    for name in TWIST_BONES:
        eb = ebs.get(name)
        if eb is not None:
            ebs.remove(eb)
    bpy.ops.object.mode_set(mode="OBJECT")


# ---------------------------------------------------------------------------
# 5. Optimización: fusionar mallas pequeñas equivalentes
# ---------------------------------------------------------------------------
def pass_join_optimizations(rig):
    # Mechones -> una sola malla
    tufts = [bpy.data.objects.get(f"PipV4_CrownTuft{i}") for i in range(4)]
    if all(tufts):
        select_only(tufts, tufts[0])
        bpy.ops.object.join()
        merged = bpy.context.view_layer.objects.active
        merged.name = "PipV4_CrownTufts"
        merged.data.name = "PipV4_CrownTufts_Mesh"
        print("V6 JOIN tufts ->", merged.name, len(merged.data.vertices))
    # Bufanda: loop bajo + extremo + fleco -> una malla con 2 materiales
    scarf_names = ["PipV4_ScarfLoopLow", "PipV4_ScarfEnd", "PipV4_ScarfFringe"]
    scarf = [bpy.data.objects.get(n) for n in scarf_names]
    if all(scarf):
        select_only(scarf, scarf[0])
        bpy.ops.object.join()
        merged = bpy.context.view_layer.objects.active
        merged.name = "PipV4_Scarf"
        merged.data.name = "PipV4_Scarf_Mesh"
        print("V6 JOIN scarf ->", merged.name, len(merged.data.vertices), [s.material.name for s in merged.material_slots])


def main():
    src, dst = parse_args(sys.argv)
    bpy.ops.wm.open_mainfile(filepath=src)
    scene = bpy.context.scene
    scene.render.fps = 30
    scene.render.fps_base = 1.0
    if str(scene.get("pip_anim_version", "")) == "6.0":
        print("V6 ALREADY 6.0: nothing to do")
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

    pass_face_and_proportions(rig)
    mat_outer = bpy.data.materials["PipV4_Mat_EarOuter"]
    mat_inner = bpy.data.materials["PipV4_Mat_EarInner"]
    build_ear(rig, +1, mat_outer, mat_inner)
    build_ear(rig, -1, mat_outer, mat_inner)
    update_ear_bones(rig)
    pass_materials()
    pass_rig_cleanup(rig)
    pass_join_optimizations(rig)

    scene["pip_anim_version"] = "6.0"
    scene["pip_asset_version"] = "pip-v6"
    scene.frame_set(0)
    bpy.context.view_layer.update()
    bpy.ops.wm.save_as_mainfile(filepath=dst)
    print("V6 SAVED", dst)


if __name__ == "__main__":
    main()
