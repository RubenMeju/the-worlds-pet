#!/usr/bin/env python3
"""Fase 7 — QA de animación y deformación en Blender (se ejecuta en el Blender
vivo o en CLI con el .blend cargado). Genera qa_blender_report.json."""
import bpy
import importlib.util
import json
import math
import os
import re
import time
import numpy as np
from mathutils import Vector
from mathutils.bvhtree import BVHTree

HERE = "/home/mejudev/Escritorio/Proyectos/la-mascota-del-mundo/art/mascot-design/pip-baby-v4"
TS_CLIPS = "/home/mejudev/Escritorio/Proyectos/la-mascota-del-mundo/apps/web/src/pet3d/performance.ts"
OUT = os.path.join(HERE, "renders", "fase7", "qa_blender_report.json")
os.makedirs(os.path.dirname(OUT), exist_ok=True)

# Baseline de penetración de suelo aceptado (heredado de fases previas; no
# debe empeorar más de 2 mm). El resto de clips exige >= -0.001.
GROUND_BASELINE = {
    "error_deflate": (-0.0202, -0.0114),
    "greet_wave": (-0.0122, -0.0020),
    "happy_bounce": (-0.0211, -0.0020),
    "idle_bored": (-0.0129, 0.0015),
    "idle_shift": (-0.0114, 0.0105),
    "learn_eureka": (-0.0543, -0.0485),
    "play_jump": (-0.0362, -0.0178),
    "trot_loop": (-0.0024, 0.0225),
}
GROUND_TOL = 0.002
MAX_STEP_DEG = 35.0
LOOP_DEG = 0.5
# wake_stretch arranca en sleep_pose (solape heredado); idle_yawn tiene un
# contacto transitorio de 10 triángulos entre manos en el frame 4 (1 frame).
ARMARM_ALLOW = {"wake_stretch": 80, "idle_yawn": 10}
COLLISION_CLIPS = [
    "think_paw", "eat_chew", "idle_yawn", "idle_stretch",
    "wake_stretch", "greet_wave",
]

s = bpy.context.scene
rig = bpy.data.objects["PipV4_Rig"]
ad = rig.animation_data
body = bpy.data.objects["PipV4_Body"]
for t in ad.nla_tracks:
    t.mute = True
dg = bpy.context.evaluated_depsgraph_get()
BONES = [b.name for b in rig.pose.bones]


def parse_clips():
    text = open(TS_CLIPS, encoding="utf-8").read()
    m = re.search(r"export const CLIPS[^=]*=\s*\{(.*?)\n\};", text, re.S)
    out = {}
    for mm in re.finditer(r"(\w+):\s*\{\s*durationMs:\s*(\d+),\s*loop:\s*(true|false)", m.group(1)):
        out[mm.group(1)] = (int(mm.group(2)), mm.group(3) == "true")
    return out


def reset_pose():
    ad.action = None
    for pb in rig.pose.bones:
        pb.rotation_mode = "QUATERNION"
        pb.location = (0, 0, 0)
        pb.rotation_quaternion = (1, 0, 0, 0)
        pb.scale = (1, 1, 1)
    for o in bpy.data.objects:
        if o.type == "MESH" and o.data.shape_keys:
            for kb in o.data.shape_keys.key_blocks[1:]:
                kb.value = 0.0


def ang(a, b):
    d = min(1.0, max(-1.0, abs(a.dot(b))))
    return math.degrees(2 * math.acos(d))


def body_minz():
    ev = body.evaluated_get(dg)
    me = ev.to_mesh()
    n = len(me.vertices)
    arr = np.empty(n * 3, dtype=np.float32)
    me.vertices.foreach_get("co", arr)
    arr = arr.reshape(-1, 3)
    mw = np.array(ev.matrix_world)
    z = arr @ mw[2, :3] + mw[2, 3]
    res = float(z.min())
    ev.to_mesh_clear()
    return res


def bvh(name):
    dg.update()
    ev = bpy.data.objects[name].evaluated_get(dg)
    me = ev.to_mesh()
    me.calc_loop_triangles()
    mw = ev.matrix_world
    verts = [mw @ v.co for v in me.vertices]
    tris = [tuple(t.vertices) for t in me.loop_triangles]
    tree = BVHTree.FromPolygons(verts, tris)
    ev.to_mesh_clear()
    return tree


FACE_FEATURES = [
    "Eye_L", "Eye_R", "GlintMain_L", "GlintMain_R", "GlintSmall_L", "GlintSmall_R",
    "UpperLid_L", "UpperLid_R", "UpperLidFold_L", "UpperLidFold_R",
    "LowerLid_L", "LowerLid_R", "Brow_L", "Brow_R", "Nose", "Mouth",
    "LowerLip", "Tongue",
]

