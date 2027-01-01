#!/usr/bin/env python3
"""Autoría V5.1: pasada de contacto y expresividad sobre el rig V5 final.

Uso:
    flatpak run org.blender.Blender -b -P art/mascot-design/pip-baby-v5/author_v51.py
    ... -- --out /ruta/pip_baby_v5_character_v51.blend

Lee `sources/pip_baby_v5_character.blend` (V5 final, 31 acciones importadas
del GLB golden) y aplica capas aditivas deterministas:

- Contacto: fija las cuatro patas al suelo (2 mm) en clips de pie; en
  `greet_wave` y `think_paw` fija solo las patas de apoyo.
- Expresividad: respiración/vida en idles, escucha, habla, comida y nuzzle;
  `think_paw` levanta de verdad la pata delantera derecha.
- Marcha/trote: añade traslación de cadena (treadmill) para que la pata en
  apoyo recorra una zancada real; las patas en vuelo conservan su elevación.

No cambia huesos, morphs, nombres ni número de clips. Es una herramienta de
autoría de una sola vez sobre V5 final: si el `.blend` ya tiene
`pip_anim_version == "5.1"` se niega a reaplicarla.
"""

import math
import os
import sys

import bpy
import numpy as np
from mathutils import Euler, Matrix, Vector

HERE = os.path.dirname(os.path.abspath(__file__))
SRC = os.path.join(HERE, "sources", "pip_baby_v5_character.blend")
DST = SRC
TAU = math.tau
FPS = 30
LEG_MESH = {
    "FL": "PipV5_FrontLeg_L",
    "FR": "PipV5_FrontLeg_R",
    "HL": "PipV5_HindLeg_L",
    "HR": "PipV5_HindLeg_R",
}
LEG_ROOT = {"FL": "shoulder_L", "FR": "shoulder_R", "HL": "leg_L_1", "HR": "leg_R_1"}
GROUND4 = {
    "idle_breath",
    "idle_bored",
    "stand_idle",
    "speaking_base",
    "listening_base",
    "eat_chew",
    "affection_nuzzle",
    "confused_hmm",
    "curious_tilt",
    "idle_look",
    "idle_sniff",
}
GROUND3 = {
    "greet_wave": {"FL", "HL", "HR"},
    "think_paw": {"FL", "HL", "HR"},
}
GAIT = {
    "walk_loop": 0.16,  # metros por paso (media zancada de cada pata)
    "trot_loop": 0.14,
}
# Grupo A (diagonal) en vuelo durante u<0.5; grupo B durante u>=0.5.
GAIT_A = {"FR", "HR"}
GAIT_B = {"FL", "HL"}


def parse_args(argv):
    args = argv[argv.index("--") + 1 :] if "--" in argv else []
    src, dst = SRC, DST
    if "--in" in args:
        src = os.path.abspath(args[args.index("--in") + 1])
    if "--out" in args:
        dst = os.path.abspath(args[args.index("--out") + 1])
    return src, dst


def smoothstep(a, b, x):
    if b <= a:
        return 1.0 if x >= b else 0.0
    t = max(0.0, min(1.0, (x - a) / (b - a)))
    return t * t * (3.0 - 2.0 * t)


def frame_u(f, f0, f1, loop):
    n = f1 - f0
    if n <= 0:
        return 0.0
    if loop:
        return ((f - f0) % n) / n
    return (f - f0) / n


def base_pose(rig):
    return {
        pb.name: (pb.location.copy(), pb.rotation_quaternion.copy(), pb.scale.copy())
        for pb in rig.pose.bones
    }


def restore_pose(rig, base):
    for pb in rig.pose.bones:
        loc, rot, scale = base[pb.name]
        pb.location = loc.copy()
        pb.rotation_quaternion = rot.copy()
        pb.scale = scale.copy()


def snapshot_action(scene, rig, act):
    ad = rig.animation_data
    ad.action = act
    try:
        ad.action_slot = act.slots[0]
    except Exception:
        pass
    f0, f1 = (int(round(x)) for x in act.frame_range)
    frames = {}
    for f in range(f0, f1 + 1):
        scene.frame_set(f)
        bpy.context.view_layer.update()
        frames[f] = base_pose(rig)
    return frames


