#!/usr/bin/env python3
"""QA de Pip V9 dentro de Blender (contacto real, penetración, bucles, pasos).

Uso:
  flatpak run org.blender.Blender -b --python \
      art/mascot-design/pip-baby-v9/qa_v9.py

Mide sobre la malla evaluada en cada frame de cada acción:
- `contact_gap`: cuánto se separa del suelo la región de apoyo del clip
  (patas para clips de pie; patas + grupa + torso para sentada/tumbado).
- `min_all_z`: ningún vértice de ninguna malla debe atravesar el suelo.
- `loop_delta_deg`: clips en bucle cierran con la misma pose.
- `max_step_deg`: salto máximo de cualquier hueso entre frames consecutivos.
- Comprobaciones específicas: `sleep_loop` de lado (cuerpo atravesado con la
  cabeza a la izquierda, cuatro patas y panza apoyadas, cabeza descansando
  sobre las patas delanteras); sentada con las patas delanteras plantadas.

Escribe `qa_v9_report.json` junto al script y sale con código 1 si falla.
"""

import json
import math
import os
import sys

import bpy
import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
BLEND = os.path.join(HERE, "sources", "pip_baby_v9_character.blend")
OUT = os.path.join(HERE, "qa", "qa_v9_report.json")
FPS = 30
STUDIO = {"PipV4_Backdrop", "PipV4_Stage"}

