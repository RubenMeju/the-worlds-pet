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
SIT_RAW = P(
    root=(-1.0, 0.0, 0.0),
    root_loc=(0.0, 0.10, 0.0),
    arm_L_1=(0.55, 0.12, 0.0),
    arm_L_2=(0.55, 0.0, 0.0),
    arm_R_1=(0.55, -0.12, 0.0),
    arm_R_2=(0.55, 0.0, 0.0),
    leg_L_1=(-0.35, 0.25, 0.0),
    leg_L_2=(1.15, 0.0, 0.0),
    foot_L=(-0.45, 0.0, 0.0),
    leg_R_1=(-0.35, -0.25, 0.0),
    leg_R_2=(1.15, 0.0, 0.0),
    foot_R=(-0.45, 0.0, 0.0),
    ear_L_1=(0.0, -0.15, 0.0),
    ear_L_2=(0.0, -0.10, 0.0),
    ear_R_1=(0.0, 0.15, 0.0),
    ear_R_2=(0.0, 0.10, 0.0),
)

LIE_RAW = P(
    root=(0.05, 0.0, -1.42),
    root_loc=(-0.05, 0.0, 0.0),
    ear_L_1=(0.0, 0.30, 0.0),
    ear_L_2=(0.0, 0.35, 0.0),
    ear_R_1=(0.0, -0.25, 0.0),
    ear_R_2=(0.0, -0.30, 0.0),
    tail_1=(0.0, 0.0, 0.2),
    tail_2=(0.0, 0.0, 0.2),
    tail_3=(0.0, 0.0, 0.2),
    antenna_1=(0.0, -0.5, 0.0),
    antenna_2=(0.0, -0.5, 0.0),
    antenna_3=(0.0, -0.3, 0.0),
    scarf_1=(1.45, 0.0, 0.0),
    scarf_2=(0.1, 0.0, 0.0),
    scarf_3=(0.05, 0.0, 0.0),
    leg_L_1=(-1.4, 0.10, 0.0),
    leg_L_2=(-0.4, 0.0, 0.0),
    foot_L=(0.8, 0.0, 0.0),
    leg_R_1=(-1.4, -0.10, 0.0),
    leg_R_2=(-0.4, 0.0, 0.0),
    foot_R=(0.8, 0.0, 0.0),
    arm_L_1=(-0.90, 0.20, 0.0),
    arm_L_2=(-0.35, 0.0, 0.0),
    hand_L=(-0.15, 0.0, 0.0),
    arm_R_1=(-0.50, -0.22, 0.0),
    arm_R_2=(-0.55, 0.0, 0.0),
    hand_R=(-0.20, 0.0, 0.0),
)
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

    def min_z():
        dg = bpy.context.evaluated_depsgraph_get()
        dg.update()
        lo = 1e9
        for ob in meshes:
            ev = ob.evaluated_get(dg)
            me = ev.to_mesh()
            n = len(me.vertices)
            if n:
                arr = np.empty(n * 3, dtype=np.float32)
                me.vertices.foreach_get("co", arr)
                arr = arr.reshape(-1, 3)
                mw = np.array(ev.matrix_world)
                z = arr @ mw[2, :3] + mw[2, 3]
                lo = min(lo, float(z.min()))
            ev.to_mesh_clear()
        return lo

    def g(pose, margin=0.003):
        p = dict(pose)
        rl = list(p.get("root_loc", (0.0, 0.0, 0.0)))
        p["root_loc"] = (rl[0], rl[1], 0.0)
        apply_pose(rig, p)
        bpy.context.view_layer.update()
        lo = min_z()
        p["root_loc"] = (rl[0], rl[1], margin - lo)
        return p

    def lerp(a, b, t):
        return a + (b - a) * t

    def with_head(base, target, **over):
        p = merge(base, over)
        head_for(p, target, 0.45)
        return p

    SIT = g(with_head(SIT_RAW, (0.0, 0.0, 0.0)))
    LIE = g(with_head(LIE_RAW, (0.06, -0.08, -0.25)))
    STAND = g(with_head(STAND_RAW, (0.0, 0.0, 0.0)))

    def sit(target=(0.0, 0.0, 0.0), **over):
        return g(with_head(merge(SIT, over), target))

    def stand(target=(0.0, 0.0, 0.0), **over):
        return g(with_head(merge(STAND, over), target))

    def lie(target=(0.06, -0.08, -0.25), **over):
        return g(with_head(merge(LIE, over), target))

    # -----------------------------------------------------------------------
    # Clips
    # -----------------------------------------------------------------------
    clips = {}

    # idle_breath (4s loop): respiración sentada con orejas/antena/cola
    idle_keys = []
    for t, ph, sc, ear, tail in (
        (0.0, 0.0, 0.0, 0.0, 0.0),
        (1.0, 1.0, 1.0, 0.4, 0.5),
        (2.0, 0.0, 0.0, 0.0, 0.0),
        (3.0, -1.0, -0.6, -0.4, -0.5),
        (4.0, 0.0, 0.0, 0.0, 0.0),
    ):
        idle_keys.append(
            (
                t,
                sit(
                    (0.015 * ph, 0.0, 0.01 * ph),
                    root_scale=(1.0 + 0.006 * sc, 1.0 + 0.006 * sc, 1.0 + 0.012 * sc),
                    spine_01=(0.015 * ph, 0.0, 0.0),
                    spine_02=(0.012 * ph, 0.0, 0.0),
                    chest=(0.015 * ph, 0.0, 0.0),
                    ear_L_1=(0.0, -0.15 + 0.03 * ear, 0.0),
                    ear_R_1=(0.0, 0.15 - 0.03 * ear, 0.0),
                    antenna_1=(0.0, 0.02 * ph, 0.0),
                    antenna_2=(0.0, 0.04 * ph, 0.0),
                    tail_1=(0.0, 0.0, 0.05 * tail),
                    tail_2=(0.0, 0.0, 0.08 * tail),
                    tail_3=(0.0, 0.0, 0.10 * tail),
                ),
            )
        )
    clips["idle_breath"] = (dict(loop=True), idle_keys)

    # idle_bored (4.2s loop): somnolienta, mirada baja, orejas caídas
    bored = []
    for t, ph in ((0.0, 0.0), (1.05, 1.0), (2.1, 0.0), (3.15, -1.0), (4.2, 0.0)):
        bored.append(
            (
                t,
                sit(
                    (0.17 + 0.015 * ph, 0.03, 0.04),
                    spine_01=(0.03 + 0.01 * ph, 0.03, 0.0),
                    spine_02=(0.025 + 0.008 * ph, 0.03, 0.0),
                    chest=(0.02, 0.02, 0.0),
                    ear_L_1=(0.0, -0.32, 0.0),
                    ear_L_2=(0.0, -0.2, 0.0),
                    ear_R_1=(0.0, 0.32, 0.0),
                    ear_R_2=(0.0, 0.2, 0.0),
                    antenna_1=(0.0, -0.06, 0.0),
                    antenna_2=(0.0, -0.10, 0.0),
                    tail_1=(0.0, 0.0, 0.05),
                    tail_2=(0.0, 0.0, 0.08),
                ),
            )
        )
    clips["idle_bored"] = (dict(loop=True), bored)

    # idle_look (3.0s): mira a un lado y vuelve
    clips["idle_look"] = (
        dict(loop=False),
        [
            (0.0, SIT),
            (
                0.65,
                sit(
                    (0.0, 0.05, 0.42),
                    ear_L_1=(0.0, 0.05, 0.0),
                    ear_R_1=(0.0, 0.25, 0.0),
                    spine_02=(0.0, 0.04, 0.06),
                    chest=(0.0, 0.03, 0.05),
                    tail_1=(0.0, 0.0, 0.08),
                ),
            ),
            (
                1.9,
                sit(
                    (0.0, 0.04, 0.40),
                    ear_L_1=(0.0, 0.05, 0.0),
                    ear_R_1=(0.0, 0.25, 0.0),
                    spine_02=(0.0, 0.03, 0.05),
                    chest=(0.0, 0.02, 0.04),
                    head_extra=None,
                )
                if False
                else sit(
                    (0.0, 0.05, 0.38),
                    ear_L_1=(0.0, 0.05, 0.0),
                    ear_R_1=(0.0, 0.25, 0.0),
                    spine_02=(0.0, 0.03, 0.05),
                    chest=(0.0, 0.02, 0.04),
                    tail_1=(0.0, 0.0, 0.06),
                ),
            ),
            (2.55, sit((-0.02, 0.0, 0.05))),
            (3.0, SIT),
        ],
    )

    # idle_shift (3.6s): cambio de peso y ladeo
    clips["idle_shift"] = (
        dict(loop=False),
        [
            (0.0, SIT),
            (
                0.8,
                sit(
                    (0.02, -0.06, 0.10),
                    hips=(0.0, 0.0, 0.0),
                    spine_01=(0.02, 0.10, 0.0),
                    spine_02=(0.02, 0.08, 0.0),
                    chest=(0.01, 0.05, 0.0),
                    root=(-1.0, 0.10, 0.0),
                ),
            ),
            (
                2.0,
                sit(
                    (0.03, 0.08, -0.10),
                    spine_01=(0.02, -0.10, 0.0),
                    spine_02=(0.02, -0.08, 0.0),
                    chest=(0.01, -0.05, 0.0),
                    root=(-1.0, -0.10, 0.0),
                    ear_L_1=(0.0, -0.10, 0.0),
                    ear_R_1=(0.0, 0.10, 0.0),
                ),
            ),
            (3.0, sit((0.02, 0.02, -0.03))),
            (3.6, SIT),
        ],
    )

    # idle_yawn (2.4s): se despereza sentada (cabeza atrás, pecho arriba)
    clips["idle_yawn"] = (
        dict(loop=False),
        [
            (0.0, SIT),
            (
                0.5,
                sit(
                    (0.06, 0.0, 0.0),
                    spine_01=(-0.04, 0.0, 0.0),
                    chest=(-0.04, 0.0, 0.0),
                    ear_L_1=(0.0, -0.25, 0.0),
                    ear_R_1=(0.0, 0.25, 0.0),
                    arm_L_1=(0.45, 0.14, 0.0),
                    arm_R_1=(0.45, -0.14, 0.0),
                ),
            ),
            (
                1.1,
                sit(
                    (-0.22, 0.04, 0.0),
                    root=(-1.08, 0.0, 0.0),
                    spine_01=(-0.08, 0.0, 0.0),
                    spine_02=(-0.06, 0.0, 0.0),
                    chest=(-0.06, 0.0, 0.0),
                    ear_L_1=(0.0, 0.05, 0.0),
                    ear_R_1=(0.0, -0.05, 0.0),
                    arm_L_1=(0.35, 0.20, 0.0),
                    arm_L_2=(0.45, 0.0, 0.0),
                    arm_R_1=(0.35, -0.20, 0.0),
                    arm_R_2=(0.45, 0.0, 0.0),
                    antenna_1=(0.0, 0.15, 0.0),
                    antenna_2=(0.0, 0.20, 0.0),
                ),
            ),
            (
                1.7,
                sit(
                    (-0.16, 0.03, 0.0),
                    root=(-1.05, 0.0, 0.0),
                    spine_01=(-0.05, 0.0, 0.0),
                    ear_L_1=(0.0, -0.05, 0.0),
                    ear_R_1=(0.0, 0.05, 0.0),
                ),
            ),
            (2.4, SIT),
        ],
    )

    # idle_stretch (2.8s): estiramiento sentada (arquea atrás y vuelve)
    clips["idle_stretch"] = (
        dict(loop=False),
        [
            (0.0, SIT),
            (
                0.6,
                sit(
                    (0.05, 0.0, 0.0), spine_01=(0.04, 0.0, 0.0), chest=(0.03, 0.0, 0.0)
                ),
            ),
            (
                1.25,
                sit(
                    (-0.18, 0.05, 0.0),
                    root=(-1.12, 0.0, 0.0),
                    root_scale=(0.98, 0.99, 1.03),
                    spine_01=(-0.07, 0.0, 0.0),
                    spine_02=(-0.06, 0.0, 0.0),
                    chest=(-0.05, 0.0, 0.0),
                    ear_L_1=(0.0, 0.05, 0.0),
                    ear_R_1=(0.0, -0.05, 0.0),
                    arm_L_1=(0.30, 0.26, 0.0),
                    arm_L_2=(0.35, 0.0, 0.0),
                    arm_R_1=(0.30, -0.26, 0.0),
                    arm_R_2=(0.35, 0.0, 0.0),
                    antenna_1=(0.0, 0.12, 0.0),
                    antenna_2=(0.0, 0.16, 0.0),
                    tail_1=(0.0, 0.05, 0.08),
                ),
            ),
            (
                1.85,
                sit(
                    (-0.10, 0.03, 0.0),
                    root=(-1.06, 0.0, 0.0),
                    spine_01=(-0.02, 0.0, 0.0),
                    ear_L_1=(0.0, -0.08, 0.0),
                    ear_R_1=(0.0, 0.08, 0.0),
                ),
            ),
            (2.4, sit((0.02, 0.0, 0.0))),
            (2.8, SIT),
        ],
    )

    # greet_wave (2.4s): saluda con la patita delantera
    def wave(ang):
        return sit(
            (0.02, -0.04, -0.06),
            root=(-1.0, 0.0, 0.0),
            arm_L_1=(-0.25, 0.75 + ang, 0.15),
            arm_L_2=(-0.55 - ang * 0.5, 0.0, 0.0),
            hand_L=(0.15, 0.0, 0.0),
            spine_02=(0.0, -0.04, 0.04),
            ear_L_1=(0.0, -0.10, 0.0),
            ear_R_1=(0.0, 0.10, 0.0),
            tail_1=(0.0, 0.0, 0.08),
            tail_2=(0.0, 0.0, 0.12),
        )

    clips["greet_wave"] = (
        dict(loop=False),
        [
            (0.0, SIT),
            (0.35, wave(0.0)),
            (0.75, wave(0.28)),
            (1.15, wave(-0.22)),
            (1.55, wave(0.26)),
            (1.95, wave(-0.12)),
            (2.4, SIT),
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
                    ear_L_1=(0.0, 0.10 * ear, 0.0),
                    ear_R_1=(0.0, -0.10 * ear, 0.0),
                    tail_1=(0.0, 0.0, 0.08 * tail),
                    tail_2=(0.0, 0.0, 0.12 * tail),
                    tail_3=(0.0, 0.0, 0.14 * tail),
                    antenna_1=(0.0, 0.05 * tail, 0.0),
                    antenna_2=(0.0, 0.08 * tail, 0.0),
                ),
            ),
            target,
        )
        p = g(p)
        rl = list(p["root_loc"])
        rl[2] += hop
        p["root_loc"] = tuple(rl)
        return p

    clips["happy_bounce"] = (
        dict(loop=False),
        [
            (0.0, STAND),
            (0.25, stand_hop(0, (0.02, 0.0, 0.0), 0.0, (1.03, 1.0, 0.96), -0.6, 0.4)),
            (0.65, stand_hop(0, (-0.04, 0.0, 0.0), 0.16, (0.97, 1.0, 1.05), 1.0, 1.0)),
            (1.05, stand_hop(0, (0.0, 0.0, 0.0), 0.02, (1.04, 1.0, 0.94), -0.5, -0.4)),
            (1.35, stand_hop(0, (0.02, 0.0, 0.0), 0.04, (1.0, 1.0, 1.0), 0.2, 0.2)),
            (1.6, STAND),
        ],
    )

    # learn_eureka (2.4s): salto de descubrimiento
    clips["learn_eureka"] = (
        dict(loop=False),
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

    # curious_tilt (2.2s): ladea la cabeza con curiosidad
    clips["curious_tilt"] = (
        dict(loop=False),
        [
            (0.0, SIT),
            (
                0.45,
                sit(
                    (0.02, -0.30, 0.10),
                    spine_02=(0.02, -0.06, 0.0),
                    ear_L_1=(0.0, 0.08, 0.0),
                    ear_R_1=(0.0, -0.02, 0.0),
                    antenna_1=(0.0, -0.05, 0.0),
                    tail_1=(0.0, 0.0, 0.06),
                ),
            ),
            (
                1.5,
                sit(
                    (0.02, -0.32, 0.12),
                    spine_02=(0.02, -0.06, 0.0),
                    ear_L_1=(0.0, 0.10, 0.0),
                    ear_R_1=(0.0, -0.02, 0.0),
                    antenna_1=(0.0, -0.05, 0.0),
                    tail_1=(0.0, 0.0, 0.07),
                ),
            ),
            (1.9, sit((0.0, -0.05, 0.02))),
            (2.2, SIT),
        ],
    )

    # confused_hmm (2.4s): sacudida de cabeza y encogimiento
    clips["confused_hmm"] = (
        dict(loop=False),
        [
            (0.0, SIT),
            (
                0.35,
                sit(
                    (0.04, 0.12, 0.22),
                    spine_02=(0.02, 0.04, 0.05),
                    ear_L_1=(0.0, -0.28, 0.0),
                    ear_R_1=(0.0, 0.28, 0.0),
                ),
            ),
            (
                0.9,
                sit(
                    (0.05, -0.14, -0.20),
                    spine_02=(0.02, -0.04, -0.05),
                    ear_L_1=(0.0, -0.30, 0.0),
                    ear_R_1=(0.0, 0.30, 0.0),
                ),
            ),
            (
                1.45,
                sit(
                    (0.06, 0.10, 0.14),
                    ear_L_1=(0.0, -0.25, 0.0),
                    ear_R_1=(0.0, 0.25, 0.0),
                ),
            ),
            (1.95, sit((0.04, 0.0, 0.0), root_scale=(1.0, 1.01, 0.985))),
            (2.4, SIT),
        ],
    )

    # think_paw (2.8s loop): patita a la barbilla y cabeceo
    think_base = sit(
        (0.08, -0.10, 0.10),
        arm_R_1=(-0.15, -0.55, -0.20),
        arm_R_2=(-0.95, 0.0, 0.0),
        hand_R=(0.25, 0.0, 0.0),
        spine_02=(0.02, -0.03, 0.0),
        ear_L_1=(0.0, 0.02, 0.0),
        ear_R_1=(0.0, 0.02, 0.0),
        tail_1=(0.0, 0.0, 0.06),
    )
    clips["think_paw"] = (
        dict(loop=True),
        [
            (0.0, think_base),
            (
                0.95,
                sit(
                    (0.11, -0.12, 0.06),
                    arm_R_1=(-0.15, -0.55, -0.20),
                    arm_R_2=(-0.82, 0.0, 0.0),
                    hand_R=(0.35, 0.0, 0.0),
                    spine_02=(0.03, -0.03, 0.0),
                    ear_L_1=(0.0, 0.0, 0.0),
                    ear_R_1=(0.0, 0.0, 0.0),
                    tail_1=(0.0, 0.0, 0.04),
                ),
            ),
            (1.9, think_base),
            (
                2.35,
                sit(
                    (0.07, -0.08, 0.12),
                    arm_R_1=(-0.15, -0.55, -0.20),
                    arm_R_2=(-0.98, 0.0, 0.0),
                    hand_R=(0.20, 0.0, 0.0),
                    spine_02=(0.02, -0.03, 0.0),
                    tail_1=(0.0, 0.0, 0.08),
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
                sit(
                    (0.03 * ph, 0.03 * ph, 0.08 * ph),
                    spine_02=(0.01 * ph, 0.0, 0.02 * ph),
                    chest=(0.01 * ph, 0.0, 0.02 * ph),
                    arm_L_1=(0.55, 0.12 + 0.08 * ph, 0.0),
                    arm_R_1=(0.55, -0.12 - 0.08 * ph, 0.0),
                    ear_L_1=(0.0, -0.15 + 0.03 * ph, 0.0),
                    ear_R_1=(0.0, 0.15 - 0.03 * ph, 0.0),
                    antenna_1=(0.0, 0.04 * ph, 0.0),
                    antenna_2=(0.0, 0.06 * ph, 0.0),
                    tail_1=(0.0, 0.0, 0.04 * ph),
                    tail_2=(0.0, 0.0, 0.06 * ph),
                ),
            )
        )
    clips["speaking_base"] = (dict(loop=True), speaking_keys)

    # listening_base (2.8s loop): orejas atentas, leve inclinación
    listening_keys = []
    for t, ph in ((0.0, 0.0), (0.7, 1.0), (1.4, 0.0), (2.1, 1.0), (2.8, 0.0)):
        listening_keys.append(
            (
                t,
                sit(
                    (-0.03, 0.08 + 0.04 * ph, -0.08 - 0.04 * ph),
                    spine_02=(0.0, 0.02, -0.02),
                    chest=(0.0, 0.02, -0.02),
                    ear_L_1=(0.0, 0.10 + 0.05 * ph, 0.0),
                    ear_L_2=(0.0, 0.08, 0.0),
                    ear_R_1=(0.0, -0.10 - 0.05 * ph, 0.0),
                    ear_R_2=(0.0, -0.08, 0.0),
                    antenna_1=(0.0, -0.02 * ph, 0.0),
                    tail_1=(0.0, 0.0, 0.04 * ph),
                ),
            )
        )
    clips["listening_base"] = (dict(loop=True), listening_keys)

    # error_deflate (2.4s hold): se desinfla y cabizbaja
    def error_pose(k):
        return sit(
            (0.30 * k, 0.05, 0.05),
            root=(-1.0 + 0.10 * k, 0.0, 0.0),
            root_scale=(1.0 + 0.02 * k, 1.0 + 0.02 * k, 1.0 - 0.11 * k),
            spine_01=(0.08 * k, 0.0, 0.0),
            spine_02=(0.08 * k, 0.0, 0.0),
            chest=(0.06 * k, 0.0, 0.0),
            ear_L_1=(0.0, -0.15 - 0.30 * k, 0.0),
            ear_L_2=(0.0, -0.10 - 0.20 * k, 0.0),
            ear_R_1=(0.0, 0.15 + 0.30 * k, 0.0),
            ear_R_2=(0.0, 0.10 + 0.20 * k, 0.0),
            antenna_1=(0.0, -0.10 * k, 0.0),
            antenna_2=(0.0, -0.16 * k, 0.0),
            arm_L_1=(0.55 + 0.12 * k, 0.12, 0.0),
            arm_R_1=(0.55 + 0.12 * k, -0.12, 0.0),
            tail_1=(0.0, -0.06 * k, 0.0),
            tail_2=(0.0, -0.10 * k, 0.0),
        )

    clips["error_deflate"] = (
        dict(loop=False),
        [
            (0.0, SIT),
            (0.35, error_pose(0.25)),
            (0.85, error_pose(1.0)),
            (1.45, error_pose(0.9)),
            (2.4, error_pose(0.95)),
        ],
    )

    # sleep_enter (2.8s hold): sentada -> se tumba de lado y apoya la cabeza
    def between(ff, limbs_t, target, root_override=None, x=None, y=None):
        p = blend(SIT, LIE, limbs_t)
        if root_override is not None:
            p["root"] = root_override
        if x is not None or y is not None:
            rl = list(p.get("root_loc", (0.0, 0.0, 0.0)))
            p["root_loc"] = (rl[0] if x is None else x, rl[1] if y is None else y, 0.0)
        head_for(p, target, 0.45)
        return g(p)

    sleep_enter_keys = [
        (0.0, SIT),
        (
            0.30,
            sit(
                (0.14, 0.02, 0.04),
                ear_L_1=(0.0, -0.25, 0.0),
                ear_R_1=(0.0, 0.25, 0.0),
                spine_01=(0.02, 0.0, 0.0),
            ),
        ),
        (
            0.80,
            between(
                0.0,
                0.28,
                (0.11, -0.02, -0.06),
                root_override=(-0.55, 0.0, -0.60),
                x=-0.01,
                y=0.05,
            ),
        ),
        (
            1.40,
            between(
                0.0,
                0.62,
                (0.08, -0.05, -0.16),
                root_override=(-0.12, 0.0, -1.15),
                x=-0.03,
                y=0.0,
            ),
        ),
        (
            2.05,
            between(
                0.0,
                0.92,
                (0.06, -0.08, -0.25),
                root_override=(0.07, 0.0, -1.43),
                x=-0.05,
                y=0.0,
            ),
        ),
        (2.45, lie((0.07, -0.09, -0.27), root=(0.07, 0.0, -1.43))),
        (2.80, LIE),
    ]
    clips["sleep_enter"] = (dict(loop=False), sleep_enter_keys)

    # sleep_loop (5.2s loop): respiración tumbada
    sleep_loop_keys = []
    for t, sc, head_sink, sway, ear in (
        (0.0, 0.0, 0.0, 0.0, 0.0),
        (0.65, 0.45, -0.15, 0.3, 0.3),
        (1.30, 1.0, -0.35, 0.6, 0.6),
        (2.60, 0.0, 0.20, 0.0, 0.0),
        (3.20, 0.35, -0.10, -0.3, -0.3),
        (3.85, 0.9, -0.30, -0.6, -0.5),
        (4.60, 0.2, 0.12, -0.1, -0.1),
        (5.20, 0.0, 0.0, 0.0, 0.0),
    ):
        p = merge(
            LIE,
            dict(
                root_scale=(1.0 + 0.003 * sc, 1.0 + 0.003 * sc, 1.0 + 0.012 * sc),
                spine_01=(0.03 * sc, 0.0, 0.0),
                spine_02=(0.025 * sc, 0.0, 0.0),
                chest=(0.015 * sc, 0.0, 0.0),
                ear_L_2=(0.0, 0.35 + 0.06 * ear, 0.0),
                ear_R_2=(0.0, -0.30 - 0.06 * ear, 0.0),
                antenna_1=(0.0, -0.5 + 0.03 * sway, 0.0),
                antenna_2=(0.0, -0.5 + 0.05 * sway, 0.0),
                tail_1=(0.0, 0.0, 0.2 + 0.04 * sway),
                tail_2=(0.0, 0.0, 0.2 + 0.06 * sway),
                scarf_1=(1.45, 0.0, 0.04 * sway),
            ),
        )
        head_for(p, (0.06 + 0.02 * head_sink, -0.08, -0.25 + 0.02 * sway), 0.45)
        sleep_loop_keys.append((t, g(p)))
    clips["sleep_loop"] = (dict(loop=True), sleep_loop_keys)

    # wake_stretch (2.7s): se incorpora, sentándose y estirando
    wake_keys = [
        (0.0, LIE),
        (
            0.40,
            lie(
                (0.02, -0.10, -0.22),
                root=(0.02, 0.0, -1.38),
                ear_L_1=(0.0, 0.35, 0.0),
                ear_R_1=(0.0, -0.30, 0.0),
            ),
        ),
        (
            0.85,
            between(
                0.0,
                0.55,
                (-0.03, -0.06, -0.12),
                root_override=(-0.38, 0.0, -0.72),
                x=-0.02,
                y=0.05,
            ),
        ),
        (
            1.35,
            sit(
                (-0.12, 0.04, 0.0),
                root=(-0.95, 0.0, 0.0),
                spine_01=(-0.03, 0.0, 0.0),
                ear_L_1=(0.0, 0.05, 0.0),
                ear_R_1=(0.0, -0.05, 0.0),
            ),
        ),
        (
            1.85,
            sit(
                (-0.20, 0.05, 0.0),
                root=(-1.12, 0.0, 0.0),
                root_scale=(0.97, 0.99, 1.04),
                spine_01=(-0.07, 0.0, 0.0),
                spine_02=(-0.06, 0.0, 0.0),
                chest=(-0.05, 0.0, 0.0),
                ear_L_1=(0.0, 0.08, 0.0),
                ear_R_1=(0.0, -0.08, 0.0),
                arm_L_1=(0.32, -0.25, 0.0),
                arm_L_2=(0.35, 0.0, 0.0),
                arm_R_1=(0.32, 0.25, 0.0),
                arm_R_2=(0.35, 0.0, 0.0),
                tail_1=(0.0, 0.05, 0.08),
            ),
        ),
        (
            2.25,
            sit(
                (-0.03, 0.01, 0.0), root=(-0.97, 0.0, 0.0), root_scale=(1.01, 1.0, 0.99)
            ),
        ),
        (2.70, SIT),
    ]
    clips["wake_stretch"] = (dict(loop=False), wake_keys)

    # eat_chew (1.6s loop): mordiscos sentada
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
                sit(
                    (0.16 + 0.12 * chew, 0.0, 0.0),
                    spine_01=(0.02 + 0.02 * chew, 0.0, 0.0),
                    spine_02=(0.02 + 0.02 * chew, 0.0, 0.0),
                    arm_L_1=(0.35, -0.12, 0.0),
                    arm_L_2=(-0.35 - 0.15 * chew, 0.0, 0.0),
                    hand_L=(0.20, 0.0, 0.0),
                    arm_R_1=(0.35, 0.12, 0.0),
                    arm_R_2=(-0.35 - 0.15 * chew, 0.0, 0.0),
                    hand_R=(0.20, 0.0, 0.0),
                    ear_L_1=(0.0, -0.05 + 0.05 * chew, 0.0),
                    ear_R_1=(0.0, 0.05 - 0.05 * chew, 0.0),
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
        p = g(p)
        rl = list(p["root_loc"])
        rl[2] += hop
        p["root_loc"] = tuple(rl)
        return p

    clips["play_jump"] = (
        dict(loop=True),
        [
            (0.0, play_hop(0.0, (-0.06, 0.0, 0.0), (1.05, 1.02, 0.93), 0.9, 0.6)),
            (0.45, play_hop(0.14, (-0.10, 0.02, 0.0), (0.96, 1.0, 1.06), 1.0, 1.0)),
            (0.95, play_hop(0.02, (0.0, 0.0, 0.0), (1.04, 1.01, 0.95), 0.2, -0.5)),
            (1.45, play_hop(0.17, (-0.08, -0.02, 0.0), (0.96, 1.0, 1.06), 1.0, 0.9)),
            (1.90, play_hop(0.02, (0.02, 0.0, 0.0), (1.03, 1.0, 0.96), 0.3, -0.3)),
            (2.2, play_hop(0.0, (-0.06, 0.0, 0.0), (1.05, 1.02, 0.93), 0.9, 0.6)),
        ],
    )

    # affection_nuzzle (2.8s loop): mimos, cabeza ladeada y cola contenta
    nuzzle_keys = []
    for t, ph in ((0.0, 0.0), (0.7, 1.0), (1.4, 0.0), (2.1, -1.0), (2.8, 0.0)):
        nuzzle_keys.append(
            (
                t,
                sit(
                    (0.04, 0.10 * ph, 0.12 * ph),
                    root=(-1.03, 0.0, 0.0),
                    spine_01=(0.03, 0.04 * ph, 0.0),
                    spine_02=(0.03, 0.03 * ph, 0.02 * ph),
                    ear_L_1=(0.0, -0.25 + 0.05 * ph, 0.0),
                    ear_R_1=(0.0, 0.25 - 0.05 * ph, 0.0),
                    antenna_1=(0.0, -0.08, 0.04 * ph),
                    antenna_2=(0.0, -0.12, 0.06 * ph),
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

    # sit_to_stand / stand_to_sit (1.1s)
    sit_stand_mid = between(
        0.0, 0.5, (0.0, 0.0, 0.0), root_override=(-0.52, 0.0, 0.0), x=0.0, y=0.06
    )
    clips["sit_to_stand"] = (
        dict(loop=False),
        [
            (0.0, SIT),
            (
                0.28,
                sit(
                    (0.06, 0.0, 0.0),
                    root=(-0.92, 0.0, 0.0),
                    root_scale=(1.02, 1.01, 0.97),
                ),
            ),
            (0.58, sit_stand_mid),
            (0.88, stand((-0.03, 0.0, 0.0), root_scale=(0.985, 0.99, 1.02))),
            (1.1, STAND),
        ],
    )
    clips["stand_to_sit"] = (
        dict(loop=False),
        list(
            reversed(
                [
                    (0.0, SIT),
                    (
                        0.28,
                        sit(
                            (0.06, 0.0, 0.0),
                            root=(-0.92, 0.0, 0.0),
                            root_scale=(1.02, 1.01, 0.97),
                        ),
                    ),
                    (0.58, sit_stand_mid),
                    (0.88, stand((-0.03, 0.0, 0.0), root_scale=(0.985, 0.99, 1.02))),
                    (1.1, STAND),
                ]
            )
        ),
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
                f"arm_{tag}_1": (swing - 0.10 * liftv, 0.10, 0.0),
                f"arm_{tag}_2": (0.35 * liftv + 0.10 * swing, 0.0, 0.0),
                f"hand_{tag}": (0.25 * liftv, 0.0, 0.0),
            }

        def leg_hind(tag, ph):
            swing = -amp * math.sin(ph) * 0.9
            liftv = lift * max(0.0, math.sin(ph + math.pi / 2))
            return {
                f"leg_{tag}_1": (swing + 0.10 * liftv, 0.06, 0.0),
                f"leg_{tag}_2": (0.40 * liftv - 0.1 * swing, 0.0, 0.0),
                f"foot_{tag}": (-0.25 * liftv, 0.0, 0.0),
            }

        over = {}
        over.update(leg_front("L", phL))
        over.update(leg_hind("R", phL))
        over.update(leg_front("R", phR))
        over.update(leg_hind("L", phR))
        bob = 0.008 * math.sin(2 * phase)
        p = with_head(
            merge(
                STAND,
                dict(
                    root_scale=(1.0, 1.0, 1.0 + 0.01 * math.sin(2 * phase)),
                    spine_01=(0.02 * math.sin(2 * phase), 0.04 * math.sin(phase), 0.0),
                    spine_02=(0.015 * math.sin(2 * phase), 0.03 * math.sin(phase), 0.0),
                    chest=(0.01 * math.sin(2 * phase), 0.02 * math.sin(phase), 0.0),
                    ear_L_1=(0.0, 0.06 * math.sin(phase), 0.0),
                    ear_R_1=(0.0, 0.06 * math.sin(phase), 0.0),
                    antenna_1=(0.0, 0.05 * math.sin(2 * phase), 0.02 * math.sin(phase)),
                    antenna_2=(0.0, 0.08 * math.sin(2 * phase), 0.03 * math.sin(phase)),
                    tail_1=(0.0, 0.0, 0.08 * math.sin(phase)),
                    tail_2=(0.0, 0.0, 0.12 * math.sin(phase)),
                    **over,
                ),
            ),
            (0.02 * math.sin(2 * phase), 0.0, 0.04 * math.sin(phase)),
        )
        return g(p)

    clips["walk_loop"] = (
        dict(loop=True),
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
        dict(loop=True),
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
        return g(p)

    for name, sgn in (("turn_left", -1.0), ("turn_right", 1.0)):
        clips[name] = (
            dict(loop=True),
            [
                (0.0, turn_pose(sgn, 0.0)),
                (0.2, turn_pose(sgn, math.pi / 2)),
                (0.4, turn_pose(sgn, math.pi)),
                (0.6, turn_pose(sgn, 3 * math.pi / 2)),
                (0.8, turn_pose(sgn, 2 * math.pi)),
            ],
        )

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
    # --- Pasada de asentamiento en suelo por frame (root loc Z) -------------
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
        rig.animation_data.action = action
        if hasattr(action, "slots") and action.slots:
            rig.animation_data.action_slot = action.slots[0]
        scene.frame_set(0)
        f0, f1 = map(int, action.frame_range)
        vals = []
        locs = []
        for fr in range(f0, f1 + 1):
            scene.frame_set(fr)
            bpy.context.view_layer.update()
            lo = min_z()
            vals.append(max(0.0, 0.003 - lo))
            locs.append(rig.pose.bones["root"].location.copy())
        if max(vals) > 1e-5:
            dil = [max(vals[max(0, i - 1): min(len(vals), i + 2)]) for i in range(len(vals))]
            corr = list(dil)
            for _ in range(3):
                nxt = []
                for i in range(len(corr)):
                    a = corr[max(0, i - 1)]
                    b = corr[i]
                    c = corr[min(len(corr) - 1, i + 1)]
                    nxt.append(max(vals[i], (a + 2 * b + c) / 4.0))
                corr = nxt
            if loop:
                corr[-1] = corr[0]
            for i, fr in enumerate(range(f0, f1 + 1)):
                scene.frame_set(fr)
                pb = rig.pose.bones["root"]
                pb.location = locs[i] + root_inv @ Vector((0.0, 0.0, corr[i]))
                pb.keyframe_insert("location", frame=fr, group="root")
            for fc in fcurves_of_action(action):
                if fc.data_path == 'pose.bones["root"].location':
                    for kp in fc.keyframe_points:
                        kp.interpolation = "LINEAR"
                    fc.update()
            print("V5 GROUND FIX", name, "max", round(max(vals), 4))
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