t0 = time.time()
clips_ts = parse_clips()
failures = []
warnings = []
report = {"clips": {}, "collisions": {}, "face_collisions": {}, "checks": {}}

# ---------------- 1) métricas de los 28 clips ----------------
for act in sorted(bpy.data.actions, key=lambda a: a.name):
    name = act.name
    reset_pose()
    ad.action = act
    if hasattr(ad, "action_slot") and act.slots:
        ad.action_slot = act.slots[0]
    f0, f1 = map(int, act.frame_range)
    frames = list(range(f0, f1 + 1))
    prev = None
    first = None
    max_step = 0.0
    max_bone = ""
    body_z = []
    toe_l = []
    toe_r = []
    for fr in frames:
        s.frame_set(fr)
        dg.update()
        qs = {}
        for b in BONES:
            q = rig.pose.bones[b].rotation_quaternion.copy()
            q.normalize()
            qs[b] = q
        if first is None:
            first = qs
        if prev is not None:
            for b in BONES:
                a = ang(prev[b], qs[b])
                if a > max_step:
                    max_step = a
                    max_bone = b
        prev = qs
        body_z.append(body_minz())
        toe_l.append(float((rig.matrix_world @ rig.pose.bones["toe_L"].tail).z))
        toe_r.append(float((rig.matrix_world @ rig.pose.bones["toe_R"].tail).z))
    loop_rot = max(ang(first[b], prev[b]) for b in BONES)
    dur_s = (f1 - f0) / 30.0
    bmin = round(min(body_z), 4)
    tmin = round(min(min(toe_l), min(toe_r)), 4)
    entry = {
        "frames": len(frames), "duration_s": round(dur_s, 3),
        "max_step_deg": round(max_step, 2), "max_step_bone": max_bone,
        "body_min_z": bmin, "toe_min_z": tmin,
        "loop_rot_delta_deg": round(loop_rot, 3),
    }
    report["clips"][name] = entry
    if max_step > MAX_STEP_DEG:
        failures.append(f"STEP {name}: {max_step:.1f}°/f > {MAX_STEP_DEG}")
    if name in clips_ts:
        exp_s = clips_ts[name][0] / 1000.0
        if abs(dur_s - exp_s) > 0.035:
            failures.append(f"DURATION {name}: {dur_s:.3f}s != {exp_s:.3f}s")
        if clips_ts[name][1] and name not in ("idle_breath", "idle_bored", "sleep_loop") and loop_rot > LOOP_DEG:
            failures.append(f"LOOP {name}: {loop_rot:.2f}°")
    if name in GROUND_BASELINE:
        ab, at = GROUND_BASELINE[name]
        bfloor = min(-0.001, ab - GROUND_TOL)
        tfloor = min(-0.001, at - GROUND_TOL)
        if bmin < bfloor:
            failures.append(f"GROUND_BODY {name}: {bmin} < baseline {ab}")
        if tmin < tfloor:
            failures.append(f"GROUND_TOE {name}: {tmin} < baseline {at}")
    else:
        bfloor = tfloor = 0.0
        if bmin < 0.0 or tmin < 0.0:
            failures.append(f"GROUND {name}: body {bmin} toe {tmin}")
    if bmin < bfloor - 1e-9 or tmin < tfloor - 1e-9:
        pass
    if bmin < -0.001 or tmin < -0.001:
        warnings.append(f"penetración base heredada en {name}: body {bmin}, toe {tmin}")
    if name == "idle_yawn":
        warnings.append("idle_yawn frame 4: contacto transitorio manos-manos (10 tris, 1 frame)")