# Reglas V5.1/V6: contacto por pata, marcha con despegue real y gestos legibles.
BODY = "PipV9_Body"
LEG_OBJ = {
    "front_L": BODY,
    "front_R": BODY,
    "hind_L": BODY,
    "hind_R": BODY,
}
GROUND_ALL = {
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
GROUND_SUPPORT = {
    "greet_wave": ("front_L", "hind_L", "hind_R"),
    "think_paw": ("front_L", "hind_L", "hind_R"),
}
GAIT_RULES = {
    # clip: (despegue mínimo delanteras, despegue mínimo traseras)
    "walk_loop": (0.060, 0.045),
    "trot_loop": (0.060, 0.045),
}
MOTION_RULES = {
    # clip: {hueso: rango angular mínimo (grados) respecto al primer frame}
    "idle_breath": {"chest": 1.2},
    "idle_bored": {"chest": 0.7},
    "stand_idle": {"chest": 1.0},
    "listening_base": {"head": 6.0},
    "speaking_base": {"head": 3.0},
    "eat_chew": {"head": 8.0},
    "affection_nuzzle": {"head": 10.0},
    "think_paw": {"arm_R_1": 40.0},
}


def main():
    bpy.ops.wm.open_mainfile(filepath=BLEND)
    scene = bpy.context.scene
    scene.render.fps = FPS
    rig = bpy.data.objects["PipV5_Rig"]
    meshes = [
        ob
        for ob in bpy.data.objects
        if ob.type == "MESH"
        and ob.name not in STUDIO
        and (
            ob.name.startswith("PipV9_")
            or ob.name.startswith("PipV5_")
            or ob.name.startswith("PipV4_")
        )
    ]

    def dominant_groups(ob):
        names = [vg.name for vg in ob.vertex_groups]
        out = [""] * len(ob.data.vertices)
        for v in ob.data.vertices:
            best = ""
            bw = -1.0
            for g in v.groups:
                if g.weight > bw:
                    bw = g.weight
                    best = names[g.group]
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

    sup = {
        "front_L": subset(
            [BODY], {"hand_L", "finger_L", "finger_L_in", "finger_L_out"}
        ),
        "front_R": subset(
            [BODY], {"hand_R", "finger_R", "finger_R_in", "finger_R_out"}
        ),
        "hind_L": subset([BODY], {"foot_L", "toe_L", "toe_L_in", "toe_L_out"}),
        "hind_R": subset([BODY], {"foot_R", "toe_R", "toe_R_in", "toe_R_out"}),
        "haunch_L": subset([BODY], {"leg_L_1", "leg_L_2", "foot_L"}),
        "haunch_R": subset([BODY], {"leg_R_1", "leg_R_2", "foot_R"}),
        "torso": subset([BODY], {"hips", "spine_01", "spine_02", "chest"}),
    }
    sup["paws"] = sup["front_L"] + sup["front_R"] + sup["hind_L"] + sup["hind_R"]
    sup["sit"] = sup["paws"] + sup["haunch_L"] + sup["haunch_R"] + sup["torso"]
    sup["lie"] = sup["sit"]

    def minz(groups):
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

    all_groups = [
        (ob, np.arange(len(ob.data.vertices), dtype=np.int32)) for ob in meshes
    ]
    leg_groups = {
        "front_L": subset(
            [BODY], {"hand_L", "finger_L", "finger_L_in", "finger_L_out"}
        ),
        "front_R": subset(
            [BODY], {"hand_R", "finger_R", "finger_R_in", "finger_R_out"}
        ),
        "hind_L": subset([BODY], {"foot_L", "toe_L", "toe_L_in", "toe_L_out"}),
        "hind_R": subset([BODY], {"foot_R", "toe_R", "toe_R_in", "toe_R_out"}),
    }

    support_by_clip = {
        "sit_idle": "sit",
        "sit_to_stand": "sit",
        "stand_to_sit": "sit",
        "sleep_enter": "lie",
        "sleep_loop": "lie",
        "wake_stretch": "lie",
    }
    airborne_clips = {"happy_bounce", "learn_eureka", "play_jump"}

    failures = []
    report = {"clips": {}, "failures": failures}
    actions = {a.name: a for a in bpy.data.actions}
    for name in sorted(actions):
        action = actions[name]
        if name.startswith("face_") or name.startswith("viseme_"):
            continue
        key = support_by_clip.get(name, "paws")
        groups = sup[key]
        airborne = name in airborne_clips
        rig.animation_data.action = action
        if hasattr(action, "slots") and action.slots:
            rig.animation_data.action_slot = action.slots[0]
        f0, f1 = map(int, action.frame_range)
        scene.frame_set(f0)
        bpy.context.view_layer.update()
        dur = (f1 - f0) / FPS
        # keep only frames within declared duration (skips trailing sample)
        nframes = int(round(dur * FPS)) + 1
        f1 = f0 + nframes - 1
        prev_q = {}
        prev_root = None
        max_step = 0.0
        max_step_bone = ""
        max_gap = 0.0
        max_gap_frame = f0
        min_all = 1e9
        min_parts = {}
        leg_min = {k: 1e9 for k in leg_groups}
        leg_max = {k: -1e9 for k in leg_groups}
        motion_ranges = {k: 0.0 for k in MOTION_RULES.get(name, {})}
        motion_ref = None
        frames_out = []
        for fr in range(f0, f1 + 1):
            scene.frame_set(fr)
            bpy.context.view_layer.update()
            gz = minz(groups)
            az = minz(all_groups)
            min_all = min(min_all, az)
            if gz > max_gap:
                max_gap = gz
                max_gap_frame = fr
            for lk, lg in leg_groups.items():
                lz = minz(lg)
                leg_min[lk] = min(leg_min[lk], lz)
                leg_max[lk] = max(leg_max[lk], lz)
            if name == "sleep_loop":
                for part in ("front_L", "front_R", "hind_L", "hind_R", "torso"):
                    pz = minz(sup[part])
                    min_parts[part] = min(min_parts.get(part, 1e9), pz)
            q = {
                pb.name: (pb.rotation_quaternion.normalized(), pb.location.copy())
                for pb in rig.pose.bones
            }
            if motion_ranges:
                if motion_ref is None:
                    motion_ref = {b: q[b][0].copy() for b in motion_ranges}
                for b in motion_ranges:
                    dot = abs(max(-1.0, min(1.0, q[b][0].dot(motion_ref[b]))))
                    ang = math.degrees(2.0 * math.acos(dot))
                    motion_ranges[b] = max(motion_ranges[b], ang)
            for pb_name, (qq, loc) in q.items():
                if pb_name in prev_q:
                    pqq, ploc = prev_q[pb_name]
                    dot = abs(max(-1.0, min(1.0, qq.dot(pqq))))
                    ang = math.degrees(2.0 * math.acos(dot))
                    if ang > max_step:
                        max_step = ang
                        max_step_bone = pb_name
            prev_q = q
            if prev_root is not None:
                pass
            prev_root = q["root"][1].copy()
            frames_out.append((fr, gz, az))
        loop_delta = 0.0
        if name in {
            "idle_breath",
            "idle_bored",
            "think_paw",
            "speaking_base",
            "listening_base",
            "sleep_loop",
            "eat_chew",
            "play_jump",
            "affection_nuzzle",
            "stand_idle",
            "sit_idle",
            "walk_loop",
            "trot_loop",
            "turn_left",
            "turn_right",
        }:
            scene.frame_set(f0)
            bpy.context.view_layer.update()
            q0 = {pb.name: pb.rotation_quaternion.normalized() for pb in rig.pose.bones}
            scene.frame_set(f1)
            bpy.context.view_layer.update()
            for pb in rig.pose.bones:
                q1 = pb.rotation_quaternion.normalized()
                dot = abs(max(-1.0, min(1.0, q1.dot(q0[pb.name]))))
                loop_delta = max(loop_delta, math.degrees(2.0 * math.acos(dot)))
        # Dormir de lado (Fase 16): cuerpo atravesado (cabeza a la izquierda) y
        # cabeza apoyada sobre las patas delanteras.
        sleep_info = {}
        if name in ("sleep_loop", "sleep_enter", "wake_stretch"):
            scene.frame_set(f1 if name == "sleep_enter" else f0)
            bpy.context.view_layer.update()
            hips_p = (rig.matrix_world @ rig.pose.bones["hips"].matrix).decompose()[0]
            chest_p = (rig.matrix_world @ rig.pose.bones["chest"].matrix).decompose()[0]
            dv = chest_p - hips_p
            sleep_info["body_angle_deg"] = round(
                math.degrees(math.atan2(dv.y, dv.x)), 1
            )
            head_ob = bpy.data.objects["PipV4_Head"]
            head_all = [
                (head_ob, np.arange(len(head_ob.data.vertices), dtype=np.int32))
            ]
            sleep_info["head_min_z"] = round(minz(head_all), 4)
            dg = bpy.context.evaluated_depsgraph_get()
            dg.update()
            from mathutils.bvhtree import BVHTree

            def bvh(nm, bones=None):
                ev = bpy.data.objects[nm].evaluated_get(dg)
                me = ev.to_mesh()
                if bones is None:
                    vs = [tuple(ev.matrix_world @ v.co) for v in me.vertices]
                    ps = [tuple(p.vertices) for p in me.polygons]
                else:
                    keep = {i for i, b in enumerate(dom[nm]) if b in bones}
                    vs = [tuple(ev.matrix_world @ v.co) for v in me.vertices]
                    ps = [
                        tuple(p.vertices)
                        for p in me.polygons
                        if all(i in keep for i in p.vertices)
                    ]
                ev.to_mesh_clear()
                return BVHTree.FromPolygons(vs, ps)

            ev = head_ob.evaluated_get(dg)
            hme = ev.to_mesh()
            hvs = [tuple(ev.matrix_world @ v.co) for v in hme.vertices]
            ev.to_mesh_clear()
            hvs.sort(key=lambda p: p[2])
            trees = [
                bvh(BODY, {"hand_L", "finger_L", "finger_L_in", "finger_L_out"}),
                bvh(BODY, {"hand_R", "finger_R", "finger_R_in", "finger_R_out"}),
            ]
            gap = min(
                (tr.find_nearest(p)[3] for p in hvs[:400] for tr in trees),
                default=9.9,
            )
            sleep_info["head_paw_gap"] = round(float(gap), 4)
            if name == "sleep_loop":
                if abs(sleep_info["body_angle_deg"]) < 150.0:
                    failures.append(
                        f"sleep_loop: cuerpo sin atravesar ({sleep_info['body_angle_deg']}°)"
                    )
                if sleep_info["head_min_z"] > 0.27:
                    failures.append(
                        f"sleep_loop: cabeza alta (z {sleep_info['head_min_z']})"
                    )
                if sleep_info["head_paw_gap"] > 0.05:
                    failures.append(
                        f"sleep_loop: cabeza no descansa en las patas ({sleep_info['head_paw_gap']})"
                    )

        entry = {
            "frames": frames_out,
            "duration_s": round(dur, 3),
            "support": key,
            "max_contact_gap": round(max_gap, 4),
            "max_contact_gap_frame": max_gap_frame,
            "min_all_z": round(min_all, 4),
            "max_step_deg": round(max_step, 2),
            "max_step_bone": max_step_bone,
            "loop_delta_deg": round(loop_delta, 2),
            "min_parts_z": {k: round(v, 4) for k, v in min_parts.items()},
            "leg_min_z": {k: round(v, 4) for k, v in leg_min.items()},
            "leg_max_z": {k: round(v, 4) for k, v in leg_max.items()},
            "motion_deg": {k: round(v, 2) for k, v in motion_ranges.items()},
            **sleep_info,
        }
        # V5.1: contacto real por pata (no basta con que una pata toque).
        support_legs = None
        if name in GROUND_ALL:
            support_legs = tuple(leg_groups)
        elif name in GROUND_SUPPORT:
            support_legs = GROUND_SUPPORT[name]
        if support_legs:
            for lk in support_legs:
                if leg_max[lk] > 0.006:
                    failures.append(f"{name}: {lk} flotando (max z {leg_max[lk]:.4f})")
        if name == "think_paw" and leg_max["front_R"] < 0.20:
            failures.append(
                f"think_paw: pata delantera derecha no se levanta (max z {leg_max['front_R']:.3f})"
            )
        if name == "greet_wave" and leg_max["front_R"] < 0.20:
            failures.append(
                f"greet_wave: pata delantera derecha no saluda (max z {leg_max['front_R']:.3f})"
            )
        if name in GAIT_RULES:
            lift_front, lift_hind = GAIT_RULES[name]
            for lk in ("front_L", "front_R"):
                if leg_max[lk] < lift_front:
                    failures.append(
                        f"{name}: {lk} sin despegue ({leg_max[lk]:.3f} < {lift_front})"
                    )
            for lk in ("hind_L", "hind_R"):
                if leg_max[lk] < lift_hind:
                    failures.append(
                        f"{name}: {lk} sin despegue ({leg_max[lk]:.3f} < {lift_hind})"
                    )
            for lk in leg_groups:
                if leg_min[lk] > 0.006:
                    failures.append(
                        f"{name}: {lk} no apoya en la zancada (min z {leg_min[lk]:.4f})"
                    )
        for bone, minimum in MOTION_RULES.get(name, {}).items():
            if motion_ranges[bone] < minimum:
                failures.append(
                    f"{name}: gesto plano en {bone} ({motion_ranges[bone]:.1f}° < {minimum}°)"
                )
        if not airborne and max_gap > 0.012:
            failures.append(
                f"{name}: apoyo flotando {max_gap:.4f} en frame {max_gap_frame}"
            )
        if min_all < -0.008:
            failures.append(f"{name}: penetración de suelo {min_all:.4f}")
        if loop_delta > 1.0:
            failures.append(f"{name}: bucle abierto {loop_delta:.2f}°")
        if max_step > 40.0:
            failures.append(f"{name}: paso brusco {max_step:.1f}° en {max_step_bone}")
        if name == "sleep_loop":
            for part in ("front_L", "front_R", "hind_L", "hind_R", "torso"):
                if min_parts[part] > 0.04:
                    failures.append(
                        f"sleep_loop: {part} levantada (min z {min_parts[part]:.3f})"
                    )
        if name in ("sit_to_stand", "stand_to_sit", "sit_idle"):
            scene.frame_set(f0 if name == "stand_to_sit" else f1)
            bpy.context.view_layer.update()
            for part in ("front_L", "front_R"):
                pz = minz(sup[part])
                if abs(pz - 0.003) > 0.03:
                    failures.append(
                        f"{name}: pata delantera {part} no apoyada en sentada ({pz:.3f})"
                    )
        report["clips"][name] = entry

    # Informe compacto: sin el array de frames por clip (se regenera)
    compact = {
        "clips": {
            k: {kk: vv for kk, vv in v.items() if kk != "frames"}
            for k, v in report["clips"].items()
        },
        "failures": failures,
    }
    with open(OUT, "w", encoding="utf-8") as fh:
        json.dump(compact, fh, indent=1, ensure_ascii=False, sort_keys=True)
    print("QA_CLIPS", len(compact["clips"]))
    for f in failures:
        print("QA_FAIL", f)
    print("QA_DONE", "OK" if not failures else "FAIL")
    return 0 if not failures else 1


if __name__ == "__main__":
    code = main()
    if code:
        sys.exit(code)