def apply_rotations(rig, base, mods):
    """mods: {bone: (rx, ry, rz)} en grados, ejes mundo de reposo (XYZ)."""
    rest_q = {b.name: b.matrix_local.to_quaternion() for b in rig.data.bones}
    touched = []
    for name, (rx, ry, rz) in mods.items():
        if abs(rx) + abs(ry) + abs(rz) < 1e-9:
            continue
        pb = rig.pose.bones[name]
        q_world = Euler(tuple(math.radians(v) for v in (rx, ry, rz)), "XYZ").to_quaternion()
        q_local = rest_q[name].inverted() @ q_world @ rest_q[name]
        _, rot0, _ = base[name]
        pb.rotation_quaternion = rot0 @ q_local
        touched.append(name)
    return touched


def add_world_translation(rig, pb, base_loc, world_vec):
    """Suma un desplazamiento en ejes mundo al location local del hueso."""
    bone = pb.bone
    if pb.parent is not None:
        rest_rel = pb.parent.bone.matrix_local.inverted() @ bone.matrix_local
        M = pb.parent.matrix @ rest_rel
    else:
        M = bone.matrix_local.copy()
    delta_local = M.to_3x3().inverted() @ Vector(world_vec)
    pb.location = base_loc + delta_local


def set_world_translation(rig, pb, base_loc, world_vec):
    pb.location = base_loc.copy()
    add_world_translation(rig, pb, base_loc, world_vec)


def mesh_minz(ob, depsgraph):
    ev = ob.evaluated_get(depsgraph)
    me = ev.to_mesh()
    n = len(me.vertices)
    arr = np.empty(n * 3, dtype=np.float32)
    me.vertices.foreach_get("co", arr)
    arr = arr.reshape((n, 3))
    mw = np.array(ev.matrix_world, dtype=np.float64)
    z = arr[:, 0] * mw[2, 0] + arr[:, 1] * mw[2, 1] + arr[:, 2] * mw[2, 2] + mw[2, 3]
    mn = float(z.min())
    ev.to_mesh_clear()
    return mn


def leg_minz(scene, rig, legs):
    dg = bpy.context.evaluated_depsgraph_get()
    out = {}
    for key in legs:
        out[key] = mesh_minz(bpy.data.objects[LEG_MESH[key]], dg)
    return out


def ground_legs(scene, rig, base, leg_keys, target=0.002):
    """Traduce cada cadena de pata en Z mundo para dejar su malla a `target`."""
    for _ in range(3):
        bpy.context.view_layer.update()
        mins = leg_minz(scene, rig, leg_keys)
        for key in leg_keys:
            dz = target - mins[key]
            if abs(dz) < 1e-5:
                continue
            root = LEG_ROOT[key]
            pb = rig.pose.bones[root]
            add_world_translation(rig, pb, pb.location.copy(), (0.0, 0.0, dz))
    bpy.context.view_layer.update()


def rot_add(mods, bone, rx=0.0, ry=0.0, rz=0.0):
    a = mods.setdefault(bone, [0.0, 0.0, 0.0])
    a[0] += rx
    a[1] += ry
    a[2] += rz