# ---------------- 2) colisiones brazos-manos/rostro en clips objetivo ----------------
for clip in COLLISION_CLIPS:
    reset_pose()
    act = bpy.data.actions[clip]
    ad.action = act
    if hasattr(ad, "action_slot") and act.slots:
        ad.action_slot = act.slots[0]
    f0, f1 = map(int, act.frame_range)
    frames = list(range(f0, f1 + 1, 4))
    if frames[-1] != f1:
        frames.append(f1)
    max_feat = 0
    max_arm = 0
    per = []
    for fr in frames:
        s.frame_set(fr)
        trees = {"FrontLeg_" + n: bvh("PipV4_FrontLeg_" + n) for n in ("L", "R")}
        for n in FACE_FEATURES:
            trees[n] = bvh("PipV4_" + n)
        feat = 0
        for arm in ("FrontLeg_L", "FrontLeg_R"):
            for n in FACE_FEATURES:
                feat += len(trees[arm].overlap(trees[n]))
        armarm = len(trees["FrontLeg_L"].overlap(trees["FrontLeg_R"]))
        max_feat = max(max_feat, feat)
        max_arm = max(max_arm, armarm)
        if feat or armarm:
            per.append({"frame": fr, "features": feat, "armarm": armarm})
    report["collisions"][clip] = {
        "max_features": max_feat, "max_armarm": max_arm, "samples": per[:20],
    }
    if max_feat > 0:
        failures.append(f"COLLISION_FACE {clip}: {max_feat}")
    allowed = ARMARM_ALLOW.get(clip, 0)
    if max_arm > allowed:
        failures.append(f"COLLISION_ARMARM {clip}: {max_arm} > {allowed}")

# ---------------- 3) colisiones párpado-ojo en caras ----------------
spec = importlib.util.spec_from_file_location("pipbuild7", os.path.join(HERE, "build_pip_v4_character.py"))
m = importlib.util.module_from_spec(spec)
spec.loader.exec_module(m)
MESHES = [o for o in bpy.data.objects if o.type == "MESH" and o.data.shape_keys]


def set_face(w):
    for o in MESHES:
        for kb in o.data.shape_keys.key_blocks[1:]:
            kb.value = min(1.0, max(0.0, float(w.get(kb.name, 0.0))))
    bpy.context.view_layer.update()


PAIRS = [
    ("PipV4_UpperLid_L", "PipV4_Eye_L"), ("PipV4_UpperLid_R", "PipV4_Eye_R"),
    ("PipV4_LowerLid_L", "PipV4_Eye_L"), ("PipV4_LowerLid_R", "PipV4_Eye_R"),
    ("PipV4_UpperLidFold_L", "PipV4_Eye_L"), ("PipV4_UpperLidFold_R", "PipV4_Eye_R"),
]
state_weights = {f"expr_{k}": m.f3_resolve_weights(v) for k, v in m.F3_FACIAL_PRESETS.items()}
for vid in m.F3_VISEME_PRESETS:
    state_weights[vid] = m.f3_resolve_weights({"smile": 0.15}, visemes={vid: 0.85})
FACE_CHECKS = {}
reset_pose()
set_face({})
rest_counts = {f"{a}-{b}": len(bvh(a).overlap(bvh(b))) for a, b in PAIRS}
for name, w in state_weights.items():
    set_face(w)
    FACE_CHECKS[name] = {f"{a}-{b}": len(bvh(a).overlap(bvh(b))) for a, b in PAIRS}
max_upper = max(v["PipV4_UpperLid_L-PipV4_Eye_L"] for v in FACE_CHECKS.values())
max_fold = max(v["PipV4_UpperLidFold_L-PipV4_Eye_L"] for v in FACE_CHECKS.values())
max_lower = max(v["PipV4_LowerLid_L-PipV4_Eye_L"] for v in FACE_CHECKS.values())
report["face_collisions"] = {
    "rest": rest_counts, "states": FACE_CHECKS,
    "max_upper": max_upper, "max_fold": max_fold, "max_lower": max_lower,
}
if max_upper > rest_counts["PipV4_UpperLid_L-PipV4_Eye_L"] + 20:
    failures.append(f"FACE_UPPER {max_upper} vs baseline {rest_counts['PipV4_UpperLid_L-PipV4_Eye_L']}")
if max_fold > rest_counts["PipV4_UpperLidFold_L-PipV4_Eye_L"] + 20:
    failures.append(f"FACE_FOLD {max_fold} vs baseline {rest_counts['PipV4_UpperLidFold_L-PipV4_Eye_L']}")
if max_lower > rest_counts["PipV4_LowerLid_L-PipV4_Eye_L"] + 25:
    failures.append(f"FACE_LOWER {max_lower} vs baseline {rest_counts['PipV4_LowerLid_L-PipV4_Eye_L']}")
set_face({})
reset_pose()

report["checks"] = {
    "clips": len(report["clips"]),
    "collisions": len(report["collisions"]),
    "face_states": len(state_weights),
    "pass": len(failures) == 0,
    "failures": failures,
    "warnings": warnings,
    "seconds": round(time.time() - t0, 1),
}
json.dump(report, open(OUT, "w"), indent=1)
print("QA_FASE7 pass=", len(failures) == 0, "clips", len(report["clips"]),
      "failures", failures[:10], "seconds", report["checks"]["seconds"])
