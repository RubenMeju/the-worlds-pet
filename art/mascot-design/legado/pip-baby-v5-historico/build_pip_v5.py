#!/usr/bin/env python3
"""Pip V5 — biblioteca de animación (28 clips) y exportación GLB.

Parte de `pip_baby_v5_base.blend` (torso+4 patas+cola, rig de 52 huesos con
controles IK de autoría, piezas V4 de cara/orejas/antena/bufanda). Autoría con
poses en ejes mundo + orientación de cabeza resuelta por cuaterniones; cada
clave se asienta en el suelo midiendo la malla evaluada.
Salidas: `pip_baby_v5_character.blend`, `pip_baby_v5_rig.glb`.
"""

import bpy
import math
import os
import sys
import json
import numpy as np
from mathutils import Vector, Euler, Quaternion

HERE = os.path.dirname(os.path.abspath(__file__))
V4_DIR = os.path.normpath(os.path.join(HERE, "..", "pip-baby-v4"))
BASE_BLEND = os.path.join(HERE, "pip_baby_v5_base.blend")
OUT_BLEND = os.path.join(HERE, "pip_baby_v5_character.blend")
OUT_GLB = os.path.join(HERE, "pip_baby_v5_rig.glb")
FPS = 30
PREFIX = "PipV5_"
STUDIO = {"PipV4_Backdrop", "PipV4_Stage"}

sys.path.insert(0, V4_DIR)

REST_QUAT = {}
ROOT_AXIS_MAP = []
TWIST_DEFS = {
    "arm_L_twist": ("arm_L_1", 0.5),
    "arm_R_twist": ("arm_R_1", 0.5),
    "leg_L_twist": ("leg_L_1", 0.5),
    "leg_R_twist": ("leg_R_1", 0.5),
}
ANCH = ("root", "hips", "spine_01", "spine_02", "chest")


def recalc_rest(rig):
    REST_QUAT.clear()
    for b in rig.data.bones:
        REST_QUAT[b.name] = b.matrix_local.to_quaternion()
    root_m = rig.data.bones["root"].matrix_local.to_3x3()
    global ROOT_AXIS_MAP
    ROOT_AXIS_MAP = []
    for local_i in range(3):
        axis = Vector((root_m[0][local_i], root_m[1][local_i], root_m[2][local_i]))
        ROOT_AXIS_MAP.append(max(range(3), key=lambda k: abs(axis[k])))


def euler_q(v):
    return Euler((v[0], v[1], v[2]), "XYZ").to_quaternion()


def world_rot_to_local(bone, rx, ry, rz):
    q = Euler((rx, ry, rz), "XYZ").to_quaternion()
    rest = REST_QUAT[bone]
    return rest.inverted() @ q @ rest


def apply_pose(rig, pose):
    for pb in rig.pose.bones:
        pb.rotation_mode = "QUATERNION"
        pb.rotation_quaternion = (1.0, 0.0, 0.0, 0.0)
        pb.location = (0.0, 0.0, 0.0)
        pb.scale = (1.0, 1.0, 1.0)
    for key, val in pose.items():
        if key == "root_loc":
            rig.pose.bones["root"].location = REST_QUAT["root"].inverted() @ Vector(val)
        elif key == "root_scale":
            rig.pose.bones["root"].scale = tuple(val)
        elif key in rig.pose.bones:
            rig.pose.bones[key].rotation_quaternion = world_rot_to_local(key, *val)
    for tw, (src, frac) in TWIST_DEFS.items():
        val = pose.get(src)
        if val is None:
            continue
        q_world = Euler(val, "XYZ").to_quaternion()
        q_half = Quaternion((1.0, 0.0, 0.0, 0.0)).slerp(q_world, frac)
        rest = REST_QUAT[tw]
        rig.pose.bones[tw].rotation_quaternion = rest.inverted() @ q_half @ rest


def P(**kw):
    return dict(kw)


def head_for(pose, target_euler, frac=0.45):
    q = Quaternion((1.0, 0.0, 0.0, 0.0))
    for b in ANCH:
        v = pose.get(b)
        if v:
            q = q @ euler_q(v)
    qn = q.inverted() @ euler_q(target_euler)
    qneck = Quaternion((1.0, 0.0, 0.0, 0.0)).slerp(qn, frac)
    qhead = (q @ qneck).inverted() @ euler_q(target_euler)
    ne = qneck.to_euler("XYZ")
    he = qhead.to_euler("XYZ")
    pose["neck"] = (ne.x, ne.y, ne.z)
    pose["head"] = (he.x, he.y, he.z)
    return pose


def merge(a, b):
    out = {k: (tuple(v) if isinstance(v, (tuple, list)) else v) for k, v in a.items()}
    out.update(
        {k: (tuple(v) if isinstance(v, (tuple, list)) else v) for k, v in b.items()}
    )
    return out


def blend(a, b, t):
    keys = set(a) | set(b)
    out = {}
    for k in keys:
        va = a.get(k)
        vb = b.get(k)
        if k == "root_scale":
            va = va or (1.0, 1.0, 1.0)
            vb = vb or (1.0, 1.0, 1.0)
            out[k] = tuple(va[i] + (vb[i] - va[i]) * t for i in range(3))
        elif k in ("root_loc", "hips_loc"):
            va = va or (0.0, 0.0, 0.0)
            vb = vb or (0.0, 0.0, 0.0)
            out[k] = tuple(va[i] + (vb[i] - va[i]) * t for i in range(3))
        else:
            va = va or (0.0, 0.0, 0.0)
            vb = vb or (0.0, 0.0, 0.0)
            out[k] = tuple(va[i] + (vb[i] - va[i]) * t for i in range(3))
    return out


# ---------------------------------------------------------------------------
# Poses base (se asientan en el suelo al construir cada clave)
# ---------------------------------------------------------------------------
# Sentada natural: grupa en el suelo, lomo ligeramente erguido y las dos
# patas delanteras plantadas (sin patas colgando). Las cuatro patas y la
# grupa quedan en el mismo plano de apoyo.
SIT_RAW = P(
    root=(-0.45, 0.0, 0.0),
    root_loc=(0.0, 0.05, 0.0),
    arm_L_1=(0.50, 0.10, 0.0),
    arm_L_2=(0.15, 0.0, 0.0),
    arm_R_1=(0.50, -0.10, 0.0),
    arm_R_2=(0.15, 0.0, 0.0),
    leg_L_1=(-1.10, 0.22, 0.0),
    leg_L_2=(0.60, 0.0, 0.0),
    foot_L=(-0.80, 0.0, 0.0),
    leg_R_1=(-1.10, -0.22, 0.0),
    leg_R_2=(0.60, 0.0, 0.0),
    foot_R=(-0.80, 0.0, 0.0),
    ear_L_1=(0.0, -0.12, 0.0),
    ear_L_2=(0.0, -0.08, 0.0),
    ear_R_1=(0.0, 0.12, 0.0),
    ear_R_2=(0.0, 0.08, 0.0),
    # Cola ligeramente alzada para que la punta no roce el suelo al sentarse.
    tail_1=(0.28, 0.0, 0.0),
    tail_2=(0.16, 0.0, 0.0),
    tail_3=(0.10, 0.0, 0.0),
)