# ---------------------------------------------------------------------------
# Capas por clip
# ---------------------------------------------------------------------------
def layers_for(act_name, u):
    """Devuelve (rot_mods, root_translation_world, gait_info|None)."""
    mods = {}
    root_t = [0.0, 0.0, 0.0]
    gait = None
    if act_name == "idle_breath":
        s = math.sin(TAU * u)
        # La base ya respira en fase con +X; se refuerza (no se cancela).
        rot_add(mods, "spine_01", rx=0.60 * s)
        rot_add(mods, "spine_02", rx=1.00 * s)
        rot_add(mods, "chest", rx=1.20 * s)
        rot_add(mods, "neck", rx=-0.60 * s)
        rot_add(mods, "head", rx=-0.50 * s)
        rot_add(mods, "ear_L_1", ry=-1.4 * s)
        rot_add(mods, "ear_R_1", ry=1.4 * s)
        rot_add(mods, "tail_1", rz=3.0 * s)
        rot_add(mods, "tail_2", rz=4.0 * math.sin(TAU * u - 0.45))
        rot_add(mods, "tail_3", rz=5.0 * math.sin(TAU * u - 0.9))
        root_t[2] += 0.004 * s
    elif act_name == "idle_bored":
        s = math.sin(TAU * u)
        rot_add(mods, "spine_02", rx=0.60 * s)
        rot_add(mods, "chest", rx=0.90 * s)
        rot_add(mods, "head", rx=-0.30 * s)
        rot_add(mods, "tail_1", rz=3.0 * s)
        rot_add(mods, "tail_2", rz=4.0 * math.sin(TAU * u - 0.5))
        rot_add(mods, "tail_3", rz=5.0 * math.sin(TAU * u - 1.0))
        root_t[2] += 0.003 * s
    elif act_name == "stand_idle":
        s = math.sin(TAU * u)
        rot_add(mods, "spine_02", rx=0.70 * s)
        rot_add(mods, "chest", rx=0.90 * s)
        rot_add(mods, "neck", rx=-0.50 * s)
        rot_add(mods, "head", rx=-0.40 * s)
        rot_add(mods, "ear_L_1", ry=-1.2 * s)
        rot_add(mods, "ear_R_1", ry=1.2 * s)
        rot_add(mods, "tail_1", rz=3.5 * s)
        rot_add(mods, "tail_2", rz=5.0 * math.sin(TAU * u - 0.5))
        rot_add(mods, "tail_3", rz=6.0 * math.sin(TAU * u - 1.0))
        root_t[2] += 0.004 * s
    elif act_name == "listening_base":
        s1 = math.sin(TAU * u)
        s2 = math.sin(TAU * u - 0.6)
        e = 0.5 - 0.5 * math.cos(TAU * u)
        rot_add(mods, "spine_02", ry=0.8 * s1)
        rot_add(mods, "chest", ry=1.2 * s1, rz=0.8 * s2, rx=-0.8 * e)
        rot_add(mods, "neck", ry=3.5 * s1, rz=2.5 * s2, rx=-1.2 * e)
        rot_add(mods, "head", ry=5.5 * s1, rz=4.0 * s2, rx=-1.8 * e)
        rot_add(mods, "ear_L_1", ry=-4.0 * e - 1.5 * s1)
        rot_add(mods, "ear_R_1", ry=4.0 * e + 1.5 * s1)
        rot_add(mods, "tail_1", rz=6.0 * s1)
        rot_add(mods, "tail_2", rz=8.0 * s2)
        rot_add(mods, "tail_3", rz=8.0 * math.sin(TAU * u - 1.2))
    elif act_name == "speaking_base":
        s = math.sin(TAU * u)
        b = math.sin(2.0 * TAU * u)
        rot_add(mods, "spine_02", rx=0.8 * b, ry=0.6 * s)
        rot_add(mods, "chest", rx=1.4 * b, ry=1.0 * s)
        rot_add(mods, "neck", rx=1.2 * b, rz=1.2 * s)
        rot_add(mods, "head", rx=2.2 * b + 0.6 * s, rz=2.0 * s, ry=1.2 * math.sin(2 * TAU * u - 0.5))
        rot_add(mods, "shoulder_L", rx=1.2 * b)
        rot_add(mods, "shoulder_R", rx=1.2 * b)
        rot_add(mods, "tail_1", rz=4.0 * s)
        rot_add(mods, "tail_2", rz=5.0 * math.sin(TAU * u - 0.5))
        root_t[2] += 0.004 * b
    elif act_name == "eat_chew":
        env = 0.5 - 0.5 * math.cos(TAU * u)
        chew = math.sin(4.0 * TAU * u)
        rot_add(mods, "spine_02", rx=1.4 * env)
        rot_add(mods, "chest", rx=2.2 * env + 0.6 * chew)
        rot_add(mods, "neck", rx=3.8 * env + 1.3 * chew)
        rot_add(mods, "head", rx=8.5 * env + 2.8 * chew)
        rot_add(mods, "shoulder_L", rx=-1.2 * env)
        rot_add(mods, "shoulder_R", rx=-1.2 * env)
        rot_add(mods, "tail_1", rz=4.0 * math.sin(TAU * u))
        rot_add(mods, "tail_2", rz=5.0 * math.sin(TAU * u - 0.5))
        root_t[2] += -0.005 * env
    elif act_name == "affection_nuzzle":
        env = math.sin(math.pi * u) ** 2
        rot_add(mods, "hips", ry=1.5 * env)
        rot_add(mods, "spine_01", ry=2.0 * env, rz=1.5 * env)
        rot_add(mods, "spine_02", ry=2.5 * env, rz=2.0 * env, rx=1.5 * env)
        rot_add(mods, "chest", ry=2.0 * env, rz=2.5 * env, rx=2.0 * env)
        rot_add(mods, "neck", ry=5.0 * env, rz=5.0 * env, rx=3.0 * env)
        rot_add(mods, "head", ry=12.0 * env, rz=10.0 * env, rx=6.0 * env)
        rot_add(mods, "ear_L_1", ry=2.5 * env)
        rot_add(mods, "ear_R_1", ry=-2.5 * env)
        rot_add(mods, "tail_1", rz=7.0 * math.sin(2 * TAU * u), rx=3.0 * env)
        rot_add(mods, "tail_2", rz=9.0 * math.sin(2 * TAU * u - 0.4), rx=3.0 * env)
        rot_add(mods, "tail_3", rz=9.0 * math.sin(2 * TAU * u - 0.8))
    elif act_name == "think_paw":
        env = smoothstep(0.0, 0.20, u) * (1.0 - smoothstep(0.78, 1.0, u))
        bob = math.sin(2.0 * TAU * u) * env
        rot_add(mods, "shoulder_R", rx=-12.0 * env, ry=10.0 * env)
        rot_add(mods, "arm_R_1", rx=-78.0 * env + 1.5 * bob, ry=-30.0 * env)
        rot_add(mods, "arm_R_2", rx=-28.0 * env - 3.0 * bob, ry=-15.0 * env)
        rot_add(mods, "hand_R", rx=-8.0 * env)
        rot_add(mods, "spine_02", ry=-1.0 * env)
        rot_add(mods, "chest", ry=-1.5 * env, rz=-1.0 * env)
        rot_add(mods, "neck", ry=-4.0 * env, rz=-2.5 * env)
        rot_add(mods, "head", ry=-7.0 * env, rz=-4.0 * env, rx=-1.5 * env)
    elif act_name in GAIT:
        stride = GAIT[act_name]
        for key in ("FL", "FR", "HL", "HR"):
            if key in GAIT_A:
                if u < 0.5:  # vuelo
                    p = u / 0.5
                    off_y = (stride / 2.0) * math.cos(math.pi * p)
                    swing = True
                else:  # apoyo
                    p = (u - 0.5) / 0.5
                    off_y = -stride / 2.0 + stride * p
                    swing = False
            else:
                if u < 0.5:  # apoyo
                    p = u / 0.5
                    off_y = -stride / 2.0 + stride * p
                    swing = False
                else:  # vuelo
                    p = (u - 0.5) / 0.5
                    off_y = (stride / 2.0) * math.cos(math.pi * p)
                    swing = True
            gait = gait or {}
            gait[key] = {"swing": swing, "off_y": off_y, "swing_p": p if swing else None}
    return mods, root_t, gait