# Reposo/sueño (Fase 16): cuerpo atravesado en 3/4 y de lado (yaw -1,42,
# cabeza a la izquierda, cuerpo extendido a la derecha), patas delanteras
# recogidas bajo la barbilla, cabeza girada a cámara y apoyada sobre ellas,
# patas traseras abiertas y planas, orejas caídas y orbe arriba-izquierda.
# Todas las partes apoyan: torso 3 mm, delanteras 4 mm, traseras 7 mm.
LIE_RAW = P(
    root=(0.02, 0.0, -1.42),
    root_loc=(0.0, 0.0, 0.0),
    arm_L_1=(-0.90, -0.45, 0.0),
    arm_L_2=(-0.50, 0.0, 0.0),
    hand_L=(0.0, 0.0, 0.0),
    arm_R_1=(-0.90, 0.45, 0.0),
    arm_R_2=(-0.50, 0.0, 0.0),
    hand_R=(0.0, 0.0, 0.0),
    leg_L_1=(0.10, -1.35, 0.0),
    leg_L_2=(-0.55, 0.0, 0.0),
    foot_L=(0.45, 0.0, 0.0),
    leg_R_1=(0.10, 1.35, 0.0),
    leg_R_2=(-0.55, 0.0, 0.0),
    foot_R=(0.45, 0.0, 0.0),
    ear_L_1=(0.0, 0.65, 0.0),
    ear_L_2=(0.0, 0.75, 0.0),
    ear_R_1=(0.0, -0.75, 0.0),
    ear_R_2=(0.0, -0.90, 0.0),
    antenna_1=(0.0, -0.40, 0.0),
    antenna_2=(0.0, -0.40, 0.0),
    antenna_3=(0.0, -0.25, 0.0),
    scarf_1=(1.10, 0.0, 0.0),
    scarf_2=(0.10, 0.0, 0.0),
    scarf_3=(0.05, 0.0, 0.0),
    tail_1=(0.0, 0.0, 0.10),
    tail_2=(0.0, 0.0, 0.10),
    tail_3=(0.0, 0.0, 0.10),
)
# Objetivo de orientación de cabeza en reposo: cara a cámara (eje -Y) y
# corona inclinada 42° a la izquierda de pantalla (Ry puro) para descansar
# la mejilla sobre las patas delanteras.
LIE_HEAD = (0.0, -0.74, 0.0)
STAND_RAW = P()