def process_clip(scene, rig, act, name):
    f0, f1 = (int(round(x)) for x in act.frame_range)
    loop = name in {
        "idle_breath", "idle_bored", "stand_idle", "speaking_base", "listening_base",
        "eat_chew", "affection_nuzzle", "think_paw", "walk_loop", "trot_loop",
    }
    frames = snapshot_action(scene, rig, act)
    ad = rig.animation_data
    ad.action = act
    try:
        ad.action_slot = act.slots[0]
    except Exception:
        pass
    for f in range(f0, f1 + 1):
        base = frames[f]
        u = frame_u(f, f0, f1, loop)
        mods, root_t, gait = layers_for(name, u)
        scene.frame_set(f)
        bpy.context.view_layer.update()
        restore_pose(rig, base)
        touched_rot = set(apply_rotations(rig, base, mods))
        bpy.context.view_layer.update()
        # raíz: traslación mundo adicional
        touched_loc = set()
        if any(abs(v) > 1e-9 for v in root_t):
            pb = rig.pose.bones["root"]
            add_world_translation(rig, pb, base["root"][0], root_t)
            touched_loc.add("root")
        # marcha: trasladar cadenas en Y y fijar al suelo las patas en apoyo
        if gait:
            for key, info in gait.items():
                pb = rig.pose.bones[LEG_ROOT[key]]
                add_world_translation(rig, pb, base[LEG_ROOT[key]][0], (0.0, info["off_y"], 0.0))
                touched_loc.add(LEG_ROOT[key])
                if info["swing"] and info["swing_p"] is not None:
                    # pequeño curl de dedos durante el vuelo
                    s = math.sin(math.pi * info["swing_p"])
                    if key == "FR":
                        rot_add(mods, "finger_R", rx=-8.0 * s)
                        rot_add(mods, "finger_R_in", rx=-5.0 * s)
                        rot_add(mods, "finger_R_out", rx=-5.0 * s)
                    elif key == "FL":
                        rot_add(mods, "finger_L", rx=-8.0 * s)
                        rot_add(mods, "finger_L_in", rx=-5.0 * s)
                        rot_add(mods, "finger_L_out", rx=-5.0 * s)
                    elif key == "HR":
                        rot_add(mods, "toe_R", rx=-8.0 * s)
                        rot_add(mods, "toe_R_in", rx=-5.0 * s)
                        rot_add(mods, "toe_R_out", rx=-5.0 * s)
                    elif key == "HL":
                        rot_add(mods, "toe_L", rx=-8.0 * s)
                        rot_add(mods, "toe_L_in", rx=-5.0 * s)
                        rot_add(mods, "toe_L_out", rx=-5.0 * s)
            # reaplicar rotaciones de dedos si se añadieron
            if any(k.startswith(("finger_", "toe_")) for k in mods):
                for k in list(mods):
                    if k.startswith(("finger_", "toe_")):
                        pb = rig.pose.bones[k]
                        rest_q = rig.data.bones[k].matrix_local.to_quaternion()
                        q_local = rest_q.inverted() @ Euler(tuple(math.radians(v) for v in mods[k]), "XYZ").to_quaternion() @ rest_q
                        pb.rotation_quaternion = base[k][1] @ q_local
                        touched_rot.add(k)
            # grounding de patas en apoyo (y de todas si el clip es GROUND4)
            stance = [k for k, info in gait.items() if not info["swing"]]
            bpy.context.view_layer.update()
            ground_legs(scene, rig, base, stance)
            for k in stance:
                touched_loc.add(LEG_ROOT[k])
        else:
            if name in GROUND4:
                bpy.context.view_layer.update()
                ground_legs(scene, rig, base, list(LEG_MESH))
                touched_loc.update(LEG_ROOT.values())
            elif name in GROUND3:
                bpy.context.view_layer.update()
                ground_legs(scene, rig, base, sorted(GROUND3[name]))
                touched_loc.update(LEG_ROOT[k] for k in GROUND3[name])
        # insertar claves en los canales tocados
        for bname in sorted(touched_rot):
            rig.pose.bones[bname].keyframe_insert("rotation_quaternion", frame=f, group=bname)
        for bname in sorted(touched_loc):
            rig.pose.bones[bname].keyframe_insert("location", frame=f, group=bname)
    # restaurar pose neutra
    ad.action = None
    for pb in rig.pose.bones:
        pb.location = (0, 0, 0)
        pb.rotation_quaternion = (1, 0, 0, 0)
        pb.scale = (1, 1, 1)
    print("V51 CLIP", name, "frames", f0, f1, "loop", loop)


def main():
    src, dst = parse_args(sys.argv)
    bpy.ops.wm.open_mainfile(filepath=src)
    scene = bpy.context.scene
    scene.render.fps = FPS
    scene.render.fps_base = 1.0
    if str(scene.get("pip_anim_version", "")) == "5.1":
        print("V51 ALREADY 5.1: nothing to do")
        return
    rig = bpy.data.objects["PipV5_Rig"]
    ad = rig.animation_data
    for tr in ad.nla_tracks:
        tr.mute = True
    ad.action = None
    targets = sorted(set(GROUND4) | set(GROUND3) | set(GAIT))
    for name in targets:
        act = bpy.data.actions.get(name)
        if act is None:
            raise RuntimeError(f"falta acción {name}")
        process_clip(scene, rig, act, name)
    # Reconstruir pistas NLA (las acciones no cambian de nombre)
    scene["pip_anim_version"] = "5.1"
    scene.frame_set(0)
    bpy.ops.wm.save_as_mainfile(filepath=dst)
    print("V51 SAVED", dst)


if __name__ == "__main__":
    main()