def main():
    bpy.ops.wm.open_mainfile(filepath=BASE_BLEND)
    scene = bpy.context.scene
    scene.render.fps = FPS
    rig = bpy.data.objects["PipV5_Rig"]
    recalc_rest(rig)
    for tr in rig.animation_data.nla_tracks if rig.animation_data else []:
        tr.mute = True
    for act in list(bpy.data.actions):
        bpy.data.actions.remove(act)

    meshes = [
        ob
        for ob in bpy.data.objects
        if ob.type == "MESH"
        and ob.name not in STUDIO
        and (ob.name.startswith(PREFIX) or ob.name.startswith("PipV4_"))
    ]

    # --- Regiones de apoyo: qué vértices pueden tocar el suelo ------------
    # El contacto se mide sobre las suelas/dedos y la panza/grupa, nunca
    # sobre la cola, la bufanda o la cabeza. Así la cola no puede "sostener"
    # al personaje dejando las patas flotando.
    def dominant_groups(ob):
        names = [vg.name for vg in ob.vertex_groups]
        out = [""] * len(ob.data.vertices)
        for v in ob.data.vertices:
            best = ""
            bw = -1.0
            for vg in v.groups:
                if vg.weight > bw:
                    bw = vg.weight
                    best = names[vg.group]
            out[v.index] = best
        return out

    dom = {ob.name: dominant_groups(ob) for ob in meshes}

    def subset(ob_names, bones):
        out = []
        for nm in ob_names:
            ob = bpy.data.objects[nm]
            idx = np.array(
                [i for i, b in enumerate(dom[nm]) if b in bones], dtype=np.int32
            )
            if len(idx):
                out.append((ob, idx))
        return out

    support = {
        "front_L": subset(
            ["PipV5_FrontLeg_L"], {"hand_L", "finger_L", "finger_L_in", "finger_L_out"}
        ),
        "front_R": subset(
            ["PipV5_FrontLeg_R"], {"hand_R", "finger_R", "finger_R_in", "finger_R_out"}
        ),
        "hind_L": subset(
            ["PipV5_HindLeg_L"], {"foot_L", "toe_L", "toe_L_in", "toe_L_out"}
        ),
        "hind_R": subset(
            ["PipV5_HindLeg_R"], {"foot_R", "toe_R", "toe_R_in", "toe_R_out"}
        ),
        "haunch_L": subset(["PipV5_HindLeg_L"], {"leg_L_1", "leg_L_2", "foot_L"}),
        "haunch_R": subset(["PipV5_HindLeg_R"], {"leg_R_1", "leg_R_2", "foot_R"}),
        "torso": subset(["PipV5_Torso"], {"hips", "spine_01", "spine_02", "chest"}),
        "tail": subset(
            ["PipV5_Tail"], {"tail_1", "tail_2", "tail_3", "tail_4", "tail_5"}
        ),
    }
    support["paws"] = (
        support["front_L"] + support["front_R"] + support["hind_L"] + support["hind_R"]
    )
    support["sit"] = (
        support["paws"] + support["haunch_L"] + support["haunch_R"] + support["torso"]
    )
    support["lie"] = support["sit"]

    def min_z_groups(groups):
        dg = bpy.context.evaluated_depsgraph_get()
        dg.update()
        lo = 1e9
        for ob, idx in groups:
            ev = ob.evaluated_get(dg)
            me = ev.to_mesh()
            n = len(me.vertices)
            arr = np.empty(n * 3, dtype=np.float32)
            me.vertices.foreach_get("co", arr)
            arr = arr.reshape(-1, 3)
            mw = np.array(ev.matrix_world)
            z = arr[idx] @ mw[2, :3] + mw[2, 3]
            if len(z):
                lo = min(lo, float(z.min()))
            ev.to_mesh_clear()
        return lo

    def g(pose, support_keys=("paws",), margin=0.003):
        p = dict(pose)
        rl = list(p.get("root_loc", (0.0, 0.0, 0.0)))
        p["root_loc"] = (rl[0], rl[1], 0.0)
        apply_pose(rig, p)
        bpy.context.view_layer.update()
        groups = []
        for key in support_keys:
            groups += support[key]
        lo = min_z_groups(groups)
        p["root_loc"] = (rl[0], rl[1], margin - lo)
        return p

    def with_head(base, target, frac=0.45, **over):
        p = merge(base, over)
        head_for(p, target, frac)
        return p

    SIT = g(with_head(SIT_RAW, (0.0, 0.0, 0.0)), ("sit",))
    LIE = g(with_head(LIE_RAW, LIE_HEAD, 0.55), ("lie",))
    STAND = g(with_head(STAND_RAW, (0.0, 0.0, 0.0)), ("paws",))
    SIT_SUPPORT = ("sit",)
    LIE_SUPPORT = ("lie",)
    PAW_SUPPORT = ("paws",)

    def sit(target=(0.0, 0.0, 0.0), **over):
        return g(with_head(merge(SIT, over), target), SIT_SUPPORT)

    def stand(target=(0.0, 0.0, 0.0), **over):
        return g(with_head(merge(STAND, over), target), PAW_SUPPORT)

    def lie(target=LIE_HEAD, **over):
        return g(with_head(merge(LIE, over), target, 0.55), LIE_SUPPORT)

    def between(a, b, t, target=None, support_keys=LIE_SUPPORT, frac=0.45):
        p = blend(a, b, t)
        if target is not None:
            head_for(p, target, frac)
        return g(p, support_keys)

    def reverse_keys(keys, duration):
        return [(duration - t, pose) for t, pose in reversed(keys)]

    # -----------------------------------------------------------------------
    # Clips
    # -----------------------------------------------------------------------
    clips = {}

    # --- Reposo de pie (base cuadrúpeda relajada, la que se ve natural) -----
    # idle_breath (4s loop): respiración relajada sobre las cuatro patas
    idle_keys = []
    for t, ph, sc, ear, tail in (
        (0.0, 0.0, 0.0, 0.0, 0.0),
        (1.0, 1.0, 1.0, 0.5, 0.6),
        (2.0, 0.0, 0.0, 0.0, 0.0),
        (3.0, -1.0, 0.0, -0.5, -0.6),
        (4.0, 0.0, 0.0, 0.0, 0.0),
    ):
        idle_keys.append(
            (
                t,
                stand(
                    (0.012 * ph, 0.0, 0.015 * ph),
                    root_scale=(
                        1.0 + 0.004 * sc,
                        1.0 + 0.004 * sc,
                        1.0 + 0.010 * sc,
                    ),
                    spine_01=(0.010 * ph, 0.0, 0.0),
                    spine_02=(0.008 * ph, 0.0, 0.0),
                    chest=(0.008 * ph, 0.0, 0.0),
                    ear_L_1=(0.0, -0.06 + 0.03 * ear, 0.0),
                    ear_L_2=(0.0, -0.03, 0.0),
                    ear_R_1=(0.0, 0.06 - 0.03 * ear, 0.0),
                    ear_R_2=(0.0, 0.03, 0.0),
                    antenna_1=(0.0, 0.02 * ph, 0.0),
                    antenna_2=(0.0, 0.04 * ph, 0.0),
                    tail_1=(0.0, 0.0, 0.05 * tail),
                    tail_2=(0.0, 0.0, 0.08 * tail),
                    tail_3=(0.0, 0.0, 0.10 * tail),
                ),
            )
        )
    clips["idle_breath"] = (dict(loop=True), idle_keys)

    # idle_bored (4.2s loop): somnolienta de pie, orejas caídas
    bored = []
    for t, ph in ((0.0, 0.0), (1.05, 1.0), (2.1, 0.0), (3.15, -1.0), (4.2, 0.0)):
        bored.append(
            (
                t,
                stand(
                    (0.16 + 0.012 * ph, 0.03, 0.03),
                    spine_01=(0.025 + 0.008 * ph, 0.02, 0.0),
                    spine_02=(0.020 + 0.006 * ph, 0.02, 0.0),
                    chest=(0.015, 0.015, 0.0),
                    ear_L_1=(0.0, -0.28, 0.0),
                    ear_L_2=(0.0, -0.18, 0.0),
                    ear_R_1=(0.0, 0.28, 0.0),
                    ear_R_2=(0.0, 0.18, 0.0),
                    antenna_1=(0.0, -0.06, 0.0),
                    antenna_2=(0.0, -0.10, 0.0),
                    tail_1=(0.0, 0.0, 0.04 + 0.03 * ph),
                    tail_2=(0.0, 0.0, 0.06),
                ),
            )
        )
    clips["idle_bored"] = (dict(loop=True), bored)

    # idle_look (3.0s): mira a un lado y vuelve, de pie
    clips["idle_look"] = (
        dict(loop=False),
        [
            (0.0, STAND),
            (
                0.65,
                stand(
                    (0.0, 0.04, 0.40),
                    ear_L_1=(0.0, 0.06, 0.0),
                    ear_R_1=(0.0, -0.10, 0.0),
                    spine_02=(0.0, 0.03, 0.05),
                    chest=(0.0, 0.02, 0.04),
                    tail_1=(0.0, 0.0, 0.08),
                ),
            ),
            (
                1.9,
                stand(
                    (0.0, 0.04, 0.38),
                    ear_L_1=(0.0, 0.06, 0.0),
                    ear_R_1=(0.0, -0.10, 0.0),
                    spine_02=(0.0, 0.03, 0.05),
                    chest=(0.0, 0.02, 0.04),
                    tail_1=(0.0, 0.0, 0.06),
                ),
            ),
            (2.55, stand((-0.02, 0.0, 0.05))),
            (3.0, STAND),
        ],
    )

    # idle_shift (3.6s): cambia el peso y ladea el cuerpo
    clips["idle_shift"] = (
        dict(loop=False),
        [
            (0.0, STAND),
            (
                0.8,
                stand(
                    (0.02, -0.05, 0.08),
                    spine_01=(0.02, 0.07, 0.0),
                    spine_02=(0.02, 0.06, 0.0),
                    chest=(0.01, 0.03, 0.0),
                    ear_L_1=(0.0, -0.04, 0.0),
                    ear_R_1=(0.0, 0.04, 0.0),
                    tail_1=(0.0, 0.0, 0.06),
                ),
            ),
            (
                2.0,
                stand(
                    (0.02, 0.05, -0.08),
                    spine_01=(0.02, -0.07, 0.0),
                    spine_02=(0.02, -0.06, 0.0),
                    chest=(0.01, -0.03, 0.0),
                    ear_L_1=(0.0, 0.04, 0.0),
                    ear_R_1=(0.0, -0.04, 0.0),
                    tail_1=(0.0, 0.0, -0.06),
                ),
            ),
            (3.0, stand((0.01, 0.01, -0.02))),
            (3.6, STAND),
        ],
    )

    # idle_yawn (2.4s): bosteza y se estira de pie
    clips["idle_yawn"] = (
        dict(loop=False),
        [
            (0.0, STAND),
            (
                0.5,
                stand(
                    (0.05, 0.0, 0.0),
                    spine_01=(0.03, 0.0, 0.0),
                    chest=(0.02, 0.0, 0.0),
                    ear_L_1=(0.0, -0.18, 0.0),
                    ear_R_1=(0.0, 0.18, 0.0),
                ),
            ),
            (
                1.1,
                stand(
                    (-0.24, 0.03, 0.0),
                    root_scale=(0.99, 1.0, 1.02),
                    spine_01=(-0.05, 0.0, 0.0),
                    spine_02=(-0.04, 0.0, 0.0),
                    chest=(-0.04, 0.0, 0.0),
                    ear_L_1=(0.0, 0.05, 0.0),
                    ear_R_1=(0.0, -0.05, 0.0),
                    antenna_1=(0.0, 0.12, 0.0),
                    antenna_2=(0.0, 0.16, 0.0),
                    tail_1=(0.0, 0.0, 0.05),
                ),
            ),
            (
                1.7,
                stand(
                    (-0.10, 0.01, 0.0),
                    spine_01=(-0.02, 0.0, 0.0),
                    ear_L_1=(0.0, -0.04, 0.0),
                    ear_R_1=(0.0, 0.04, 0.0),
                ),
            ),
            (2.4, STAND),
        ],
    )

    # idle_stretch (2.8s): arquea el lomo y echa el pecho atrás
    clips["idle_stretch"] = (
        dict(loop=False),
        [
            (0.0, STAND),
            (
                0.6,
                stand(
                    (0.04, 0.0, 0.0),
                    spine_01=(0.03, 0.0, 0.0),
                    chest=(0.02, 0.0, 0.0),
                ),
            ),
            (
                1.25,
                stand(
                    (-0.18, 0.03, 0.0),
                    root_scale=(0.985, 0.995, 1.02),
                    spine_01=(-0.07, 0.0, 0.0),
                    spine_02=(-0.05, 0.0, 0.0),
                    chest=(-0.05, 0.0, 0.0),
                    ear_L_1=(0.0, 0.04, 0.0),
                    ear_R_1=(0.0, -0.04, 0.0),
                    arm_L_1=(-0.10, 0.02, 0.0),
                    arm_R_1=(-0.10, -0.02, 0.0),
                    antenna_1=(0.0, 0.10, 0.0),
                    antenna_2=(0.0, 0.14, 0.0),
                    tail_1=(0.0, 0.0, 0.06),
                    tail_2=(0.0, 0.0, 0.09),
                ),
            ),
            (
                1.85,
                stand(
                    (-0.08, 0.02, 0.0),
                    spine_01=(-0.02, 0.0, 0.0),
                    ear_L_1=(0.0, -0.06, 0.0),
                    ear_R_1=(0.0, 0.06, 0.0),
                ),
            ),
            (2.4, stand((0.02, 0.0, 0.0))),
            (2.8, STAND),
        ],
    )

    # greet_wave (2.4s): saluda levantando una patita delantera
    def wave(ang):
        return stand(
            (0.02, -0.03, 0.06),
            arm_R_1=(-1.15, -0.28 + ang, 0.0),
            arm_R_2=(-0.70 - 0.30 * ang, 0.0, 0.0),
            hand_R=(-0.20, 0.0, 0.0),
            spine_02=(0.0, 0.03, 0.03),
            ear_L_1=(0.0, 0.05, 0.0),
            ear_R_1=(0.0, -0.05, 0.0),
            tail_1=(0.0, 0.0, 0.08),
            tail_2=(0.0, 0.0, 0.12),
        )

    clips["greet_wave"] = (
        dict(loop=False),
        [
            (0.0, STAND),
            (0.35, wave(0.0)),
            (0.75, wave(0.25)),
            (1.15, wave(-0.20)),
            (1.55, wave(0.22)),
            (1.95, wave(-0.10)),
            (2.4, STAND),
        ],
    )

    # happy_bounce (1.6s): saltito alegre a cuatro patas con squash & stretch
    def stand_hop(t_pose, target, hop, sc, ear=0.0, tail=0.0):
        p = with_head(
            merge(
                STAND,
                dict(
                    root_scale=sc,
                    spine_01=(0.02, 0.0, 0.0),
                    spine_02=(0.02, 0.0, 0.0),
                    chest=(0.02, 0.0, 0.0),
                    ear_L_1=(0.0, -0.10 * ear, 0.0),
                    ear_R_1=(0.0, 0.10 * ear, 0.0),
                    tail_1=(0.0, 0.0, 0.08 * tail),
                    tail_2=(0.0, 0.0, 0.12 * tail),
                    tail_3=(0.0, 0.0, 0.14 * tail),
                    antenna_1=(0.0, 0.05 * tail, 0.0),
                    antenna_2=(0.0, 0.08 * tail, 0.0),
                ),
            ),
            target,
        )
        p = g(p, PAW_SUPPORT)
        rl = list(p["root_loc"])
        rl[2] += hop
        p["root_loc"] = tuple(rl)
        return p

    clips["happy_bounce"] = (
        dict(loop=False, airborne=True),
        [
            (0.0, STAND),
            (0.25, stand_hop(0, (0.02, 0.0, 0.0), 0.0, (1.03, 1.0, 0.96), -0.6, 0.4)),
            (0.65, stand_hop(0, (-0.04, 0.0, 0.0), 0.16, (0.97, 1.0, 1.05), 1.0, 1.0)),
            (1.05, stand_hop(0, (0.0, 0.0, 0.0), 0.02, (1.04, 1.0, 0.94), -0.5, -0.4)),
            (1.35, stand_hop(0, (0.02, 0.0, 0.0), 0.04, (1.0, 1.0, 1.0), 0.2, 0.2)),
            (1.6, STAND),
        ],
    )

    # learn_eureka (2.4s): salto de descubrimiento (se conserva, funciona bien)
    clips["learn_eureka"] = (
        dict(loop=False, airborne=True),
        [
            (0.0, STAND),
            (0.3, stand_hop(0, (0.06, 0.0, 0.0), 0.0, (1.04, 1.02, 0.94), -0.8, 0.2)),
            (0.8, stand_hop(0, (-0.12, 0.02, 0.0), 0.24, (0.96, 1.0, 1.06), 1.0, 1.0)),
            (1.25, stand_hop(0, (-0.14, 0.0, 0.0), 0.28, (0.97, 1.0, 1.05), 0.8, 0.8)),
            (
                1.75,
                stand_hop(0, (-0.03, 0.0, 0.0), 0.03, (1.03, 1.0, 0.96), -0.3, -0.2),
            ),
            (2.1, stand_hop(0, (0.02, 0.0, 0.0), 0.0, (1.0, 1.0, 1.0), 0.1, 0.1)),
            (2.4, STAND),
        ],
    )

    # curious_tilt (2.2s): ladea la cabeza con curiosidad, de pie
    clips["curious_tilt"] = (
        dict(loop=False),
        [
            (0.0, STAND),
            (
                0.45,
                stand(
                    (0.02, -0.30, 0.10),
                    spine_01=(0.01, -0.03, 0.0),
                    spine_02=(0.02, -0.05, 0.0),
                    ear_L_1=(0.0, 0.08, 0.0),
                    ear_R_1=(0.0, -0.02, 0.0),
                    antenna_1=(0.0, -0.05, 0.0),
                    tail_1=(0.0, 0.0, 0.06),
                ),
            ),
            (
                1.5,
                stand(
                    (0.02, -0.32, 0.12),
                    spine_01=(0.01, -0.03, 0.0),
                    spine_02=(0.02, -0.05, 0.0),
                    ear_L_1=(0.0, 0.10, 0.0),
                    ear_R_1=(0.0, -0.02, 0.0),
                    antenna_1=(0.0, -0.05, 0.0),
                    tail_1=(0.0, 0.0, 0.07),
                ),
            ),
            (1.9, stand((0.0, -0.05, 0.02))),
            (2.2, STAND),
        ],
    )

    # confused_hmm (2.4s): sacudida de cabeza y encogimiento
    clips["confused_hmm"] = (
        dict(loop=False),
        [
            (0.0, STAND),
            (
                0.35,
                stand(
                    (0.04, 0.10, 0.24),
                    spine_02=(0.02, 0.03, 0.04),
                    ear_L_1=(0.0, -0.22, 0.0),
                    ear_R_1=(0.0, 0.22, 0.0),
                    tail_1=(0.0, 0.0, 0.03),
                ),
            ),
            (
                0.9,
                stand(
                    (0.05, -0.10, -0.22),
                    spine_02=(0.02, -0.03, -0.04),
                    ear_L_1=(0.0, -0.25, 0.0),
                    ear_R_1=(0.0, 0.25, 0.0),
                    tail_1=(0.0, 0.0, -0.03),
                ),
            ),
            (
                1.45,
                stand(
                    (0.06, 0.08, 0.16),
                    ear_L_1=(0.0, -0.20, 0.0),
                    ear_R_1=(0.0, 0.20, 0.0),
                ),
            ),
            (1.95, stand((0.04, 0.0, 0.0), root_scale=(1.0, 1.01, 0.985))),
            (2.4, STAND),
        ],
    )

    # think_paw (2.8s loop): piensa de pie con la cabeza ladeada y arriba,
    # sin levantar ninguna pata (se conserva el nombre del clip por contrato)
    think_base = stand(
        (-0.10, -0.20, 0.14),
        spine_02=(0.02, -0.03, 0.0),
        ear_L_1=(0.0, 0.03, 0.0),
        ear_R_1=(0.0, -0.03, 0.0),
        antenna_1=(0.0, 0.02, 0.0),
        tail_1=(0.0, 0.0, 0.05),
    )
    clips["think_paw"] = (
        dict(loop=True),
        [
            (0.0, think_base),
            (
                0.95,
                stand(
                    (-0.08, -0.24, 0.10),
                    spine_02=(0.03, -0.03, 0.0),
                    ear_L_1=(0.0, 0.01, 0.0),
                    ear_R_1=(0.0, -0.01, 0.0),
                    antenna_1=(0.0, 0.03, 0.0),
                    tail_1=(0.0, 0.0, 0.03),
                ),
            ),
            (1.9, think_base),
            (
                2.35,
                stand(
                    (-0.12, -0.18, 0.16),
                    spine_02=(0.02, -0.03, 0.0),
                    ear_L_1=(0.0, 0.04, 0.0),
                    ear_R_1=(0.0, -0.04, 0.0),
                    antenna_1=(0.0, 0.01, 0.0),
                    tail_1=(0.0, 0.0, 0.07),
                ),
            ),
            (2.8, think_base),
        ],
    )

    # speaking_base (2.8s loop): balanceo suave y gesto con la cabeza
    speaking_keys = []
    for t, ph in ((0.0, 0.0), (0.7, 1.0), (1.4, 0.0), (2.1, -1.0), (2.8, 0.0)):
        speaking_keys.append(
            (
                t,
                stand(
                    (0.02 * ph, 0.02 * ph, 0.06 * ph),
                    spine_02=(0.01 * ph, 0.0, 0.02 * ph),
                    chest=(0.01 * ph, 0.0, 0.015 * ph),
                    ear_L_1=(0.0, -0.06 + 0.03 * ph, 0.0),
                    ear_R_1=(0.0, 0.06 - 0.03 * ph, 0.0),
                    antenna_1=(0.0, 0.04 * ph, 0.0),
                    antenna_2=(0.0, 0.06 * ph, 0.0),
                    tail_1=(0.0, 0.0, 0.04 * ph),
                    tail_2=(0.0, 0.0, 0.06 * ph),
                ),
            )
        )
    clips["speaking_base"] = (dict(loop=True), speaking_keys)

    # listening_base (2.8s loop): alerta de pie, orejas tiesas y peso adelante
    listening_keys = []
    for t, ph in ((0.0, 0.0), (0.7, 1.0), (1.4, 0.0), (2.1, 1.0), (2.8, 0.0)):
        listening_keys.append(
            (
                t,
                stand(
                    (-0.04, 0.05 + 0.03 * ph, 0.05 + 0.04 * ph),
                    spine_01=(-0.015, 0.0, 0.0),
                    spine_02=(-0.010, 0.0, 0.0),
                    chest=(-0.010, 0.0, 0.0),
                    ear_L_1=(0.0, 0.10 + 0.05 * ph, 0.0),
                    ear_L_2=(0.0, 0.06, 0.0),
                    ear_R_1=(0.0, -0.10 - 0.05 * ph, 0.0),
                    ear_R_2=(0.0, -0.06, 0.0),
                    antenna_1=(0.0, -0.03 * ph, 0.0),
                    tail_1=(0.0, 0.0, 0.03 * ph),
                ),
            )
        )
    clips["listening_base"] = (dict(loop=True), listening_keys)

    # error_deflate (2.4s hold): se desinfla y cabizbaja de pie
    def error_pose(k):
        return stand(
            (0.28 * k, 0.03, 0.02),
            root_scale=(1.0 + 0.02 * k, 1.0 + 0.02 * k, 1.0 - 0.10 * k),
            spine_01=(0.07 * k, 0.0, 0.0),
            spine_02=(0.07 * k, 0.0, 0.0),
            chest=(0.05 * k, 0.0, 0.0),
            ear_L_1=(0.0, -0.10 - 0.26 * k, 0.0),
            ear_L_2=(0.0, -0.06 - 0.16 * k, 0.0),
            ear_R_1=(0.0, 0.10 + 0.26 * k, 0.0),
            ear_R_2=(0.0, 0.06 + 0.16 * k, 0.0),
            antenna_1=(0.0, -0.10 * k, 0.0),
            antenna_2=(0.0, -0.16 * k, 0.0),
            tail_1=(0.0, -0.04 * k, 0.0),
            tail_2=(0.0, -0.07 * k, 0.0),
        )

    clips["error_deflate"] = (
        dict(loop=False),
        [
            (0.0, STAND),
            (0.35, error_pose(0.25)),
            (0.85, error_pose(1.0)),
            (1.45, error_pose(0.9)),
            (2.4, error_pose(0.95)),
        ],
    )

    # sleep_enter (2.8s hold): de pie -> gira y se echa de lado, cabeza a las patas
    clips["sleep_enter"] = (
        dict(loop=False),
        [
            (0.0, STAND),
            (
                0.35,
                stand(
                    (0.03, -0.16, -0.05),
                    root_scale=(1.0, 1.0, 0.97),
                    ear_L_1=(0.0, -0.10, 0.0),
                    ear_R_1=(0.0, 0.10, 0.0),
                ),
            ),
            (0.85, between(STAND, LIE, 0.35, (0.02, -0.36, -0.08), frac=0.55)),
            (1.45, between(STAND, LIE, 0.72, (0.01, -0.62, -0.02), frac=0.55)),
            (2.05, between(STAND, LIE, 0.94, (0.0, -0.72, 0.0), frac=0.55)),
            (2.45, lie((0.0, -0.74, 0.0))),
            (2.80, LIE),
        ],
    )

    # sleep_loop (5.2s loop): duerme de lado con la cabeza sobre las patas y respira
    sleep_loop_keys = []
    for t, br, sink, sway, ear in (
        (0.0, 0.0, 0.0, 0.0, 0.0),
        (0.65, 0.45, -0.15, 0.3, 0.3),
        (1.30, 1.0, -0.35, 0.6, 0.6),
        (2.60, 0.0, 0.20, 0.0, 0.0),
        (3.20, 0.35, -0.10, -0.3, -0.3),
        (3.85, 0.9, -0.30, -0.6, -0.5),
        (4.60, 0.2, 0.12, -0.1, -0.1),
        (5.20, 0.0, 0.0, 0.0, 0.0),
    ):
        sleep_loop_keys.append(
            (
                t,
                lie(
                    (0.0 + 0.015 * sink, -0.74, 0.02 * sway),
                    spine_01=(0.012 * br, 0.0, 0.0),
                    spine_02=(0.010 * br, 0.0, 0.0),
                    chest=(0.008 * br, 0.0, 0.0),
                    ear_L_2=(0.0, 0.75 + 0.05 * ear, 0.0),
                    ear_R_2=(0.0, -0.90 - 0.05 * ear, 0.0),
                    antenna_1=(0.0, -0.40 + 0.03 * sway, 0.0),
                    antenna_2=(0.0, -0.40 + 0.05 * sway, 0.0),
                    tail_1=(0.0, 0.0, 0.10 + 0.04 * sway),
                    tail_2=(0.0, 0.0, 0.10 + 0.06 * sway),
                ),
            )
        )
    clips["sleep_loop"] = (dict(loop=True), sleep_loop_keys)

    # wake_stretch (2.7s): despierta, se incorpora y estira de pie
    wake_keys = [
        (0.0, LIE),
        (
            0.45,
            lie(
                (0.02, -0.66, 0.0),
                spine_01=(-0.04, 0.0, 0.0),
                ear_L_1=(0.0, 0.10, 0.0),
                ear_R_1=(0.0, -0.10, 0.0),
            ),
        ),
        (0.95, between(LIE, STAND, 0.45, (0.01, -0.36, -0.04), frac=0.55)),
        (
            1.45,
            stand(
                (-0.04, -0.10, 0.0),
                spine_01=(-0.05, 0.0, 0.0),
                spine_02=(-0.04, 0.0, 0.0),
                chest=(-0.03, 0.0, 0.0),
                ear_L_1=(0.0, 0.05, 0.0),
                ear_R_1=(0.0, -0.05, 0.0),
            ),
        ),
        (
            1.95,
            stand(
                (-0.06, -0.04, 0.0),
                root_scale=(0.98, 0.99, 1.035),
                spine_01=(-0.06, 0.0, 0.0),
                spine_02=(-0.05, 0.0, 0.0),
                chest=(-0.04, 0.0, 0.0),
                ear_L_1=(0.0, 0.08, 0.0),
                ear_R_1=(0.0, -0.08, 0.0),
                tail_1=(0.0, 0.05, 0.08),
            ),
        ),
        (2.30, stand((-0.02, 0.0, 0.0), root_scale=(1.01, 1.0, 0.99))),
        (2.70, STAND),
    ]
    clips["wake_stretch"] = (dict(loop=False), wake_keys)

    # eat_chew (1.6s loop): mordiscos de pie con la cabeza baja
    eat_keys = []
    for t, chew in (
        (0.0, 0.0),
        (0.25, 1.0),
        (0.5, 0.0),
        (0.75, 1.0),
        (1.0, 0.0),
        (1.25, 1.0),
        (1.6, 0.0),
    ):
        eat_keys.append(
            (
                t,
                stand(
                    (0.26 + 0.05 * chew, 0.02, 0.06 * chew),
                    spine_01=(0.03 + 0.015 * chew, 0.0, 0.0),
                    spine_02=(0.02 + 0.012 * chew, 0.0, 0.0),
                    chest=(0.015 + 0.010 * chew, 0.0, 0.0),
                    ear_L_1=(0.0, -0.06 + 0.04 * chew, 0.0),
                    ear_R_1=(0.0, 0.06 - 0.04 * chew, 0.0),
                    tail_1=(0.0, 0.0, 0.05 * chew),
                ),
            )
        )
    clips["eat_chew"] = (dict(loop=True), eat_keys)

    # play_jump (2.2s loop): saltos juguetones a cuatro patas
    def play_hop(hop, target, sc, front=0.0, tail=0.0):
        p = with_head(
            merge(
                STAND,
                dict(
                    root_scale=sc,
                    arm_L_1=(-0.25 * front, 0.14, 0.0),
                    arm_L_2=(-0.55 * front, 0.0, 0.0),
                    arm_R_1=(-0.25 * front, -0.14, 0.0),
                    arm_R_2=(-0.55 * front, 0.0, 0.0),
                    leg_L_1=(0.30 * front, 0.08, 0.0),
                    leg_R_1=(0.30 * front, -0.08, 0.0),
                    ear_L_1=(0.0, 0.15 * front, 0.0),
                    ear_R_1=(0.0, -0.15 * front, 0.0),
                    tail_1=(0.0, 0.0, 0.10 * tail),
                    tail_2=(0.0, 0.0, 0.14 * tail),
                    tail_3=(0.0, 0.0, 0.16 * tail),
                    antenna_1=(0.0, 0.06 * front, 0.0),
                    antenna_2=(0.0, 0.10 * front, 0.0),
                ),
            ),
            target,
        )
        p = g(p, PAW_SUPPORT)
        rl = list(p["root_loc"])
        rl[2] += hop
        p["root_loc"] = tuple(rl)
        return p

    clips["play_jump"] = (
        dict(loop=True, airborne=True),
        [
            (0.0, play_hop(0.0, (-0.06, 0.0, 0.0), (1.05, 1.02, 0.93), 0.9, 0.6)),
            (0.45, play_hop(0.14, (-0.10, 0.02, 0.0), (0.96, 1.0, 1.06), 1.0, 1.0)),
            (0.95, play_hop(0.02, (0.0, 0.0, 0.0), (1.04, 1.01, 0.95), 0.2, -0.5)),
            (1.45, play_hop(0.17, (-0.08, -0.02, 0.0), (0.96, 1.0, 1.06), 1.0, 0.9)),
            (1.90, play_hop(0.02, (0.02, 0.0, 0.0), (1.03, 1.0, 0.96), 0.3, -0.3)),
            (2.2, play_hop(0.0, (-0.06, 0.0, 0.0), (1.05, 1.02, 0.93), 0.9, 0.6)),
        ],
    )

    # affection_nuzzle (2.8s loop): mimos de pie, cabeza ladeada y cola contenta
    nuzzle_keys = []
    for t, ph in ((0.0, 0.0), (0.7, 1.0), (1.4, 0.0), (2.1, -1.0), (2.8, 0.0)):
        nuzzle_keys.append(
            (
                t,
                stand(
                    (0.04, 0.10 * ph, 0.12 * ph),
                    spine_01=(0.02, 0.04 * ph, 0.0),
                    spine_02=(0.02, 0.03 * ph, 0.02 * ph),
                    ear_L_1=(0.0, -0.10 + 0.04 * ph, 0.0),
                    ear_R_1=(0.0, 0.10 - 0.04 * ph, 0.0),
                    antenna_1=(0.0, -0.04, 0.03 * ph),
                    antenna_2=(0.0, -0.06, 0.05 * ph),
                    tail_1=(0.0, 0.0, 0.10 * ph),
                    tail_2=(0.0, 0.0, 0.15 * ph),
                    tail_3=(0.0, 0.0, 0.18 * ph),
                ),
            )
        )
    clips["affection_nuzzle"] = (dict(loop=True), nuzzle_keys)

    # stand_idle (3.2s loop): reposo a cuatro patas
    stand_keys = []
    for t, ph in ((0.0, 0.0), (0.8, 1.0), (1.6, 0.0), (2.4, -1.0), (3.2, 0.0)):
        stand_keys.append(
            (
                t,
                stand(
                    (0.02 * ph, 0.02 * ph, 0.04 * ph),
                    root_scale=(
                        1.0 + 0.004 * abs(ph),
                        1.0 + 0.004 * abs(ph),
                        1.0 + 0.008 * abs(ph),
                    ),
                    spine_02=(0.01 * ph, 0.0, 0.0),
                    chest=(0.01 * ph, 0.0, 0.0),
                    ear_L_1=(0.0, 0.05 * ph, 0.0),
                    ear_R_1=(0.0, -0.05 * ph, 0.0),
                    antenna_1=(0.0, 0.03 * ph, 0.0),
                    antenna_2=(0.0, 0.05 * ph, 0.0),
                    tail_1=(0.0, 0.0, 0.06 * ph),
                    tail_2=(0.0, 0.0, 0.10 * ph),
                ),
            )
        )
    clips["stand_idle"] = (dict(loop=True), stand_keys)

    # sit_idle (4.2s loop): sentada natural respirando y mirando alrededor
    sit_keys = []
    for t, ph, sc, ear, tail in (
        (0.0, 0.0, 0.0, 0.0, 0.0),
        (1.05, 1.0, 1.0, 0.5, 0.5),
        (2.1, 0.0, 0.0, 0.0, 0.0),
        (3.15, -1.0, 0.0, -0.5, -0.5),
        (4.2, 0.0, 0.0, 0.0, 0.0),
    ):
        sit_keys.append(
            (
                t,
                sit(
                    (0.02 * ph, 0.0, 0.10 * ph),
                    root_scale=(
                        1.0 + 0.004 * sc,
                        1.0 + 0.004 * sc,
                        1.0 + 0.009 * sc,
                    ),
                    spine_01=(0.010 * ph, 0.0, 0.0),
                    spine_02=(0.008 * ph, 0.0, 0.0),
                    chest=(0.006 * ph, 0.0, 0.0),
                    ear_L_1=(0.0, -0.12 + 0.03 * ear, 0.0),
                    ear_L_2=(0.0, -0.08, 0.0),
                    ear_R_1=(0.0, 0.12 - 0.03 * ear, 0.0),
                    ear_R_2=(0.0, 0.08, 0.0),
                    antenna_1=(0.0, 0.02 * ph, 0.0),
                    antenna_2=(0.0, 0.04 * ph, 0.0),
                    tail_1=(0.28, 0.0, 0.05 * tail),
                    tail_2=(0.16, 0.0, 0.08 * tail),
                    tail_3=(0.10, 0.0, 0.10 * tail),
                ),
            )
        )
    clips["sit_idle"] = (dict(loop=True), sit_keys)

    # idle_sniff (2.2s): olfatea el suelo de pie
    def sniff(head_rx, jig, ear=0.0):
        return stand(
            (head_rx, 0.02 * jig, 0.05 * jig),
            spine_01=(0.04 + 0.010 * jig, 0.0, 0.0),
            spine_02=(0.03 + 0.010 * jig, 0.0, 0.0),
            chest=(0.02 + 0.008 * jig, 0.0, 0.0),
            ear_L_1=(0.0, 0.08 * ear, 0.0),
            ear_R_1=(0.0, -0.08 * ear, 0.0),
            antenna_1=(0.0, -0.03 * jig, 0.0),
            tail_1=(0.0, 0.0, 0.08 * jig),
        )

    clips["idle_sniff"] = (
        dict(loop=False),
        [
            (0.0, STAND),
            (0.35, sniff(0.28, 1.0, 1.0)),
            (0.55, sniff(0.34, -1.0, 1.0)),
            (0.75, sniff(0.28, 1.0, 1.0)),
            (0.95, sniff(0.34, -1.0, 1.0)),
            (1.35, sniff(0.24, 0.5, 0.5)),
            (1.75, sniff(0.10, 0.0, 0.0)),
            (2.2, STAND),
        ],
    )

    # idle_bow (2.0s): reverencia de juego (pecho abajo, grupa alta, cola feliz)
    def bow(t_target, lift, tail_high, ear=0.0, tail_sway=0.0):
        return stand(
            (t_target, 0.02, 0.02),
            spine_01=(0.18 * lift, 0.0, 0.0),
            spine_02=(0.16 * lift, 0.0, 0.0),
            chest=(0.10 * lift, 0.0, 0.0),
            arm_L_1=(-1.52 * lift, 0.12, 0.0),
            arm_L_2=(0.53 * lift, 0.0, 0.0),
            arm_R_1=(-1.52 * lift, -0.12, 0.0),
            arm_R_2=(0.53 * lift, 0.0, 0.0),
            ear_L_1=(0.0, 0.05 * ear, 0.0),
            ear_R_1=(0.0, -0.05 * ear, 0.0),
            # La bufanda se recuesta hacia el pecho para no tocar el suelo.
            scarf_1=(1.05 * lift, 0.0, 0.0),
            scarf_2=(0.18 * lift, 0.0, 0.0),
            antenna_1=(0.0, 0.08 * tail_high, 0.0),
            antenna_2=(0.0, 0.12 * tail_high, 0.0),
            tail_1=(0.35 * tail_high, 0.0, 0.12 * tail_sway),
            tail_2=(0.22 * tail_high, 0.0, 0.16 * tail_sway),
            tail_3=(0.15 * tail_high, 0.0, 0.18 * tail_sway),
        )

    clips["idle_bow"] = (
        dict(loop=False),
        [
            (0.0, STAND),
            (0.30, bow(-0.08, 0.35, 0.4, 0.5)),
            (0.70, bow(-0.22, 1.0, 1.0, 1.0, 0.8)),
            (1.05, bow(-0.22, 1.0, 1.0, 1.0, -0.8)),
            (1.40, bow(-0.20, 0.95, 0.9, 0.8, 0.6)),
            (1.70, bow(-0.06, 0.30, 0.35, 0.3)),
            (2.0, STAND),
        ],
    )

    # sit_to_stand / stand_to_sit (1.1s): sentada natural -> de pie
    sit_to_stand_keys = [
        (0.0, SIT),
        (0.28, between(SIT, STAND, 0.18, (0.03, 0.0, 0.0))),
        (0.58, between(SIT, STAND, 0.55, (-0.02, 0.0, 0.0))),
        (0.88, stand((-0.03, 0.0, 0.0), root_scale=(0.985, 0.99, 1.02))),
        (1.1, STAND),
    ]
    clips["sit_to_stand"] = (
        dict(loop=False, support=("sit",)),
        sit_to_stand_keys,
    )
    clips["stand_to_sit"] = (
        dict(loop=False, support=("sit",)),
        reverse_keys(sit_to_stand_keys, 1.1),
    )

    # walk_loop (1.0s loop): marcha cuadrúpeda en diagonal
    def gait_pose(phase, amp, lift, trot=False):
        # FL+HR en fase, FR+HL en oposición
        phL = phase
        phR = phase + math.pi

        def leg_front(tag, ph):
            swing = amp * math.sin(ph)
            liftv = lift * max(0.0, math.sin(ph + math.pi / 2))
            return {
                f"arm_{tag}_1": (
                    swing - 0.10 * liftv,
                    0.10 if tag == "L" else -0.10,
                    0.0,
                ),
                f"arm_{tag}_2": (0.35 * liftv + 0.10 * swing, 0.0, 0.0),
                f"hand_{tag}": (0.25 * liftv, 0.0, 0.0),
            }

        def leg_hind(tag, ph):
            swing = -amp * math.sin(ph) * 0.9
            liftv = lift * max(0.0, math.sin(ph + math.pi / 2))
            return {
                f"leg_{tag}_1": (
                    swing + 0.10 * liftv,
                    0.06 if tag == "L" else -0.06,
                    0.0,
                ),
                f"leg_{tag}_2": (0.40 * liftv - 0.1 * swing, 0.0, 0.0),
                f"foot_{tag}": (-0.25 * liftv, 0.0, 0.0),
            }

        over = {}
        over.update(leg_front("L", phL))
        over.update(leg_hind("R", phL))
        over.update(leg_front("R", phR))
        over.update(leg_hind("L", phR))
        p = with_head(
            merge(
                STAND,
                dict(
                    root_scale=(1.0, 1.0, 1.0 + 0.01 * math.sin(2 * phase)),
                    spine_01=(0.02 * math.sin(2 * phase), 0.04 * math.sin(phase), 0.0),
                    spine_02=(0.015 * math.sin(2 * phase), 0.03 * math.sin(phase), 0.0),
                    chest=(0.01 * math.sin(2 * phase), 0.02 * math.sin(phase), 0.0),
                    ear_L_1=(0.0, 0.06 * math.sin(phase), 0.0),
                    ear_R_1=(0.0, -0.06 * math.sin(phase), 0.0),
                    antenna_1=(0.0, 0.05 * math.sin(2 * phase), 0.02 * math.sin(phase)),
                    antenna_2=(0.0, 0.08 * math.sin(2 * phase), 0.03 * math.sin(phase)),
                    tail_1=(0.0, 0.0, 0.08 * math.sin(phase)),
                    tail_2=(0.0, 0.0, 0.12 * math.sin(phase)),
                    **over,
                ),
            ),
            (0.02 * math.sin(2 * phase), 0.0, 0.04 * math.sin(phase)),
        )
        return g(p, PAW_SUPPORT)

    clips["walk_loop"] = (
        dict(loop=True, support=PAW_SUPPORT),
        [
            (0.0, gait_pose(0.0, 0.34, 0.30)),
            (0.25, gait_pose(math.pi / 2, 0.34, 0.30)),
            (0.5, gait_pose(math.pi, 0.34, 0.30)),
            (0.75, gait_pose(3 * math.pi / 2, 0.34, 0.30)),
            (1.0, gait_pose(2 * math.pi, 0.34, 0.30)),
        ],
    )

    # trot_loop (0.6s loop): trote más rápido y con más rebote
    clips["trot_loop"] = (
        dict(loop=True, support=PAW_SUPPORT),
        [
            (0.0, gait_pose(0.0, 0.46, 0.45)),
            (0.15, gait_pose(math.pi / 2, 0.46, 0.45)),
            (0.30, gait_pose(math.pi, 0.46, 0.45)),
            (0.45, gait_pose(3 * math.pi / 2, 0.46, 0.45)),
            (0.60, gait_pose(2 * math.pi, 0.46, 0.45)),
        ],
    )

    # turn_left / turn_right (0.8s loop): pasos de pivote en el sitio
    def turn_pose(sign, phase):
        # levanta patas del lado contrario al giro y inclina el cuerpo
        lift_l = 0.32 * max(0.0, math.sin(phase))
        lift_r = 0.32 * max(0.0, -math.sin(phase))
        p = with_head(
            merge(
                STAND,
                dict(
                    spine_01=(0.02, 0.06 * sign, 0.05 * sign),
                    spine_02=(0.02, 0.05 * sign, 0.05 * sign),
                    chest=(0.01, 0.04 * sign, 0.04 * sign),
                    arm_L_1=(-0.28 * lift_l / 0.32, 0.12, 0.0),
                    arm_L_2=(0.4 * lift_l / 0.32, 0.0, 0.0),
                    arm_R_1=(-0.28 * lift_r / 0.32, -0.12, 0.0),
                    arm_R_2=(0.4 * lift_r / 0.32, 0.0, 0.0),
                    leg_L_1=(0.25 * lift_l / 0.32, 0.10, 0.0),
                    leg_L_2=(0.35 * lift_l / 0.32, 0.0, 0.0),
                    leg_R_1=(0.25 * lift_r / 0.32, -0.10, 0.0),
                    leg_R_2=(0.35 * lift_r / 0.32, 0.0, 0.0),
                    tail_1=(0.0, 0.0, 0.10 * sign + 0.05 * math.sin(phase)),
                    tail_2=(0.0, 0.0, 0.14 * sign + 0.06 * math.sin(phase)),
                    ear_L_1=(0.0, 0.05, 0.0),
                    ear_R_1=(0.0, -0.05, 0.0),
                ),
            ),
            (0.02, 0.03 * sign, 0.08 * sign),
        )
        return g(p, PAW_SUPPORT)

    for name, sgn in (("turn_left", -1.0), ("turn_right", 1.0)):
        clips[name] = (
            dict(loop=True, support=PAW_SUPPORT),
            [
                (0.0, turn_pose(sgn, 0.0)),
                (0.2, turn_pose(sgn, math.pi / 2)),
                (0.4, turn_pose(sgn, math.pi)),
                (0.6, turn_pose(sgn, 3 * math.pi / 2)),
                (0.8, turn_pose(sgn, 2 * math.pi)),
            ],
        )

    # Regiones de apoyo por clip para la pasada por frame
    support_by_clip = {
        "sit_idle": ("sit",),
        "sit_to_stand": ("sit",),
        "stand_to_sit": ("sit",),
        "sleep_enter": ("lie",),
        "sleep_loop": ("lie",),
        "wake_stretch": ("lie",),
    }
    for _n, (_o, _k) in clips.items():
        _o.setdefault("support", support_by_clip.get(_n, ("paws",)))
        _o.setdefault("airborne", False)
    # -----------------------------------------------------------------------
    # Crear acciones + NLA
    # -----------------------------------------------------------------------
    actions = {}
    all_bones = set()
    for _name, (_opts, keys) in clips.items():
        for _t, p in keys:
            all_bones.update(k for k, v in p.items() if k in rig.pose.bones)
    all_bones.update(["root", "hips"])
    all_bones.update(TWIST_DEFS.keys())

    def fcurves_of(action):
        out = []
        if hasattr(action, "layers"):
            for layer in action.layers:
                for strip in layer.strips:
                    if hasattr(strip, "channelbags"):
                        for bag in strip.channelbags:
                            out.extend(list(bag.fcurves))
        return out

    for name, (opts, keys) in clips.items():
        old = bpy.data.actions.get(name)
        if old is not None:
            bpy.data.actions.remove(old)
        action = bpy.data.actions.new(name)
        action.use_fake_user = True
        if rig.animation_data is None:
            rig.animation_data_create()
        rig.animation_data.action = action
        has_root_loc = any("root_loc" in p for _, p in keys)
        has_root_scale = any("root_scale" in p for _, p in keys)
        prev_q = {}
        for t, pose in keys:
            frame = round(t * FPS)
            apply_pose(rig, pose)
            for bname in all_bones:
                pb = rig.pose.bones[bname]
                q = pb.rotation_quaternion.copy()
                if bname in prev_q and q.dot(prev_q[bname]) < 0.0:
                    q.negate()
                    pb.rotation_quaternion = q
                prev_q[bname] = q
                pb.keyframe_insert("rotation_quaternion", frame=frame, group=bname)
            root_pb = rig.pose.bones["root"]
            if has_root_loc:
                root_pb.keyframe_insert("location", frame=frame, group="root")
            if has_root_scale:
                root_pb.keyframe_insert("scale", frame=frame, group="root")
        for fc in fcurves_of(action):
            for kp in fc.keyframe_points:
                kp.interpolation = "BEZIER"
                kp.handle_left_type = "AUTO_CLAMPED"
                kp.handle_right_type = "AUTO_CLAMPED"
            fc.update()
        duration = max(t for t, _ in keys)
        print(
            "V5 CLIP",
            name,
            "duration",
            round(duration, 2),
            "keys",
            len(keys),
            "loop",
            opts.get("loop", False),
        )
        actions[name] = (action, duration, opts.get("loop", False))

    # --- Pasada de asentamiento por frame sobre las regiones de apoyo ------
    def fcurves_of_action(action):
        out = []
        if hasattr(action, "layers"):
            for layer in action.layers:
                for strip in layer.strips:
                    if hasattr(strip, "channelbags"):
                        for bag in strip.channelbags:
                            out.extend(list(bag.fcurves))
        return out

    root_inv = REST_QUAT["root"].inverted()
    for name, (action, duration, loop) in actions.items():
        opts = clips[name][0]
        support_keys = opts.get("support", ("paws",))
        airborne = bool(opts.get("airborne", False))
        groups = []
        for key in support_keys:
            groups += support[key]
        rig.animation_data.action = action
        if hasattr(action, "slots") and action.slots:
            rig.animation_data.action_slot = action.slots[0]
        scene.frame_set(0)
        f0, f1 = map(int, action.frame_range)
        margin = 0.003
        corr = []
        locs = []
        for fr in range(f0, f1 + 1):
            scene.frame_set(fr)
            bpy.context.view_layer.update()
            lo = min_z_groups(groups)
            dv = margin - lo
            if airborne:
                dv = max(0.0, dv)
            corr.append(dv)
            locs.append(rig.pose.bones["root"].location.copy())
        if any(abs(c) > 1e-5 for c in corr):
            if loop:
                corr[-1] = corr[0]
            # Reducción de claves: cuantizamos a 1 mm y guardamos solo los
            # frames imprescindibles para que la interpolación lineal entre
            # ellos no se aparte más de TOL del valor muestreado por frame.
            TOL = 0.0012
            n = len(corr)
            finals = [
                locs[i] + root_inv @ Vector((0.0, 0.0, round(corr[i], 3)))
                for i in range(n)
            ]
            if loop:
                finals[-1] = finals[0].copy()
            keep = [0]
            last = 0
            for i in range(1, n):
                bad = False
                span = i - last
                for j in range(last + 1, i):
                    t = (j - last) / span
                    for c in range(3):
                        pred = finals[last][c] + (finals[i][c] - finals[last][c]) * t
                        if abs(finals[j][c] - pred) > TOL:
                            bad = True
                            break
                    if bad:
                        break
                if bad:
                    keep.append(i - 1)
                    last = i - 1
            keep.append(n - 1)
            keep = sorted(set(keep))
            for idx in keep:
                fr = f0 + idx
                scene.frame_set(fr)
                pb = rig.pose.bones["root"]
                pb.location = finals[idx]
                pb.keyframe_insert("location", frame=fr, group="root")
            for fc in fcurves_of_action(action):
                if fc.data_path == 'pose.bones["root"].location':
                    for kp in fc.keyframe_points:
                        kp.interpolation = "LINEAR"
                    fc.update()
            print(
                "V5 GROUND FIX",
                name,
                "keys",
                len(keep),
                "/",
                n,
                "max",
                round(max(abs(c) for c in corr), 4),
                "airborne" if airborne else "contact",
            )
    rig.animation_data.action = None
    apply_pose(rig, {})
    # NLA tracks
    ad = rig.animation_data
    for tr in list(ad.nla_tracks):
        ad.nla_tracks.remove(tr)
    for name in sorted(actions):
        action = actions[name][0]
        track = ad.nla_tracks.new()
        track.name = name
        strip = track.strips.new(name, 0, action)
        strip.name = name
        if action.slots:
            strip.action_slot = action.slots[0]
        track.mute = True

    # guardar
    bpy.ops.wm.save_as_mainfile(filepath=OUT_BLEND)
    print("V5 CHARACTER SAVED", OUT_BLEND)

    # export GLB
    for ob in bpy.context.selected_objects:
        ob.select_set(False)
    export_meshes = [
        ob
        for ob in bpy.data.objects
        if ob.type == "MESH"
        and ob.name not in STUDIO
        and (ob.name.startswith(PREFIX) or ob.name.startswith("PipV4_"))
    ]
    for ob in export_meshes:
        ob.select_set(True)
    rig.select_set(True)
    bpy.context.view_layer.objects.active = rig
    apply_pose(rig, {})
    opts = dict(
        filepath=OUT_GLB,
        export_format="GLB",
        use_selection=True,
        export_apply=False,
        export_morph=True,
        export_morph_normal=True,
        export_skins=True,
        export_animations=True,
        export_animation_mode="NLA_TRACKS",
        export_force_sampling=True,
        export_frame_step=1,
        export_optimize_animation_size=True,
        export_anim_single_armature=True,
        export_cameras=False,
        export_lights=False,
        export_materials="EXPORT",
        export_image_format="AUTO",
        export_yup=True,
        export_def_bones=False,
        export_all_influences=False,
        export_rest_position_armature=True,
        export_reset_pose_bones=True,
        export_anim_slide_to_zero=True,
    )
    bpy.ops.export_scene.gltf(**opts)
    print("V5 GLB EXPORTED", OUT_GLB, os.path.getsize(OUT_GLB))

    # clips faciales portables (reutiliza la librería Fase 3 de V4)
    import importlib.util

    spec = importlib.util.spec_from_file_location(
        "pipbuild_v4", os.path.join(V4_DIR, "build_pip_v4_character.py")
    )
    B4 = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(B4)
    B4.add_portable_facial_clips(OUT_GLB)
    print("V5 GLB FINAL", os.path.getsize(OUT_GLB))


if __name__ == "__main__":
    main()
