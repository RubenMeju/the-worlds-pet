#!/usr/bin/env python3
"""Pip V4 production character rig: body skeleton, weights, full facial rig and
animation clips, exported to GLB for the Three.js runtime.

Se ejecuta en el Blender vivo vía MCP (o desde CLI):
    exec(compile(open(path).read(), path, "exec"), {"__name__": "__main__", "__file__": path})

Entrada: `pip_baby_v4_rig.blend` (copia de trabajo; no se sobrescribe).
Salidas:
  - `pip_baby_v4_character.blend`
  - `pip_baby_v4_rig.glb` (sobrescribe el GLB del rig con piel + clips)
  - `renders/v4_anim/*.png` (hojas de verificación)

Diseño:
  - Esqueleto (33 huesos): root/hips/spine/chest/neck/head, orejas (2),
    antena (3 + orbe), cola (3), bufanda (3), brazos (hombro-codo-mano),
    y piernas (muslo-caña-pie-puntera) con reparto de pesos en Body y clips
    bípedos autorados con IK analítico de pierna.
  - Morphs nuevos: joy, perk, droop, yawn; `smile` también mueve el párpado
    inferior; mirada ampliada a ±18° horiz / ±13° vert.
  - Pesos reproducibles (rígidos para cara, suaves por segmento para cadenas,
    gradiente por altura para el torso).
  - Clips: poses clave autorales (Bezier auto-clamped) exportados como acciones
    NLA; solo canales de huesos (la cara y el lip-sync los superpone el runtime).
"""

import math
import os
import sys

import bpy
from mathutils import Euler, Quaternion, Vector

HERE = (
    os.path.dirname(os.path.abspath(__file__))
    if "__file__" in globals()
    and os.path.isdir(os.path.dirname(os.path.abspath(__file__)))
    else "/home/mejudev/Escritorio/Proyectos/la-mascota-del-mundo/art/mascot-design/pip-baby-v4"
)
if HERE not in sys.path:
    sys.path.insert(0, HERE)

import add_pip_baby_v4_rig as rigmod  # noqa: E402  (helpers y constantes del rig facial)

PREFIX = "PipV4_"
SCENE_NAME = "Pip_V4"
BASE_BLEND = os.path.join(HERE, "pip_baby_v4_rig.blend")
OUT_BLEND = os.path.join(HERE, "pip_baby_v4_character.blend")
OUT_GLB = os.path.join(HERE, "pip_baby_v4_rig.glb")
RENDERS = os.path.join(HERE, "renders", "v4_anim")

STUDIO_OBJECTS = {"PipV4_Backdrop", "PipV4_Stage"}

# ---------------------------------------------------------------------------
# Morphs canónicos completos (docs/architecture/pet-gestures.md)
# ---------------------------------------------------------------------------
GAZE_ANGLES = {
    "gaze_left": (0.0, math.radians(18.0)),
    "gaze_right": (0.0, math.radians(-18.0)),
    "gaze_up": (math.radians(-13.0), 0.0),
    "gaze_down": (math.radians(13.0), 0.0),
}

# ---------------------------------------------------------------------------
# Esqueleto (coordenadas Blender: X derecha/izquierda, -Y frontal, Z arriba)
# ---------------------------------------------------------------------------
BONE_DEFS = [
    # nombre, head, tail, padre, conectado
    ("root", (0.0, 0.0, 0.0), (0.0, 0.0, 0.12), None, False),
    ("hips", (0.0, 0.0, 0.10), (0.0, 0.0, 0.28), "root", False),
    ("spine", (0.0, 0.0, 0.28), (0.0, 0.0, 0.42), "hips", True),
    ("chest", (0.0, 0.0, 0.42), (0.0, 0.0, 0.50), "spine", True),
    ("neck", (0.0, 0.0, 0.50), (0.0, 0.0, 0.56), "chest", True),
    ("head", (0.0, 0.0, 0.56), (0.0, 0.0, 0.98), "neck", True),
    # Orejas (cadena de 2 por lado)
    ("ear_L_1", (0.20, 0.00, 0.86), (0.40, 0.01, 0.81), "head", False),
    ("ear_L_2", (0.40, 0.01, 0.81), (0.66, 0.01, 0.58), "ear_L_1", True),
    ("ear_R_1", (-0.20, 0.00, 0.86), (-0.40, 0.01, 0.81), "head", False),
    ("ear_R_2", (-0.40, 0.01, 0.81), (-0.66, 0.01, 0.58), "ear_R_1", True),
    # Antena + orbe
    ("antenna_1", (-0.005, 0.010, 0.985), (0.075, 0.020, 1.120), "head", False),
    ("antenna_2", (0.075, 0.020, 1.120), (0.185, 0.008, 1.255), "antenna_1", True),
    ("antenna_3", (0.185, 0.008, 1.255), (0.275, 0.000, 1.176), "antenna_2", True),
    # Cola
    ("tail_1", (-0.035, 0.11, 0.19), (-0.14, 0.17, 0.25), "hips", False),
    ("tail_2", (-0.14, 0.17, 0.25), (-0.29, 0.20, 0.35), "tail_1", True),
    ("tail_3", (-0.29, 0.20, 0.35), (-0.48, 0.17, 0.46), "tail_2", True),
    # Bufanda (extremo colgante + flecos)
    ("scarf_1", (0.150, -0.210, 0.52), (0.155, -0.220, 0.40), "chest", False),
    ("scarf_2", (0.155, -0.220, 0.40), (0.170, -0.215, 0.28), "scarf_1", True),
    ("scarf_3", (0.170, -0.215, 0.28), (0.180, -0.210, 0.13), "scarf_2", True),
    # Patas delanteras
    ("arm_L_1", (0.115, -0.040, 0.50), (0.115, -0.110, 0.30), "chest", False),
    ("arm_L_2", (0.115, -0.110, 0.30), (0.115, -0.170, 0.04), "arm_L_1", True),
    ("hand_L", (0.115, -0.170, 0.04), (0.115, -0.270, 0.03), "arm_L_2", True),
    ("arm_R_1", (-0.115, -0.040, 0.50), (-0.115, -0.110, 0.30), "chest", False),
    ("arm_R_2", (-0.115, -0.110, 0.30), (-0.115, -0.170, 0.04), "arm_R_1", True),
    ("hand_R", (-0.115, -0.170, 0.04), (-0.115, -0.270, 0.03), "arm_R_2", True),
    # Twist/roll helpers de hombro (hijos del mismo padre, media rotación)
    ("arm_L_twist", (0.115, -0.040, 0.50), (0.115, -0.110, 0.30), "chest", False),
    ("arm_R_twist", (-0.115, -0.040, 0.50), (-0.115, -0.110, 0.30), "chest", False),
    # Patas traseras bípedas (S4e): muslo + caña + pie/tobillo.
    ("leg_L_1", (0.20, 0.05, 0.18), (0.21, -0.09, 0.11), "hips", False),
    ("leg_L_2", (0.21, -0.09, 0.11), (0.21, -0.20, 0.045), "leg_L_1", True),
    ("foot_L", (0.21, -0.20, 0.045), (0.21, -0.32, 0.035), "leg_L_2", True),
    ("toe_L", (0.21, -0.32, 0.035), (0.21, -0.365, 0.025), "foot_L", True),
    ("leg_R_1", (-0.20, 0.05, 0.18), (-0.21, -0.09, 0.11), "hips", False),
    ("leg_R_2", (-0.21, -0.09, 0.11), (-0.21, -0.20, 0.045), "leg_R_1", True),
    ("foot_R", (-0.21, -0.20, 0.045), (-0.21, -0.32, 0.035), "leg_R_2", True),
    ("toe_R", (-0.21, -0.32, 0.035), (-0.21, -0.365, 0.025), "foot_R", True),
    # Twist/roll helpers de cadera
    ("leg_L_twist", (0.20, 0.05, 0.18), (0.21, -0.09, 0.11), "hips", False),
    ("leg_R_twist", (-0.20, 0.05, 0.18), (-0.21, -0.09, 0.11), "hips", False),
]

# Twist helpers: hueso -> (hueso fuente, fracción de rotación heredada)
TWIST_DEFS = {
    "arm_L_twist": ("arm_L_1", 0.50),
    "arm_R_twist": ("arm_R_1", 0.50),
    "leg_L_twist": ("leg_L_1", 0.50),
    "leg_R_twist": ("leg_R_1", 0.50),
}

# Piezas rígidas a hueso (el resto va por cadena/gradiente)
RIGID_TO_HEAD = [
    "Eye_L",
    "Eye_R",
    "UpperLid_L",
    "UpperLid_R",
    "UpperLidFold_L",
    "UpperLidFold_R",
    "LowerLid_L",
    "LowerLid_R",
    "GlintMain_L",
    "GlintMain_R",
    "GlintSmall_L",
    "GlintSmall_R",
    "Brow_L",
    "Brow_R",
    "Nose",
    "Mouth",
    "LowerLip",
    "Tongue",
    "CrownTuft0",
    "CrownTuft1",
    "CrownTuft2",
    "CrownTuft3",
]


def story_meshes():
    scene = bpy.context.scene
    if scene.name != SCENE_NAME and bpy.data.scenes.get(SCENE_NAME) is not None:
        bpy.context.window.scene = bpy.data.scenes[SCENE_NAME]
        scene = bpy.data.scenes[SCENE_NAME]
    out = []
    for ob in scene.objects:
        if ob.type != "MESH" or not ob.name.startswith(PREFIX):
            continue
        if ob.name in STUDIO_OBJECTS:
            continue
        out.append(ob)
    return sorted(out, key=lambda o: o.name)


def creature_object(suffix):
    ob = bpy.data.objects.get(PREFIX + suffix)
    if ob is None:
        raise RuntimeError("Falta objeto " + PREFIX + suffix)
    return ob


def smoothstep(e0, e1, x):
    if e0 == e1:
        return 0.0 if x < e0 else 1.0
    t = max(0.0, min(1.0, (x - e0) / (e1 - e0)))
    return t * t * (3.0 - 2.0 * t)


def gauss(x, center, radius):
    return math.exp(-(((x - center) / radius) ** 2))


# ---------------------------------------------------------------------------
# Morphs
# ---------------------------------------------------------------------------
def ensure_shape_key(ob, name):
    if ob.data.shape_keys is None:
        ob.shape_key_add(name="Basis", from_mix=False)
    kb = ob.data.shape_keys.key_blocks.get(name)
    if kb is None:
        kb = ob.shape_key_add(name=name, from_mix=False)
    kb.value = 0.0
    return kb


def write_shape_key(ob, name, transform):
    """Crea/actualiza una shape key calculada sobre el Basis."""
    kb = ensure_shape_key(ob, name)
    basis = ob.data.shape_keys.key_blocks[0]
    for i in range(len(ob.data.vertices)):
        kb.data[i].co = transform(Vector(basis.data[i].co))
    kb.value = 0.0
    return kb


def build_extra_morphs():
    """Completa el rig facial: joy, smile en párpado inferior, perk/droop, yawn
    y mirada ampliada."""
    # --- mirada ampliada (actualiza las claves existentes) ---
    for tag in ("L", "R"):
        c = rigmod.EYE_CENTER[tag]
        eye = creature_object("Eye_" + tag)
        glint_main = creature_object("GlintMain_" + tag)
        glint_small = creature_object("GlintSmall_" + tag)
        for ob in (eye, glint_main, glint_small):
            basis = ob.data.shape_keys.key_blocks[0]
            for name, (ax, az) in GAZE_ANGLES.items():
                kb = ensure_shape_key(ob, name)
                for i in range(len(ob.data.vertices)):
                    kb.data[i].co = rigmod.gaze_about(
                        Vector(basis.data[i].co), c, ax, az
                    )
                kb.value = 0.0

    # --- párpados inferiores: joy (sonrisa Duchenne) + smile (calidez) ---
    for tag in ("L", "R"):
        lower = creature_object("LowerLid_" + tag)
        c = rigmod.EYE_CENTER[tag]

        def lower_joy(v):
            # sube el párpado inferior y lo empuja un poco hacia delante
            return Vector((v.x, v.y - 0.004, v.z + 0.030))

        def lower_smile(v):
            return Vector((v.x, v.y - 0.002, v.z + 0.017))

        write_shape_key(lower, "joy", lower_joy)
        write_shape_key(lower, "smile", lower_smile)

        # ojo y brillos se entrecierran con joy
        for suffix in ("Eye_", "GlintMain_", "GlintSmall_"):
            ob = creature_object(suffix + tag)
            basis = ob.data.shape_keys.key_blocks[0]

            def eye_joy(v, c=c):
                return rigmod.scale_z_about(v, c, 0.93, 0.002)

            write_shape_key(ob, "joy", eye_joy)

    # --- Head: mejillas sonrientes (joy) + postura (perk/droop) ---
    head = creature_object("Head")

    def head_joy(v):
        if v.y > 0.02:
            return v
        # mejillas: dos gaussianas laterales
        g = max(
            gauss(v.x, 0.225, 0.11) * gauss(v.z, 0.675, 0.075),
            gauss(v.x, -0.225, 0.11) * gauss(v.z, 0.675, 0.075),
        )
        if v.y > -0.05:
            g *= 0.4
        return Vector(
            (
                v.x + (0.010 if v.x >= 0 else -0.010) * g,
                v.y - 0.008 * g,
                v.z + 0.014 * g,
            )
        )

    write_shape_key(head, "joy", head_joy)
    write_shape_key(
        head,
        "perk",
        lambda v: Vector((v.x, v.y, v.z + 0.015 * smoothstep(0.45, 0.9, v.z))),
    )
    write_shape_key(
        head,
        "droop",
        lambda v: Vector((v.x, v.y, v.z - 0.018 * smoothstep(0.45, 0.9, v.z))),
    )

    # --- Body: perk/droop (postura del torso) ---
    body = creature_object("Body")

    def body_perk(v):
        w = smoothstep(0.20, 0.55, v.z)
        return Vector((v.x * (1.0 + 0.028 * w), v.y - 0.012 * w, v.z + 0.022 * w))

    def body_droop(v):
        w = smoothstep(0.20, 0.55, v.z)
        return Vector((v.x * (1.0 + 0.020 * w), v.y + 0.004 * w, v.z - 0.026 * w))

    write_shape_key(body, "perk", body_perk)
    write_shape_key(body, "droop", body_droop)

    # --- Orejas: perk/droop (puntas) ---
    for suffix, sign in (("Ear_L", 1.0), ("Ear_R", -1.0)):
        ear = creature_object(suffix)

        def ear_perk(v, sign=sign):
            t = smoothstep(0.22, 0.62, abs(v.x))
            # las puntas suben y se abren un poco
            return Vector((v.x + sign * 0.020 * t, v.y, v.z + 0.052 * t))

        def ear_droop(v, sign=sign):
            t = smoothstep(0.22, 0.62, abs(v.x))
            return Vector((v.x + sign * 0.008 * t, v.y, v.z - 0.062 * t))

        write_shape_key(ear, "perk", ear_perk)
        write_shape_key(ear, "droop", ear_droop)

    # --- Cola: perk/droop (puntas) ---
    tail = creature_object("Tail")
    tail_root = Vector((-0.035, 0.11, 0.19))

    def tail_perk(v):
        t = smoothstep(0.08, 0.52, (v - tail_root).length)
        return Vector((v.x, v.y - 0.02 * t, v.z + 0.055 * t))

    def tail_droop(v):
        t = smoothstep(0.08, 0.52, (v - tail_root).length)
        return Vector((v.x + 0.02 * t, v.y, v.z - 0.065 * t))

    write_shape_key(tail, "perk", tail_perk)
    write_shape_key(tail, "droop", tail_droop)

    # --- yawn: boca muy abierta + lengua recogida ---
    yawn_params = dict(
        sx=0.82,
        sz=1.78,
        corner=-0.004,
        wave=0.0,
        slant=0.0,
        dy=-0.004,
        ts=0.28,
        ty=0.030,
        lip_dz=-0.020,
    )
    mouth = creature_object("Mouth")
    lower_lip = creature_object("LowerLip")
    tongue = creature_object("Tongue")
    write_shape_key(mouth, "yawn", lambda v: rigmod.mouth_transform(v, yawn_params))
    write_shape_key(
        lower_lip,
        "yawn",
        lambda v: rigmod.mouth_transform(
            v, yawn_params, extra_dz=yawn_params["lip_dz"]
        ),
    )
    write_shape_key(
        tongue,
        "yawn",
        lambda v: (
            rigmod.mouth_transform(
                rigmod.TONGUE_CENTER + (v - rigmod.TONGUE_CENTER) * yawn_params["ts"],
                yawn_params,
            )
            + Vector((0.0, yawn_params["ty"], 0.0))
        ),
    )

    summary = {}
    for ob in story_meshes():
        if ob.data.shape_keys:
            for kb in ob.data.shape_keys.key_blocks[1:]:
                summary.setdefault(kb.name, []).append(ob.name)
    print("MORPHS:", {k: len(v) for k, v in sorted(summary.items())})
    return summary


# ---------------------------------------------------------------------------
# Fase 3 — morphs de visemas y mandíbula (se añaden a los 22 existentes)
# ---------------------------------------------------------------------------
FASE3_MOUTH_PARAMS = {
    # Visemas: bocas claramente distintas para el lip-sync v3.
    "viseme_a": dict(
        sx=1.09,
        sz=1.52,
        corner=0.004,
        wave=0.0,
        slant=0.0,
        dy=-0.004,
        ts=0.85,
        ty=0.012,
        lip_dz=-0.014,
    ),
    "viseme_e": dict(
        sx=1.06,
        sz=1.22,
        corner=0.008,
        wave=0.0,
        slant=0.0,
        dy=-0.002,
        ts=0.65,
        ty=0.010,
        lip_dz=-0.008,
    ),
    "viseme_i": dict(
        sx=1.15,
        sz=0.58,
        corner=0.010,
        wave=0.0,
        slant=0.0,
        dy=0.0,
        ts=0.25,
        ty=0.015,
        lip_dz=0.0,
    ),
    "viseme_o": dict(
        sx=0.58,
        sz=1.08,
        corner=0.0,
        wave=0.0,
        slant=0.0,
        dy=-0.008,
        ts=0.40,
        ty=0.020,
        lip_dz=-0.004,
    ),
    "viseme_u": dict(
        sx=0.40,
        sz=0.74,
        corner=0.0,
        wave=0.0,
        slant=0.0,
        dy=-0.014,
        ts=0.25,
        ty=0.024,
        lip_dz=0.004,
    ),
    "viseme_m": dict(
        sx=0.86,
        sz=0.18,
        corner=0.002,
        wave=0.0,
        slant=0.0,
        dy=-0.004,
        ts=0.20,
        ty=0.020,
        lip_dz=0.004,
    ),
    "viseme_fv": dict(
        sx=0.94,
        sz=0.52,
        corner=0.004,
        wave=0.0,
        slant=0.0,
        dy=-0.006,
        ts=0.30,
        ty=0.018,
        lip_dz=0.006,
    ),
    # Apertura de mandíbula (acompaña bostezos y vocales abiertas).
    "jaw_open": dict(
        sx=0.92,
        sz=1.55,
        corner=0.0,
        wave=0.0,
        slant=0.0,
        dy=-0.004,
        ts=0.60,
        ty=0.015,
        lip_dz=-0.012,
    ),
}


def f3_head_jaw(v):
    """Baja el tercio inferior frontal de la cabeza (mentón/mandíbula) sin
    tocar frente, ojos, mejillas altas ni nuca oculta por la bufanda."""
    front = smoothstep(-0.02, -0.16, v.y)
    lower = 1.0 - smoothstep(0.61, 0.70, v.z)
    neck = smoothstep(0.50, 0.57, v.z)
    w = front * lower * neck
    return Vector((v.x, v.y + 0.005 * w, v.z - 0.034 * w))


def build_fase3_morphs():
    """Añade visemas reales y mandíbula sobre Mouth/LowerLip/Tongue/Head."""
    mouth = creature_object("Mouth")
    lower_lip = creature_object("LowerLip")
    tongue = creature_object("Tongue")
    head = creature_object("Head")
    for name, params in FASE3_MOUTH_PARAMS.items():
        write_shape_key(mouth, name, lambda v, p=params: rigmod.mouth_transform(v, p))
        write_shape_key(
            lower_lip,
            name,
            lambda v, p=params: rigmod.mouth_transform(
                v, p, extra_dz=p.get("lip_dz", 0.0)
            ),
        )
        write_shape_key(
            tongue,
            name,
            lambda v, p=params: mouth_tongue_f3(v, p),
        )
    write_shape_key(head, "jaw_open", f3_head_jaw)
    names = sorted(
        {
            k.name
            for ob in story_meshes()
            if ob.data.shape_keys
            for k in ob.data.shape_keys.key_blocks[1:]
        }
    )
    print("FASE3 MORPHS:", len(names), names)


def mouth_tongue_f3(v, params):
    shrunk = rigmod.TONGUE_CENTER + (v - rigmod.TONGUE_CENTER) * params["ts"]
    moved = rigmod.mouth_transform(shrunk, params)
    return Vector((moved.x, moved.y + params["ty"], moved.z))


# ---------------------------------------------------------------------------
# Fase 3 — librería portable de clips faciales (morph weights en el GLB)
# ---------------------------------------------------------------------------
F3_FACIAL_PRESETS = {
    "idle": {"smile": 0.22, "joy": 0.08},
    "listening": {"perk": 0.65, "brow_up": 0.25, "o": 0.28, "smile": 0.2, "joy": 0.12},
    "thinking": {
        "half": 0.55,
        "wavy": 0.7,
        "brow_inner_up": 0.25,
        "droop": 0.25,
        "gaze_up": 0.5,
        "gaze_left": 0.3,
    },
    "speaking": {"smile": 0.32, "joy": 0.1, "perk": 0.15},
    "happy": {"open_happy": 0.82, "smile": 0.48, "joy": 0.9, "perk": 0.55},
    "learn": {
        "open_happy": 0.95,
        "smile": 0.45,
        "joy": 0.95,
        "perk": 0.8,
        "brow_up": 0.3,
    },
    "curious": {
        "o": 0.7,
        "perk": 0.6,
        "smile": 0.2,
        "joy": 0.1,
        "brow_up": 0.3,
        "gaze_up": 0.25,
    },
    "confused": {
        "half": 0.45,
        "wavy": 0.85,
        "brow_inner_up": 0.7,
        "brow_down": 0.15,
        "o": 0.28,
        "droop": 0.35,
        "gaze_right": 0.35,
        "gaze_down": 0.1,
    },
    "eat": {"o": 0.5, "smile": 0.48, "joy": 0.35, "perk": 0.2},
    "play": {"open_happy": 0.85, "smile": 0.5, "joy": 0.8, "perk": 0.4},
    "affection": {
        "joy": 0.95,
        "smile": 0.65,
        "open_happy": 0.35,
        "brow_up": 0.2,
        "perk": 0.3,
    },
    "sleep": {
        "blink": 0.92,
        "sleepy": 0.1,
        "tiny": 0.45,
        "droop": 0.3,
        "smile": 0.08,
        "gaze_down": 0.35,
    },
    "error": {
        "frown": 0.8,
        "sad": 0.7,
        "droop": 0.75,
        "brow_inner_up": 0.25,
        "tiny": 0.3,
        "gaze_down": 0.25,
    },
    "surprise": {"brow_up": 1.0, "lid_raise": 0.7, "o": 0.9},
    "delight": {"open_happy": 0.7, "joy": 0.6, "brow_up": 0.35},
    "yawn": {
        "yawn": 0.82,
        "half": 0.3,
        "sleepy": 0.25,
        "brow_up": 0.12,
        "smile": 0.22,
        "joy": 0.08,
    },
}
F3_VISEME_PRESETS = [
    "viseme_a",
    "viseme_e",
    "viseme_i",
    "viseme_o",
    "viseme_u",
    "viseme_m",
    "viseme_fv",
]


def f3_resolve_weights(base, visemes=None):
    """Espejo en Python de las reglas de colisión de `resolveFacialPose`
    (rig.ts) para las poses portables del GLB. Mantener sincronizado."""
    out = {k: max(0.0, min(1.0, float(v))) for k, v in base.items() if v}
    # cejas
    up, down = out.get("brow_up", 0.0), out.get("brow_down", 0.0)
    c = min(up, down)
    if c > 0:
        out["brow_up"] = up - c
        out["brow_down"] = down - c
    lift = out.get("brow_up", 0.0) + out.get("brow_inner_up", 0.0)
    if lift > 1:
        k = 1.0 / lift
        for n in ("brow_up", "brow_inner_up"):
            if n in out:
                out[n] *= k
    # sonrisa/ceño
    c = min(out.get("smile", 0.0), out.get("frown", 0.0))
    if c > 0:
        out["smile"] -= c
        out["frown"] -= c
    # cuerpo
    c = min(out.get("perk", 0.0), out.get("droop", 0.0))
    if c > 0:
        out["perk"] -= c
        out["droop"] -= c
    bs = out.get("perk", 0.0) + out.get("droop", 0.0)
    if bs > 1:
        for n in ("perk", "droop"):
            if n in out:
                out[n] /= bs
    # visemas
    vt = 0.0
    for n in F3_VISEME_PRESETS:
        v = max(0.0, min(1.0, float((visemes or {}).get(n, 0.0))))
        if v:
            out[n] = v
            vt += v
    if vt > 1:
        k = 1.0 / vt
        for n in F3_VISEME_PRESETS:
            if n in out:
                out[n] *= k
        vt = 1.0
    if vt > 0:
        fade = 1.0 - 0.85 * vt
        for n in ("o", "open_happy", "tiny", "yawn", "wavy"):
            if n in out:
                out[n] *= fade
    opens = ("o", "open_happy", "tiny", "yawn")
    os_ = vt + sum(out.get(n, 0.0) for n in opens)
    if os_ > 1:
        k = 1.0 / os_
        for n in opens:
            if n in out:
                out[n] *= k
        for n in F3_VISEME_PRESETS:
            if n in out:
                out[n] *= k
        vt *= k
    auto_jaw = (
        0.5 * out.get("yawn", 0.0)
        + 0.28 * out.get("open_happy", 0.0)
        + 0.12 * out.get("o", 0.0)
        + 0.12 * vt
        + 0.2 * out.get("viseme_a", 0.0)
        + 0.08 * out.get("viseme_o", 0.0)
        + 0.04 * out.get("viseme_e", 0.0)
        + 0.03 * out.get("viseme_fv", 0.0)
        + 0.02 * out.get("viseme_u", 0.0)
    )
    out["jaw_open"] = max(out.get("jaw_open", 0.0), min(1.0, auto_jaw))
    # párpados
    closes = ("half", "sleepy", "sad")
    cs = sum(out.get(n, 0.0) for n in closes)
    if cs > 1:
        for n in closes:
            if n in out:
                out[n] /= cs
    closure = min(1.0, cs)
    if "lid_raise" in out:
        out["lid_raise"] *= 1.0 - 0.8 * closure
    # mirada
    c = min(out.get("gaze_left", 0.0), out.get("gaze_right", 0.0))
    if c > 0:
        out["gaze_left"] -= c
        out["gaze_right"] -= c
    c = min(out.get("gaze_up", 0.0), out.get("gaze_down", 0.0))
    if c > 0:
        out["gaze_up"] -= c
        out["gaze_down"] -= c
    gs = sum(
        out.get(n, 0.0) for n in ("gaze_left", "gaze_right", "gaze_up", "gaze_down")
    )
    if gs > 1:
        for n in ("gaze_left", "gaze_right", "gaze_up", "gaze_down"):
            if n in out:
                out[n] /= gs
    return {k: round(max(0.0, min(1.0, v)), 5) for k, v in out.items() if v > 0.0005}


def add_portable_facial_clips(path):
    """Añade clips faciales portables `face_*` y `viseme_*` al GLB exportado
    (canales `weights` sobre las mallas con morphs). El runtime actual los
    ignora; cualquier motor glTF puede reproducirlos."""
    import json
    import struct

    data = open(path, "rb").read()
    magic, version, _length = struct.unpack("<4sII", data[:12])
    if magic != b"glTF" or version != 2:
        raise RuntimeError("GLB inválido para clips faciales")
    off = 12
    chunks = []
    while off < len(data):
        clen, ctype = struct.unpack("<I4s", data[off : off + 8])
        chunks.append([ctype, bytearray(data[off + 8 : off + 8 + clen])])
        off += 8 + clen
    j = json.loads(bytes(chunks[0][1]))
    bin_data = chunks[1][1]
    nodes = j["nodes"]
    # nodos con morphs y sus nombres de target
    morph_nodes = []
    for ni, n in enumerate(nodes):
        if "mesh" not in n:
            continue
        mesh = j["meshes"][n["mesh"]]
        names = mesh.get("extras", {}).get("targetNames", [])
        has_targets = any(pr.get("targets") for pr in mesh["primitives"])
        if names and has_targets:
            morph_nodes.append((ni, names))

    def add_view(raw_bytes, target=None):
        while len(bin_data) % 4:
            bin_data.append(0)
        view = {"buffer": 0, "byteOffset": len(bin_data), "byteLength": len(raw_bytes)}
        if target is not None:
            view["target"] = target
        j["bufferViews"].append(view)
        bin_data.extend(raw_bytes)
        return len(j["bufferViews"]) - 1

    def add_accessor(acc):
        j["accessors"].append(acc)
        return len(j["accessors"]) - 1

    def add_clip(name, weights):
        times = struct.pack("<2f", 0.0, 0.1)
        tview = add_view(times)
        tacc = add_accessor(
            {
                "bufferView": tview,
                "componentType": 5126,
                "count": 2,
                "type": "SCALAR",
                "min": [0.0],
                "max": [0.1],
            }
        )
        anim = {"name": name, "channels": [], "samplers": []}
        for ni, names in morph_nodes:
            vals = [max(0.0, min(1.0, float(weights.get(n, 0.0)))) for n in names]
            if not any(v > 0.0005 for v in vals):
                continue
            raw = struct.pack("<" + "f" * (len(vals) * 2), *(vals + vals))
            oview = add_view(raw)
            oacc = add_accessor(
                {
                    "bufferView": oview,
                    "componentType": 5126,
                    "count": len(vals) * 2,
                    "type": "SCALAR",
                }
            )
            anim["samplers"].append(
                {"input": tacc, "output": oacc, "interpolation": "LINEAR"}
            )
            anim["channels"].append(
                {
                    "sampler": len(anim["samplers"]) - 1,
                    "target": {"node": ni, "path": "weights"},
                }
            )
        if anim["channels"]:
            j.setdefault("animations", []).append(anim)

    for pname, raw_weights in F3_FACIAL_PRESETS.items():
        add_clip("face_" + pname, f3_resolve_weights(raw_weights))
    for vid in F3_VISEME_PRESETS:
        add_clip(vid, f3_resolve_weights({"smile": 0.15}, visemes={vid: 0.85}))

    j["buffers"][0]["byteLength"] = len(bin_data)
    # serializar chunks con alineación de 4 bytes
    jbytes = bytearray(json.dumps(j, separators=(",", ":")).encode("utf-8"))
    while len(jbytes) % 4:
        jbytes.append(0x20)
    while len(bin_data) % 4:
        bin_data.append(0)
    total = 12 + 8 + len(jbytes) + 8 + len(bin_data)
    out = bytearray()
    out += struct.pack("<4sII", b"glTF", 2, total)
    out += struct.pack("<I4s", len(jbytes), b"JSON") + jbytes
    out += struct.pack("<I4s", len(bin_data), b"BIN\x00") + bin_data
    open(path, "wb").write(out)
    print("PORTABLE FACIAL CLIPS:", len(j["animations"]), "animations total")


# ---------------------------------------------------------------------------
# Esqueleto y pesos
# ---------------------------------------------------------------------------
def create_armature():
    old = bpy.data.objects.get("PipV4_Rig")
    if old is not None:
        for ob in story_meshes():
            for mod in list(ob.modifiers):
                if mod.type == "ARMATURE":
                    ob.modifiers.remove(mod)
            ob.parent = None
        bpy.data.objects.remove(old, do_unlink=True)
    old_arm = bpy.data.armatures.get("PipV4_Armature")
    if old_arm is not None:
        bpy.data.armatures.remove(old_arm)

    arm = bpy.data.armatures.new("PipV4_Armature")
    rig = bpy.data.objects.new("PipV4_Rig", arm)
    bpy.context.scene.collection.objects.link(rig)
    bpy.context.view_layer.objects.active = rig
    rig.select_set(True)
    bpy.ops.object.mode_set(mode="EDIT")
    created = {}
    for name, head, tail, parent, connect in BONE_DEFS:
        eb = arm.edit_bones.new(name)
        eb.head = Vector(head)
        eb.tail = Vector(tail)
        eb.roll = 0.0
        if parent:
            eb.parent = created[parent]
            eb.use_connect = connect
        created[name] = eb
    bpy.ops.object.mode_set(mode="OBJECT")
    rig.show_in_front = True
    rig.display_type = "WIRE"
    print("ARMATURE bones:", len(arm.bones))
    return rig


def bone_segments(rig):
    segs = {}
    for b in rig.data.bones:
        segs[b.name] = (Vector(b.head_local), Vector(b.tail_local))
    return segs


def point_segment_distance(p, a, b):
    ab = b - a
    denom = ab.length_squared
    if denom <= 1e-12:
        return (p - a).length
    t = max(0.0, min(1.0, (p - a).dot(ab) / denom))
    return (p - (a + ab * t)).length


def assign_rigid(ob, bone):
    ob.vertex_groups.clear()
    vg = ob.vertex_groups.new(name=bone)
    vg.add(list(range(len(ob.data.vertices))), 1.0, "REPLACE")


def assign_weights(ob, weights_by_vertex):
    """weights_by_vertex: list[dict[bone, weight]] (se normaliza y limita a 4)."""
    ob.vertex_groups.clear()
    groups = {}
    for i, wmap in enumerate(weights_by_vertex):
        items = [(b, w) for b, w in wmap.items() if w > 0.005]
        items.sort(key=lambda kv: kv[1], reverse=True)
        items = items[:4]
        total = sum(w for _, w in items) or 1.0
        for bone, w in items:
            vg = groups.get(bone)
            if vg is None:
                vg = ob.vertex_groups.new(name=bone)
                groups[bone] = vg
            vg.add([i], w / total, "REPLACE")


def _vertex_neighbors(ob):
    adj = [[] for _ in ob.data.vertices]
    for e in ob.data.edges:
        a, b = e.vertices
        adj[a].append(b)
        adj[b].append(a)
    return adj


def smooth_weight_maps(ob, maps, iterations=2, factor=0.45):
    """Suaviza pesos por vecindad de malla (Laplaciano) sin perder anclajes."""
    if iterations <= 0 or factor <= 0.0:
        return maps
    adj = _vertex_neighbors(ob)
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
    ob,
    rig,
    bones,
    power=2.25,
    base_bone=None,
    base_fn=None,
    smooth=2,
    smooth_factor=0.45,
    twist_split=None,
):
    segs = bone_segments(rig)
    maps = []
    for v in ob.data.vertices:
        p = Vector(v.co)
        base_w = 0.0
        if base_bone is not None and base_fn is not None:
            base_w = max(0.0, min(1.0, base_fn(p)))
        wmap = {}
        if base_w > 0.0:
            wmap[base_bone] = base_w
        raw = {}
        for name in bones:
            a, b = segs[name]
            d = point_segment_distance(p, a, b)
            raw[name] = 1.0 / ((d + 0.015) ** power)
        total = sum(raw.values()) or 1.0
        for name, val in raw.items():
            wmap[name] = wmap.get(name, 0.0) + (1.0 - base_w) * (val / total)
        maps.append(wmap)
    if twist_split is not None:
        twist_bone, src, factor = twist_split
        a, b = segs[src]
        ab = b - a
        l2 = max(ab.length_squared, 1e-9)
        for v, wmap in zip(ob.data.vertices, maps):
            if src not in wmap:
                continue
            t = max(0.0, min(1.0, (Vector(v.co) - a).dot(ab) / l2))
            frac = factor * (1.0 - smoothstep(0.0, 0.92, t))
            moved = wmap[src] * frac
            wmap[src] -= moved
            wmap[twist_bone] = wmap.get(twist_bone, 0.0) + moved
    maps = smooth_weight_maps(ob, maps, smooth, smooth_factor)
    assign_weights(ob, maps)
    return maps


def torso_weights(ob):
    out = []
    for v in ob.data.vertices:
        z = v.co.z
        hips = 1.0 - smoothstep(0.22, 0.36, z)
        chest = smoothstep(0.38, 0.50, z)
        spine = max(0.0, 1.0 - hips - chest)
        out.append({"hips": hips, "spine": spine, "chest": chest})
    assign_weights(ob, out)


def body_weights(ob, rig):
    """Torso + cadera + piernas traseras con transición suave por zonas y
    helper de twist en la cadera; todo normalizado y máx. 4 influencias."""
    bdefs = {name: (Vector(h), Vector(t)) for name, h, t, _p, _c in BONE_DEFS}
    maps = []
    for v in ob.data.vertices:
        p = v.co
        z = p.z
        hips = 1.0 - smoothstep(0.24, 0.38, z)
        chest = smoothstep(0.39, 0.51, z)
        spine = max(0.0, 1.0 - hips - chest)
        base = {"hips": hips, "spine": spine, "chest": chest}
        side = smoothstep(0.075, 0.155, abs(p.x)) * (1.0 - smoothstep(0.205, 0.30, z))
        if side > 0.001:
            tag = "L" if p.x > 0 else "R"
            chain_names = [
                f"leg_{tag}_1",
                f"leg_{tag}_2",
                f"foot_{tag}",
                f"toe_{tag}",
            ]
            raw = {}
            for bname in chain_names:
                a, b = bdefs[bname]
                d = point_segment_distance(p, a, b)
                raw[bname] = 1.0 / ((d + 0.018) ** 2.2)
            total = sum(raw.values()) or 1.0
            wmap = {b: w * (1.0 - side) for b, w in base.items()}
            for bname, val in raw.items():
                wmap[bname] = wmap.get(bname, 0.0) + side * (val / total)
            # Helper de twist de cadera: se lleva parte del muslo proximal.
            leg1 = f"leg_{tag}_1"
            a, b = bdefs[leg1]
            ab = b - a
            l2 = max(ab.length_squared, 1e-9)
            t = max(0.0, min(1.0, (p - a).dot(ab) / l2))
            frac = 0.50 * (1.0 - smoothstep(0.02, 0.95, t))
            moved = wmap.get(leg1, 0.0) * frac
            wmap[leg1] = wmap.get(leg1, 0.0) - moved
            tw = f"leg_{tag}_twist"
            wmap[tw] = wmap.get(tw, 0.0) + moved
            maps.append(wmap)
        else:
            maps.append(base)
    maps = smooth_weight_maps(ob, maps, 2, 0.40)
    assign_weights(ob, maps)
    return maps


def head_base_weights(ob):
    """Cabeza al hueso head con borde inferior suave hacia neck (oculto por
    la bufanda)."""
    maps = []
    for v in ob.data.vertices:
        z = v.co.z
        w_neck = (1.0 - smoothstep(0.49, 0.60, z)) * 0.55
        maps.append({"head": 1.0 - w_neck, "neck": w_neck})
    maps = smooth_weight_maps(ob, maps, 1, 0.35)
    assign_weights(ob, maps)


def scarf_loop_weights(ob):
    """Bucles de bufanda: gradiente por vértice entre pecho (parte baja y
    delantera) y cuello (parte alta), en vez de un peso uniforme rígido."""
    zs = [v.co.z for v in ob.data.vertices]
    zmin, zmax = min(zs), max(zs)
    span = max(zmax - zmin, 1e-6)
    maps = []
    for v in ob.data.vertices:
        t = smoothstep(0.0, 1.0, (v.co.z - zmin) / span)
        neck = 0.18 + 0.34 * t
        maps.append({"chest": 1.0 - neck, "neck": neck})
    maps = smooth_weight_maps(ob, maps, 1, 0.5)
    assign_weights(ob, maps)
    return maps


def bind_meshes(rig):
    meshes = story_meshes()
    by_name = {ob.name: ob for ob in meshes}
    for suffix in RIGID_TO_HEAD:
        ob = by_name.get(PREFIX + suffix)
        if ob:
            assign_rigid(ob, "head")
    assign_rigid(by_name[PREFIX + "Orb"], "antenna_3")
    head_base_weights(by_name[PREFIX + "Head"])
    body_weights(by_name[PREFIX + "Body"], rig)

    # Bufanda: bucles con gradiente pecho/cuello; extremo y flecos a cadena
    for suffix in ("ScarfLoopLow", "ScarfLoopUp"):
        ob = by_name[PREFIX + suffix]
        scarf_loop_weights(ob)
    chain_weights(
        by_name[PREFIX + "ScarfEnd"],
        rig,
        ["scarf_1", "scarf_2", "scarf_3"],
        power=2.3,
        smooth=2,
    )
    chain_weights(
        by_name[PREFIX + "ScarfFringe"],
        rig,
        ["scarf_1", "scarf_2", "scarf_3"],
        power=2.3,
        smooth=2,
    )

    # Orejas: base anclada a la cabeza para que no se despegue
    for tag in ("L", "R"):
        ear = by_name[PREFIX + "Ear_" + tag]
        chain_weights(
            ear,
            rig,
            ["ear_%s_1" % tag, "ear_%s_2" % tag],
            power=2.35,
            base_bone="head",
            base_fn=lambda p: 1.0 - smoothstep(0.20, 0.31, abs(p.x)),
            smooth=2,
            smooth_factor=0.45,
        )

    # Cola: raíz anclada a hips (oculta dentro de la grupa)
    tail_root = Vector((-0.035, 0.11, 0.19))
    chain_weights(
        by_name[PREFIX + "Tail"],
        rig,
        ["tail_1", "tail_2", "tail_3"],
        power=2.3,
        base_bone="hips",
        base_fn=lambda p: 1.0 - smoothstep(0.04, 0.14, (p - tail_root).length),
        smooth=2,
        smooth_factor=0.45,
    )

    # Antena: base anclada a head
    ant_base = Vector((-0.005, 0.01, 0.985))
    chain_weights(
        by_name[PREFIX + "Antenna"],
        rig,
        ["antenna_1", "antenna_2", "antenna_3"],
        power=2.3,
        base_bone="head",
        base_fn=lambda p: 1.0 - smoothstep(0.02, 0.09, (p - ant_base).length),
        smooth=2,
        smooth_factor=0.45,
    )

    # Brazos (hombro-codo-mano) para que la pata delantera tenga muñeca
    for tag in ("L", "R"):
        leg = by_name[PREFIX + "FrontLeg_" + tag]
        chain_weights(
            leg,
            rig,
            ["arm_%s_1" % tag, "arm_%s_2" % tag, "hand_%s" % tag],
            power=2.25,
            base_bone="chest",
            base_fn=lambda p: smoothstep(0.47, 0.57, p.z) * 0.65,
            smooth=2,
            smooth_factor=0.45,
            twist_split=("arm_%s_twist" % tag, "arm_%s_1" % tag, 0.55),
        )

    # Modificador armature + parenting
    for ob in meshes:
        mod = ob.modifiers.get("PipV4_Armature")
        if mod is None:
            mod = ob.modifiers.new("PipV4_Armature", "ARMATURE")
        mod.object = rig
        mod.use_vertex_groups = True
        mod.use_bone_envelopes = False
        ob.parent = rig
        ob.matrix_parent_inverse = rig.matrix_world.inverted()
    validate_weights(meshes)


def validate_weights(meshes):
    bad = []
    for ob in meshes:
        names = [g.name for g in ob.vertex_groups]
        for v in ob.data.vertices:
            total = sum(g.weight for g in v.groups)
            if not v.groups or total < 0.98 or total > 1.02:
                bad.append((ob.name, v.index, total))
                if len(bad) > 10:
                    break
    if bad:
        print("WEIGHT WARNINGS:", bad[:10])
    else:
        print("WEIGHTS OK:", len(meshes), "meshes")


# ---------------------------------------------------------------------------
# Animación: poses autorales
# ---------------------------------------------------------------------------
FPS = 30
REST_QUAT = {}


def recalc_rest(rig):
    REST_QUAT.clear()
    for b in rig.data.bones:
        REST_QUAT[b.name] = b.matrix_local.to_quaternion()
    # ejes locales de root para mapear escala mundo -> local
    root_m = rig.data.bones["root"].matrix_local.to_3x3()
    global ROOT_AXIS_MAP
    ROOT_AXIS_MAP = []
    for local_i in range(3):
        axis = Vector((root_m[0][local_i], root_m[1][local_i], root_m[2][local_i]))
        # columna local_i en mundo
        ROOT_AXIS_MAP.append(max(range(3), key=lambda k: abs(axis[k])))


def world_rot_to_local_quat(bone_name, rx, ry, rz):
    q_world = Euler((rx, ry, rz), "XYZ").to_quaternion()
    rest = REST_QUAT[bone_name]
    return rest.inverted() @ q_world @ rest


def world_vec_to_local(bone_name, vec):
    rest = REST_QUAT[bone_name]
    return rest.inverted() @ Vector(vec)


def world_scale_to_local(bone_name, sx, sy, sz):
    """Escala en ejes mundo (X, Y, Z) mapeada a los ejes locales del hueso."""
    wanted = (sx, sy, sz)
    out = [1.0, 1.0, 1.0]
    for local_i in range(3):
        world_i = (
            ROOT_AXIS_MAP[local_i]
            if bone_name == "root"
            else (0 if local_i == 0 else (2 if local_i == 1 else 1))
        )
        out[local_i] = wanted[world_i]
    return tuple(out)


def base_pose():
    return {}


def apply_pose(rig, pose):
    """Aplica una pose completa en espacio mundo (rot) al rig (pose bones)."""
    # reset
    for pb in rig.pose.bones:
        pb.rotation_mode = "QUATERNION"
        pb.rotation_quaternion = (1.0, 0.0, 0.0, 0.0)
        pb.location = (0.0, 0.0, 0.0)
        pb.scale = (1.0, 1.0, 1.0)
    for key, val in pose.items():
        if key == "root_loc":
            pb = rig.pose.bones["root"]
            pb.location = world_vec_to_local("root", val)
        elif key == "root_scale":
            pb = rig.pose.bones["root"]
            pb.scale = world_scale_to_local("root", *val)
        elif key == "hips_loc":
            pb = rig.pose.bones["hips"]
            pb.location = world_vec_to_local("hips", val)
        elif key in rig.pose.bones:
            pb = rig.pose.bones[key]
            pb.rotation_quaternion = world_rot_to_local_quat(key, *val)
    # Twist helpers: heredan la mitad de la rotación del hueso fuente para
    # repartir la torsión del hombro/cadera y conservar volumen.
    for tbone, (src, frac) in TWIST_DEFS.items():
        val = pose.get(src)
        if val is None:
            continue
        q_world = Euler(val, "XYZ").to_quaternion()
        q_half = Quaternion((1.0, 0.0, 0.0, 0.0)).slerp(q_world, frac)
        rest = REST_QUAT[tbone]
        rig.pose.bones[tbone].rotation_quaternion = rest.inverted() @ q_half @ rest


def action_fcurves(action):
    """FCurves de una acción (soporta acciones con slots de Blender 4.4+/5.x)."""
    out = []
    if hasattr(action, "layers"):
        for layer in action.layers:
            for strip in layer.strips:
                if hasattr(strip, "channelbags"):
                    for bag in strip.channelbags:
                        out.extend(list(bag.fcurves))
    return out


HEAD_CHAIN = ("spine", "chest", "neck", "head")
# Límites acumulados de la cadena cabeza/cuello en clips (radianes, ejes
# armadura): (rx pitch: arriba -, abajo +), (ry roll), (rz yaw).
HEAD_CHAIN_LIMITS = ((-0.42, 0.48), (-0.42, 0.42), (-0.65, 0.65))
# En los clips de dormir la cabeza se levanta mucho respecto al torso tumbado:
# se permite un rango negativo mayor solo en estas animaciones.
SLEEP_HEAD_CLIPS = {"sleep_enter", "sleep_loop", "wake_stretch"}
HEAD_CHAIN_LIMITS_SLEEP = ((-1.35, 0.48), (-1.30, 1.30), (-0.65, 0.65))
# Clips cuyo "mirar" lo gobierna el HeadController del runtime (ojos/puntero):
# su aporte de yaw/roll queda como acento sutil para no duplicar el giro.
LOOK_DRIVEN_CLIPS = {
    "idle_look",
    "idle_shift",
    "idle_yawn",
    "idle_stretch",
    "speaking_base",
    "listening_base",
}


def sanitize_pose(clip_name, pose):
    """Acota la cadena espina→pecho→cuello→cabeza a rangos anatómicos y evita
    que clips de idle/habla apilen giros de cabeza que luego suma el look-at."""
    out = {k: (tuple(v) if isinstance(v, tuple) else v) for k, v in pose.items()}
    if clip_name in LOOK_DRIVEN_CLIPS:
        for b in HEAD_CHAIN:
            if b in out:
                rx, ry, rz = out[b]
                out[b] = (rx, ry * 0.65, rz * 0.45)
    elif clip_name == "greet_wave":
        for b in HEAD_CHAIN:
            if b in out:
                rx, ry, rz = out[b]
                out[b] = (rx, ry * 0.8, rz * 0.7)
    sums = [sum(out[b][i] for b in HEAD_CHAIN if b in out) for i in range(3)]
    scales = []
    limits = (
        HEAD_CHAIN_LIMITS_SLEEP if clip_name in SLEEP_HEAD_CLIPS else HEAD_CHAIN_LIMITS
    )
    for i, (lo, hi) in enumerate(limits):
        s = sums[i]
        scale = 1.0
        if s > hi and s > 0:
            scale = hi / s
        elif s < lo and s < 0:
            scale = lo / s
        scales.append(min(1.0, max(0.0, scale)))
    if min(scales) < 0.999:
        for b in HEAD_CHAIN:
            if b in out:
                rx, ry, rz = out[b]
                out[b] = (rx * scales[0], ry * scales[1], rz * scales[2])
    if clip_name in SLEEP_HEAD_CLIPS:
        # Fase 9: al plegar las patitas traseras para tumbarse, el pie mira
        # hacia el suelo en las poses intermedias y la punta del hueso toe
        # lo atraviesa. Se gira el pie proporcionalmente al plegado de la
        # pierna (0.60 rad a plegado completo), manteniendo la punta por
        # encima del suelo; en reposo (idle) el factor es 0 y no cambia.
        for side in ("L", "R"):
            leg_rx = out.get(f"leg_{side}_1", (0.0, 0.0, 0.0))[0]
            out[f"foot_{side}"] = (-0.55 if leg_rx > 0.01 else 0.0, 0.0, 0.0)
    return out


def create_clip(rig, name, keys, fps=FPS, loop=False):
    """keys: [(tiempo_s, pose_dict)] con pose completa (default = reposo)."""
    keys = [(t, sanitize_pose(name, pose)) for t, pose in keys]
    if rig.animation_data is None:
        rig.animation_data_create()
    old = bpy.data.actions.get(name)
    if old is not None:
        bpy.data.actions.remove(old)
    action = bpy.data.actions.new(name)
    action.use_fake_user = True
    rig.animation_data.action = action

    # huesos con rotación animada + canales especiales
    anim_bones = set()
    has_root_loc = False
    has_root_scale = False
    has_hips_loc = False
    for _, pose in keys:
        for k, v in pose.items():
            if k == "root_loc":
                has_root_loc = True
            elif k == "root_scale":
                has_root_scale = True
            elif k == "hips_loc":
                has_hips_loc = True
            elif k in rig.pose.bones:
                anim_bones.add(k)
    anim_bones.add("root")
    for tbone in TWIST_DEFS:
        anim_bones.add(tbone)
    for t, pose in keys:
        frame = round(t * fps)
        apply_pose(rig, pose)
        for bname in anim_bones:
            pb = rig.pose.bones[bname]
            pb.keyframe_insert("rotation_quaternion", frame=frame, group=bname)
        root_pb = rig.pose.bones["root"]
        if has_root_loc:
            root_pb.keyframe_insert("location", frame=frame, group="root")
        if has_root_scale:
            root_pb.keyframe_insert("scale", frame=frame, group="root")
        if has_hips_loc:
            rig.pose.bones["hips"].keyframe_insert(
                "location", frame=frame, group="hips"
            )

    # curvas Bezier suaves auto-clamped
    for fc in action_fcurves(action):
        for kp in fc.keyframe_points:
            kp.interpolation = "BEZIER"
            kp.handle_left_type = "AUTO_CLAMPED"
            kp.handle_right_type = "AUTO_CLAMPED"
        fc.update()

    duration = max(t for t, _ in keys)
    rig.animation_data.action = None
    apply_pose(rig, {})
    print(
        "CLIP",
        name,
        "duration",
        round(duration, 2),
        "s",
        "keys",
        len(keys),
        "loop",
        loop,
        "curves",
        len(action_fcurves(action)),
    )
    return action, duration, loop


def p(root=None, root_loc=None, root_scale=None, **bones):
    pose = {}
    if root is not None:
        pose["root"] = root
    if root_loc is not None:
        pose["root_loc"] = root_loc
    if root_scale is not None:
        pose["root_scale"] = root_scale
    for k, v in bones.items():
        if v is not None:
            pose[k] = v
    return pose


def merge(base, extra):
    out = dict(base)
    out.update(extra)
    return out


def define_clips(rig):
    """Biblioteca de clips. Rotaciones en ejes mundo: rx + = inclinarse/nod
    hacia delante (mira abajo), ry + = ladea a la derecha de pantalla, rz + =
    gira a la derecha de pantalla; root_loc en metros (x,y,z); root_scale en
    ejes mundo (ancho, fondo, alto)."""
    clips = {}

    # --- pose de dormir compartida (sleep_enter termina aquí, sleep_loop vive aquí) ---
    # Fase 9: Pip duerme tumbada boca abajo, como el panel de ejemplo.png:
    # vientre y patitas delanteras en el suelo, cabeza apoyada sobre las patas
    # (girada 3/4 hacia cámara), orejas caídas, cola recogida y antena vencida
    # hacia su derecha con el orbe cálido junto al suelo. La raíz inclina el
    # cuerpo ~83° y se desplaza atrás/arriba para pivotar sobre la cadera; el
    # root_loc z deja el mínimo de la malla a +2 mm del suelo (medido en QA).
    sleep_pose = p(
        root=(1.5, 0.0, -1.45),
        root_loc=(0.45, 0.26, 0.3574),
        root_scale=(1.03, 0.86, 1.0),
        hips=(0.08, 0.0, 0.0),
        spine=(0.1, 0.0, 0.0),
        chest=(0.04, 0.0, 0.0),
        neck=(-0.505, 0.438, 0.249),
        head=(-0.759, 0.689, 0.288),
        ear_L_1=(0.0, 0.28, 0.0),
        ear_L_2=(0.0, 0.34, 0.0),
        ear_R_1=(0.0, -0.25, 0.0),
        ear_R_2=(0.0, -0.3, 0.0),
        arm_L_1=(-0.45, 0.25, 0.0),
        arm_L_2=(-1.75, 0.0, 0.0),
        hand_L=(0.25, 0.0, 0.0),
        arm_R_1=(-0.45, -0.25, 0.0),
        arm_R_2=(-1.75, 0.0, 0.0),
        hand_R=(0.25, 0.0, 0.0),
        leg_L_1=(0.4, 0.0, 0.0),
        leg_L_2=(-0.25, 0.0, 0.0),
        foot_L=(-0.55, 0.0, 0.0),
        leg_R_1=(0.4, 0.0, 0.0),
        leg_R_2=(-0.25, 0.0, 0.0),
        foot_R=(-0.55, 0.0, 0.0),
        tail_1=(0.0, -0.25, 0.0),
        tail_2=(0.0, -0.35, 0.0),
        tail_3=(0.0, -0.35, 0.0),
        antenna_1=(0.0, -1.1, 0.0),
        antenna_2=(0.0, -1.2, 0.0),
        antenna_3=(0.0, -0.65, 0.0),
        scarf_1=(0.25, 0.0, 0.0),
        scarf_2=(0.35, 0.0, 0.0),
    )
    clips["sleep_pose"] = sleep_pose

    # 1. idle_breath (loop 4s): respiración con peso
    clips["idle_breath"] = (
        dict(loop=True),
        [
            (
                0.0,
                p(
                    root_scale=(1.0, 1.0, 1.0),
                    hips=(0.0, 0.0, 0.0),
                    spine=(0.0, 0.0, 0.0),
                    chest=(0.0, 0.0, 0.0),
                    neck=(0.0, 0.0, 0.0),
                    head=(-0.01, 0.015, 0.0),
                    ear_L_1=(0.0, -0.02, 0.0),
                    ear_L_2=(0.0, -0.03, 0.0),
                    ear_R_1=(0.0, 0.02, 0.0),
                    ear_R_2=(0.0, 0.03, 0.0),
                    arm_L_1=(0.0, 0.02, 0.0),
                    arm_R_1=(0.0, -0.02, 0.0),
                    tail_1=(0.0, 0.02, 0.05),
                    tail_2=(0.0, 0.03, 0.08),
                    tail_3=(0.0, 0.02, 0.10),
                    antenna_1=(0.0, 0.03, 0.0),
                    antenna_2=(0.0, 0.04, 0.0),
                    scarf_1=(0.0, 0.0, 0.0),
                    scarf_2=(0.0, 0.0, 0.0),
                ),
            ),
            (
                1.0,
                p(
                    root_scale=(1.012, 1.012, 0.992),
                    spine=(0.012, 0.0, 0.0),
                    chest=(0.020, 0.0, 0.0),
                    head=(0.015, -0.01, 0.0),
                    ear_L_1=(0.0, 0.02, 0.0),
                    ear_L_2=(0.0, 0.02, 0.0),
                    ear_R_1=(0.0, -0.02, 0.0),
                    ear_R_2=(0.0, -0.02, 0.0),
                    arm_L_1=(0.01, -0.01, 0.0),
                    arm_R_1=(0.01, 0.01, 0.0),
                    tail_1=(0.0, -0.01, -0.04),
                    tail_2=(0.0, -0.01, -0.06),
                    tail_3=(0.0, 0.0, -0.08),
                    antenna_1=(0.0, -0.02, 0.0),
                    antenna_2=(0.0, -0.03, 0.0),
                    scarf_1=(-0.015, 0.0, 0.0),
                    scarf_2=(-0.025, 0.0, 0.0),
                ),
            ),
            (
                2.0,
                p(
                    root_scale=(1.0, 1.0, 1.0),
                    hips=(0.0, 0.0, 0.01),
                    spine=(0.0, 0.0, 0.0),
                    chest=(0.0, 0.0, 0.0),
                    head=(-0.01, -0.01, 0.01),
                    ear_L_1=(0.0, -0.01, 0.0),
                    ear_L_2=(0.0, -0.02, 0.0),
                    ear_R_1=(0.0, 0.01, 0.0),
                    ear_R_2=(0.0, 0.02, 0.0),
                    arm_L_1=(0.0, 0.01, 0.0),
                    arm_R_1=(0.0, -0.01, 0.0),
                    tail_1=(0.0, 0.02, 0.06),
                    tail_2=(0.0, 0.03, 0.09),
                    tail_3=(0.0, 0.02, 0.12),
                    antenna_1=(0.0, 0.03, 0.0),
                    antenna_2=(0.0, 0.04, 0.0),
                    scarf_1=(0.01, 0.0, 0.0),
                    scarf_2=(0.015, 0.0, 0.0),
                ),
            ),
            (
                3.0,
                p(
                    root_scale=(1.012, 1.012, 0.992),
                    spine=(0.012, 0.0, 0.0),
                    chest=(0.018, 0.0, 0.0),
                    head=(0.01, 0.015, 0.0),
                    ear_L_1=(0.0, 0.02, 0.0),
                    ear_L_2=(0.0, 0.01, 0.0),
                    ear_R_1=(0.0, -0.02, 0.0),
                    ear_R_2=(0.0, -0.01, 0.0),
                    arm_L_1=(0.01, -0.01, 0.0),
                    arm_R_1=(0.01, 0.01, 0.0),
                    tail_1=(0.0, -0.01, -0.03),
                    tail_2=(0.0, -0.01, -0.05),
                    tail_3=(0.0, 0.0, -0.06),
                    antenna_1=(0.0, -0.02, 0.0),
                    antenna_2=(0.0, -0.03, 0.0),
                    scarf_1=(-0.012, 0.0, 0.0),
                    scarf_2=(-0.02, 0.0, 0.0),
                ),
            ),
            (
                4.0,
                p(
                    root_scale=(1.0, 1.0, 1.0),
                    hips=(0.0, 0.0, 0.0),
                    spine=(0.0, 0.0, 0.0),
                    chest=(0.0, 0.0, 0.0),
                    neck=(0.0, 0.0, 0.0),
                    head=(-0.01, 0.015, 0.0),
                    ear_L_1=(0.0, -0.02, 0.0),
                    ear_L_2=(0.0, -0.03, 0.0),
                    ear_R_1=(0.0, 0.02, 0.0),
                    ear_R_2=(0.0, 0.03, 0.0),
                    arm_L_1=(0.0, 0.02, 0.0),
                    arm_R_1=(0.0, -0.02, 0.0),
                    tail_1=(0.0, 0.02, 0.05),
                    tail_2=(0.0, 0.03, 0.08),
                    tail_3=(0.0, 0.02, 0.10),
                    antenna_1=(0.0, 0.03, 0.0),
                    antenna_2=(0.0, 0.04, 0.0),
                    scarf_1=(0.0, 0.0, 0.0),
                    scarf_2=(0.0, 0.0, 0.0),
                ),
            ),
        ],
    )

    # 2. idle_look: mira a un lado con interés (3s)
    idle_pose = clips["idle_breath"][1][0][1]
    clips["idle_look"] = (
        dict(loop=False),
        [
            (0.0, idle_pose),
            (
                0.35,
                p(
                    root_scale=(1.0, 1.0, 1.0),
                    spine=(0.0, 0.0, 0.04),
                    chest=(0.0, 0.0, 0.05),
                    neck=(0.0, 0.0, 0.14),
                    head=(-0.03, 0.10, 0.36),
                    ear_L_1=(0.0, -0.10, 0.08),
                    ear_L_2=(0.0, -0.16, 0.10),
                    ear_R_1=(0.0, 0.02, 0.04),
                    ear_R_2=(0.0, 0.05, 0.04),
                    arm_L_1=(0.0, 0.03, 0.0),
                    arm_R_1=(0.0, -0.03, 0.0),
                    tail_1=(0.0, 0.04, 0.08),
                    tail_2=(0.0, 0.05, 0.14),
                    tail_3=(0.0, 0.02, 0.18),
                    antenna_1=(0.0, -0.03, 0.04),
                    antenna_2=(0.0, -0.04, 0.06),
                    scarf_1=(0.0, 0.02, 0.0),
                    scarf_2=(0.0, 0.03, 0.0),
                ),
            ),
            (
                1.0,
                p(
                    root_scale=(1.0, 1.0, 1.0),
                    spine=(0.0, 0.0, 0.04),
                    chest=(0.0, 0.0, 0.05),
                    neck=(0.0, 0.02, 0.15),
                    head=(-0.05, 0.14, 0.40),
                    ear_L_1=(0.0, -0.14, 0.08),
                    ear_L_2=(0.0, -0.20, 0.12),
                    ear_R_1=(0.0, 0.04, 0.04),
                    ear_R_2=(0.0, 0.08, 0.04),
                    arm_L_1=(0.0, 0.04, 0.0),
                    arm_R_1=(0.0, -0.04, 0.0),
                    tail_1=(0.0, 0.05, 0.10),
                    tail_2=(0.0, 0.06, 0.16),
                    tail_3=(0.0, 0.02, 0.20),
                    antenna_1=(0.0, -0.05, 0.05),
                    antenna_2=(0.0, -0.06, 0.08),
                    scarf_1=(0.0, 0.03, 0.0),
                    scarf_2=(0.0, 0.04, 0.0),
                ),
            ),
            (
                1.9,
                p(
                    root_scale=(1.0, 1.0, 1.0),
                    spine=(0.0, 0.0, 0.03),
                    chest=(0.0, 0.0, 0.04),
                    neck=(0.0, 0.0, 0.10),
                    head=(-0.02, 0.06, 0.26),
                    ear_L_1=(0.0, -0.06, 0.05),
                    ear_L_2=(0.0, -0.10, 0.07),
                    ear_R_1=(0.0, 0.02, 0.02),
                    ear_R_2=(0.0, 0.04, 0.02),
                    arm_L_1=(0.0, 0.03, 0.0),
                    arm_R_1=(0.0, -0.03, 0.0),
                    tail_1=(0.0, 0.03, 0.07),
                    tail_2=(0.0, 0.04, 0.11),
                    tail_3=(0.0, 0.02, 0.14),
                    antenna_1=(0.0, -0.02, 0.03),
                    antenna_2=(0.0, -0.03, 0.04),
                    scarf_1=(0.0, 0.01, 0.0),
                    scarf_2=(0.0, 0.02, 0.0),
                ),
            ),
            (3.0, idle_pose),
        ],
    )

    # 3. idle_shift: cambio de peso (3.6s)
    clips["idle_shift"] = (
        dict(loop=False),
        [
            (0.0, idle_pose),
            (
                0.7,
                p(
                    root_loc=(0.024, 0.0, 0.0),
                    root_scale=(1.0, 1.0, 1.0),
                    hips=(0.0, 0.07, 0.02),
                    spine=(0.0, -0.035, -0.015),
                    chest=(0.0, -0.02, -0.01),
                    neck=(0.0, -0.015, 0.0),
                    head=(0.0, -0.05, 0.06),
                    ear_L_1=(0.0, -0.05, 0.0),
                    ear_L_2=(0.0, -0.06, 0.0),
                    ear_R_1=(0.0, 0.06, 0.0),
                    ear_R_2=(0.0, 0.08, 0.0),
                    arm_L_1=(0.01, 0.03, 0.0),
                    arm_R_1=(0.01, -0.03, 0.0),
                    tail_1=(0.0, 0.02, -0.08),
                    tail_2=(0.0, 0.03, -0.12),
                    tail_3=(0.0, 0.03, -0.16),
                    antenna_1=(0.0, 0.06, 0.02),
                    antenna_2=(0.0, 0.08, 0.03),
                    scarf_1=(0.0, -0.03, 0.0),
                    scarf_2=(0.0, -0.04, 0.0),
                ),
            ),
            (
                1.4,
                p(
                    root_loc=(0.024, 0.0, 0.0),
                    root_scale=(1.0, 1.0, 1.0),
                    hips=(0.0, 0.07, 0.02),
                    spine=(0.0, -0.035, -0.015),
                    chest=(0.0, -0.02, -0.01),
                    neck=(0.0, -0.015, 0.0),
                    head=(0.01, -0.04, 0.04),
                    ear_L_1=(0.0, -0.04, 0.0),
                    ear_L_2=(0.0, -0.05, 0.0),
                    ear_R_1=(0.0, 0.05, 0.0),
                    ear_R_2=(0.0, 0.07, 0.0),
                    arm_L_1=(0.01, 0.03, 0.0),
                    arm_R_1=(0.01, -0.03, 0.0),
                    tail_1=(0.0, 0.02, 0.08),
                    tail_2=(0.0, 0.03, 0.12),
                    tail_3=(0.0, 0.03, 0.16),
                    antenna_1=(0.0, 0.05, -0.02),
                    antenna_2=(0.0, 0.07, -0.03),
                    scarf_1=(0.0, -0.025, 0.0),
                    scarf_2=(0.0, -0.035, 0.0),
                ),
            ),
            (
                2.4,
                p(
                    root_loc=(-0.020, 0.0, 0.0),
                    root_scale=(1.0, 1.0, 1.0),
                    hips=(0.0, -0.06, -0.02),
                    spine=(0.0, 0.03, 0.015),
                    chest=(0.0, 0.02, 0.01),
                    neck=(0.0, 0.015, 0.0),
                    head=(0.0, 0.05, -0.05),
                    ear_L_1=(0.0, -0.06, 0.0),
                    ear_L_2=(0.0, -0.08, 0.0),
                    ear_R_1=(0.0, 0.05, 0.0),
                    ear_R_2=(0.0, 0.06, 0.0),
                    arm_L_1=(0.01, 0.03, 0.0),
                    arm_R_1=(0.01, -0.03, 0.0),
                    tail_1=(0.0, 0.02, 0.06),
                    tail_2=(0.0, 0.03, 0.09),
                    tail_3=(0.0, 0.03, 0.12),
                    antenna_1=(0.0, -0.05, 0.02),
                    antenna_2=(0.0, -0.07, 0.03),
                    scarf_1=(0.0, 0.02, 0.0),
                    scarf_2=(0.0, 0.03, 0.0),
                ),
            ),
            (
                3.0,
                p(
                    root_loc=(-0.020, 0.0, 0.0),
                    root_scale=(1.0, 1.0, 1.0),
                    hips=(0.0, -0.06, -0.02),
                    spine=(0.0, 0.03, 0.015),
                    chest=(0.0, 0.02, 0.01),
                    neck=(0.0, 0.015, 0.0),
                    head=(0.01, 0.04, -0.04),
                    ear_L_1=(0.0, -0.05, 0.0),
                    ear_L_2=(0.0, -0.07, 0.0),
                    ear_R_1=(0.0, 0.04, 0.0),
                    ear_R_2=(0.0, 0.05, 0.0),
                    arm_L_1=(0.01, 0.03, 0.0),
                    arm_R_1=(0.01, -0.03, 0.0),
                    tail_1=(0.0, 0.02, -0.05),
                    tail_2=(0.0, 0.03, -0.08),
                    tail_3=(0.0, 0.03, -0.11),
                    antenna_1=(0.0, -0.04, -0.02),
                    antenna_2=(0.0, -0.06, -0.03),
                    scarf_1=(0.0, 0.015, 0.0),
                    scarf_2=(0.0, 0.02, 0.0),
                ),
            ),
            (3.6, idle_pose),
        ],
    )

    # 4. idle_yawn (2.4s): bostezo con estiramiento
    clips["idle_yawn"] = (
        dict(loop=False),
        [
            (0.0, idle_pose),
            (
                0.55,
                p(
                    root_scale=(0.99, 1.0, 1.01),
                    hips=(0.02, 0.0, 0.0),
                    spine=(-0.04, 0.0, 0.0),
                    chest=(-0.05, 0.0, 0.0),
                    neck=(-0.10, 0.0, 0.0),
                    head=(-0.22, 0.05, 0.04),
                    ear_L_1=(0.0, 0.06, 0.0),
                    ear_L_2=(0.0, 0.14, 0.0),
                    ear_R_1=(0.0, -0.06, 0.0),
                    ear_R_2=(0.0, -0.14, 0.0),
                    arm_L_1=(-0.25, 0.06, 0.0),
                    arm_L_2=(-0.25, 0.0, 0.0),
                    arm_R_1=(-0.25, -0.06, 0.0),
                    arm_R_2=(-0.25, 0.0, 0.0),
                    tail_1=(0.0, -0.04, 0.0),
                    tail_2=(0.0, -0.08, 0.0),
                    tail_3=(0.0, -0.08, 0.0),
                    antenna_1=(0.0, 0.10, 0.0),
                    antenna_2=(0.0, 0.14, 0.0),
                    scarf_1=(0.02, 0.0, 0.0),
                    scarf_2=(0.03, 0.0, 0.0),
                ),
            ),
            (
                1.25,
                p(
                    root_scale=(0.98, 0.99, 1.03),
                    hips=(-0.02, 0.0, 0.0),
                    spine=(-0.07, 0.0, 0.0),
                    chest=(-0.08, 0.0, 0.0),
                    neck=(-0.16, 0.0, 0.0),
                    head=(-0.30, 0.07, 0.02),
                    ear_L_1=(0.0, 0.10, 0.0),
                    ear_L_2=(0.0, 0.22, 0.0),
                    ear_R_1=(0.0, -0.10, 0.0),
                    ear_R_2=(0.0, -0.22, 0.0),
                    arm_L_1=(-0.55, 0.10, 0.0),
                    arm_L_2=(-0.45, 0.0, 0.0),
                    arm_R_1=(-0.55, -0.10, 0.0),
                    arm_R_2=(-0.45, 0.0, 0.0),
                    tail_1=(0.0, -0.06, 0.0),
                    tail_2=(0.0, -0.12, 0.0),
                    tail_3=(0.0, -0.14, 0.0),
                    antenna_1=(0.0, 0.16, 0.0),
                    antenna_2=(0.0, 0.22, 0.0),
                    scarf_1=(0.05, 0.0, 0.0),
                    scarf_2=(0.08, 0.0, 0.0),
                ),
            ),
            (
                1.8,
                p(
                    root_scale=(0.99, 1.0, 1.0),
                    spine=(0.02, 0.0, 0.0),
                    chest=(0.02, 0.0, 0.0),
                    neck=(0.04, 0.0, 0.0),
                    head=(0.10, 0.0, 0.0),
                    ear_L_1=(0.0, -0.02, 0.0),
                    ear_L_2=(0.0, -0.02, 0.0),
                    ear_R_1=(0.0, 0.02, 0.0),
                    ear_R_2=(0.0, 0.02, 0.0),
                    arm_L_1=(-0.10, 0.03, 0.0),
                    arm_R_1=(-0.10, -0.03, 0.0),
                    tail_1=(0.0, 0.0, 0.0),
                    tail_2=(0.0, 0.0, 0.0),
                    tail_3=(0.0, 0.0, 0.0),
                    antenna_1=(0.0, 0.04, 0.0),
                    antenna_2=(0.0, 0.06, 0.0),
                    scarf_1=(0.02, 0.0, 0.0),
                    scarf_2=(0.03, 0.0, 0.0),
                ),
            ),
            (2.4, idle_pose),
        ],
    )

    # 5. idle_stretch (2.8s): estiramiento de patitas
    clips["idle_stretch"] = (
        dict(loop=False),
        [
            (0.0, idle_pose),
            (
                0.6,
                p(
                    root_scale=(0.99, 1.02, 0.99),
                    hips=(0.03, 0.0, 0.0),
                    spine=(-0.05, 0.0, 0.0),
                    chest=(-0.06, 0.0, 0.0),
                    neck=(-0.08, 0.0, 0.0),
                    head=(-0.20, 0.0, 0.0),
                    ear_L_1=(0.0, 0.04, 0.0),
                    ear_L_2=(0.0, 0.10, 0.0),
                    ear_R_1=(0.0, -0.04, 0.0),
                    ear_R_2=(0.0, -0.10, 0.0),
                    arm_L_1=(-0.85, 0.22, 0.0),
                    arm_L_2=(-0.55, 0.0, 0.0),
                    arm_R_1=(-0.85, -0.22, 0.0),
                    arm_R_2=(-0.55, 0.0, 0.0),
                    tail_1=(0.0, -0.06, 0.0),
                    tail_2=(0.0, -0.12, 0.0),
                    tail_3=(0.0, -0.16, 0.0),
                    antenna_1=(0.0, 0.12, 0.0),
                    antenna_2=(0.0, 0.18, 0.0),
                    scarf_1=(0.04, 0.0, 0.0),
                    scarf_2=(0.06, 0.0, 0.0),
                ),
            ),
            (
                1.25,
                p(
                    root_loc=(0.0, 0.0, 0.02),
                    root_scale=(0.98, 1.02, 1.04),
                    hips=(-0.02, 0.0, 0.0),
                    spine=(-0.09, 0.0, 0.0),
                    chest=(-0.09, 0.0, 0.0),
                    neck=(-0.12, 0.0, 0.0),
                    head=(-0.28, 0.03, 0.10),
                    ear_L_1=(0.0, -0.06, 0.0),
                    ear_L_2=(0.0, -0.10, 0.0),
                    ear_R_1=(0.0, 0.06, 0.0),
                    ear_R_2=(0.0, 0.10, 0.0),
                    arm_L_1=(-1.15, 0.30, 0.0),
                    arm_L_2=(-0.70, 0.0, 0.0),
                    arm_R_1=(-1.15, -0.30, 0.0),
                    arm_R_2=(-0.70, 0.0, 0.0),
                    tail_1=(0.0, 0.10, 0.06),
                    tail_2=(0.0, 0.16, 0.10),
                    tail_3=(0.0, 0.16, 0.12),
                    antenna_1=(0.0, 0.16, -0.04),
                    antenna_2=(0.0, 0.24, -0.06),
                    scarf_1=(0.06, -0.03, 0.0),
                    scarf_2=(0.10, -0.05, 0.0),
                ),
            ),
            (
                1.85,
                p(
                    root_loc=(0.0, 0.0, 0.0),
                    root_scale=(1.01, 1.0, 1.0),
                    spine=(0.02, 0.02, 0.0),
                    chest=(0.02, 0.02, 0.0),
                    neck=(0.0, 0.03, 0.04),
                    head=(0.08, 0.08, -0.18),
                    ear_L_1=(0.0, -0.08, 0.04),
                    ear_L_2=(0.0, -0.14, 0.06),
                    ear_R_1=(0.0, 0.08, -0.04),
                    ear_R_2=(0.0, 0.14, -0.06),
                    arm_L_1=(-0.35, 0.08, 0.0),
                    arm_R_1=(-0.35, -0.08, 0.0),
                    tail_1=(0.0, 0.04, 0.10),
                    tail_2=(0.0, 0.06, 0.16),
                    tail_3=(0.0, 0.04, 0.20),
                    antenna_1=(0.0, -0.04, 0.04),
                    antenna_2=(0.0, -0.06, 0.06),
                    scarf_1=(0.02, 0.03, 0.0),
                    scarf_2=(0.03, 0.05, 0.0),
                ),
            ),
            (
                2.3,
                p(
                    root_scale=(1.0, 1.0, 1.0),
                    spine=(0.0, -0.025, 0.0),
                    chest=(0.0, -0.025, 0.0),
                    neck=(0.0, -0.03, -0.03),
                    head=(0.02, -0.07, 0.14),
                    ear_L_1=(0.0, 0.02, 0.0),
                    ear_L_2=(0.0, 0.04, 0.0),
                    ear_R_1=(0.0, -0.02, 0.0),
                    ear_R_2=(0.0, -0.04, 0.0),
                    arm_L_1=(-0.08, 0.04, 0.0),
                    arm_R_1=(-0.08, -0.04, 0.0),
                    tail_1=(0.0, 0.02, -0.08),
                    tail_2=(0.0, 0.03, -0.13),
                    tail_3=(0.0, 0.02, -0.16),
                    antenna_1=(0.0, 0.04, -0.04),
                    antenna_2=(0.0, 0.06, -0.06),
                    scarf_1=(-0.02, -0.02, 0.0),
                    scarf_2=(-0.03, -0.03, 0.0),
                ),
            ),
            (2.8, idle_pose),
        ],
    )

    # 6. greet_wave (2.4s): saludo con patita
    clips["greet_wave"] = (
        dict(loop=False),
        [
            (0.0, idle_pose),
            (
                0.30,
                p(
                    root_loc=(0.0, 0.0, -0.012),
                    root_scale=(1.03, 1.04, 0.96),
                    hips=(0.04, 0.0, 0.0),
                    spine=(0.05, 0.0, 0.0),
                    chest=(0.04, 0.0, 0.0),
                    head=(0.08, 0.06, -0.10),
                    ear_L_1=(0.0, 0.02, 0.0),
                    ear_L_2=(0.0, 0.05, 0.0),
                    ear_R_1=(0.0, -0.02, 0.0),
                    ear_R_2=(0.0, -0.05, 0.0),
                    arm_L_1=(0.25, 0.05, 0.0),
                    arm_L_2=(0.10, 0.0, 0.0),
                    arm_R_1=(0.10, -0.05, 0.0),
                    tail_1=(0.0, -0.02, 0.08),
                    tail_2=(0.0, -0.02, 0.12),
                    tail_3=(0.0, 0.0, 0.16),
                    antenna_1=(0.0, 0.08, 0.0),
                    antenna_2=(0.0, 0.12, 0.0),
                    scarf_1=(0.02, 0.0, 0.0),
                    scarf_2=(0.03, 0.0, 0.0),
                ),
            ),
            (
                0.65,
                p(
                    root_loc=(0.0, 0.0, 0.015),
                    root_scale=(0.97, 1.0, 1.04),
                    spine=(-0.03, 0.0, 0.0),
                    chest=(-0.03, 0.0, 0.0),
                    neck=(0.0, 0.04, 0.06),
                    head=(-0.06, 0.10, 0.18),
                    ear_L_1=(0.0, -0.30, 0.0),
                    ear_L_2=(0.0, -0.40, 0.0),
                    ear_R_1=(0.0, 0.30, 0.0),
                    ear_R_2=(0.0, 0.40, 0.0),
                    arm_L_1=(-1.55, -0.05, 0.85),
                    arm_L_2=(-0.55, 0.0, 0.35),
                    arm_R_1=(0.12, -0.06, 0.0),
                    tail_1=(0.0, 0.10, -0.16),
                    tail_2=(0.0, 0.14, -0.26),
                    tail_3=(0.0, 0.12, -0.34),
                    antenna_1=(0.0, -0.08, 0.0),
                    antenna_2=(0.0, -0.12, 0.0),
                    scarf_1=(-0.03, 0.02, 0.0),
                    scarf_2=(-0.05, 0.03, 0.0),
                ),
            ),
            (
                0.95,
                p(
                    root_loc=(0.0, 0.0, 0.010),
                    root_scale=(0.98, 1.0, 1.03),
                    spine=(-0.02, 0.0, 0.0),
                    chest=(-0.02, 0.0, 0.0),
                    neck=(0.0, 0.04, 0.06),
                    head=(-0.04, 0.08, 0.16),
                    ear_L_1=(0.0, -0.26, 0.0),
                    ear_L_2=(0.0, -0.34, 0.0),
                    ear_R_1=(0.0, 0.26, 0.0),
                    ear_R_2=(0.0, 0.34, 0.0),
                    arm_L_1=(-1.45, 0.10, 0.62),
                    arm_L_2=(-0.42, 0.0, 0.22),
                    arm_R_1=(0.12, -0.06, 0.0),
                    tail_1=(0.0, 0.10, 0.18),
                    tail_2=(0.0, 0.14, 0.30),
                    tail_3=(0.0, 0.12, 0.38),
                    antenna_1=(0.0, 0.06, 0.0),
                    antenna_2=(0.0, 0.08, 0.0),
                    scarf_1=(-0.02, -0.02, 0.0),
                    scarf_2=(-0.03, -0.03, 0.0),
                ),
            ),
            (
                1.25,
                p(
                    root_loc=(0.0, 0.0, 0.010),
                    root_scale=(0.98, 1.0, 1.03),
                    spine=(-0.02, 0.0, 0.0),
                    chest=(-0.02, 0.0, 0.0),
                    neck=(0.0, 0.04, 0.06),
                    head=(-0.04, 0.10, 0.18),
                    ear_L_1=(0.0, -0.28, 0.0),
                    ear_L_2=(0.0, -0.36, 0.0),
                    ear_R_1=(0.0, 0.28, 0.0),
                    ear_R_2=(0.0, 0.36, 0.0),
                    arm_L_1=(-1.58, -0.05, 0.88),
                    arm_L_2=(-0.56, 0.0, 0.36),
                    arm_R_1=(0.12, -0.06, 0.0),
                    tail_1=(0.0, 0.10, -0.18),
                    tail_2=(0.0, 0.14, -0.30),
                    tail_3=(0.0, 0.12, -0.38),
                    antenna_1=(0.0, -0.06, 0.0),
                    antenna_2=(0.0, -0.08, 0.0),
                    scarf_1=(-0.03, 0.02, 0.0),
                    scarf_2=(-0.05, 0.03, 0.0),
                ),
            ),
            (
                1.55,
                p(
                    root_loc=(0.0, 0.0, 0.008),
                    root_scale=(0.99, 1.0, 1.02),
                    spine=(-0.01, 0.0, 0.0),
                    chest=(-0.01, 0.0, 0.0),
                    neck=(0.0, 0.02, 0.04),
                    head=(-0.02, 0.06, 0.12),
                    ear_L_1=(0.0, -0.20, 0.0),
                    ear_L_2=(0.0, -0.26, 0.0),
                    ear_R_1=(0.0, 0.20, 0.0),
                    ear_R_2=(0.0, 0.26, 0.0),
                    arm_L_1=(-1.35, 0.02, 0.68),
                    arm_L_2=(-0.45, 0.0, 0.25),
                    arm_R_1=(0.06, -0.04, 0.0),
                    tail_1=(0.0, 0.08, 0.14),
                    tail_2=(0.0, 0.10, 0.22),
                    tail_3=(0.0, 0.08, 0.28),
                    antenna_1=(0.0, 0.04, 0.0),
                    antenna_2=(0.0, 0.06, 0.0),
                    scarf_1=(-0.02, 0.0, 0.0),
                    scarf_2=(-0.03, 0.0, 0.0),
                ),
            ),
            (
                1.95,
                p(
                    root_loc=(0.0, 0.0, -0.006),
                    root_scale=(1.015, 1.02, 0.985),
                    spine=(0.02, 0.0, 0.0),
                    chest=(0.02, 0.0, 0.0),
                    head=(0.04, 0.02, 0.03),
                    ear_L_1=(0.0, -0.06, 0.0),
                    ear_L_2=(0.0, -0.08, 0.0),
                    ear_R_1=(0.0, 0.06, 0.0),
                    ear_R_2=(0.0, 0.08, 0.0),
                    arm_L_1=(-0.28, -0.04, 0.08),
                    arm_L_2=(-0.10, 0.0, 0.02),
                    arm_R_1=(0.02, -0.02, 0.0),
                    tail_1=(0.0, 0.03, -0.06),
                    tail_2=(0.0, 0.04, -0.10),
                    tail_3=(0.0, 0.02, -0.12),
                    antenna_1=(0.0, 0.06, 0.0),
                    antenna_2=(0.0, 0.08, 0.0),
                    scarf_1=(0.02, 0.0, 0.0),
                    scarf_2=(0.03, 0.0, 0.0),
                ),
            ),
            (2.4, idle_pose),
        ],
    )

    # 7. happy_bounce (1.6s)
    clips["happy_bounce"] = (
        dict(loop=False),
        [
            (0.0, idle_pose),
            (
                0.28,
                p(
                    root_loc=(0.0, 0.0, -0.025),
                    root_scale=(1.06, 1.05, 0.92),
                    spine=(0.06, 0.0, 0.0),
                    chest=(0.05, 0.0, 0.0),
                    head=(0.06, 0.03, 0.0),
                    ear_L_1=(0.0, 0.10, 0.0),
                    ear_L_2=(0.0, 0.16, 0.0),
                    ear_R_1=(0.0, -0.10, 0.0),
                    ear_R_2=(0.0, -0.16, 0.0),
                    arm_L_1=(0.15, 0.06, 0.0),
                    arm_R_1=(0.15, -0.06, 0.0),
                    tail_1=(0.0, -0.02, 0.0),
                    tail_2=(0.0, -0.02, 0.0),
                    tail_3=(0.0, 0.0, 0.0),
                    antenna_1=(0.0, -0.10, 0.0),
                    antenna_2=(0.0, -0.16, 0.0),
                    scarf_1=(0.05, 0.0, 0.0),
                    scarf_2=(0.08, 0.0, 0.0),
                ),
            ),
            (
                0.55,
                p(
                    root_loc=(0.0, 0.0, 0.10),
                    root_scale=(0.94, 0.96, 1.09),
                    spine=(-0.05, 0.0, 0.0),
                    chest=(-0.05, 0.0, 0.0),
                    head=(-0.10, -0.02, 0.02),
                    ear_L_1=(0.0, -0.28, 0.0),
                    ear_L_2=(0.0, -0.40, 0.0),
                    ear_R_1=(0.0, 0.28, 0.0),
                    ear_R_2=(0.0, 0.40, 0.0),
                    arm_L_1=(-0.75, 0.28, 0.0),
                    arm_L_2=(-0.30, 0.0, 0.0),
                    arm_R_1=(-0.75, -0.28, 0.0),
                    arm_R_2=(-0.30, 0.0, 0.0),
                    tail_1=(0.0, 0.16, -0.22),
                    tail_2=(0.0, 0.22, -0.34),
                    tail_3=(0.0, 0.18, -0.42),
                    antenna_1=(0.0, -0.18, 0.0),
                    antenna_2=(0.0, -0.26, 0.0),
                    scarf_1=(-0.10, 0.02, 0.0),
                    scarf_2=(-0.16, 0.04, 0.0),
                ),
            ),
            (
                0.78,
                p(
                    root_loc=(0.0, 0.0, -0.018),
                    root_scale=(1.05, 1.04, 0.93),
                    spine=(0.05, 0.0, 0.0),
                    chest=(0.04, 0.0, 0.0),
                    head=(0.08, 0.0, 0.0),
                    ear_L_1=(0.0, 0.18, 0.0),
                    ear_L_2=(0.0, 0.24, 0.0),
                    ear_R_1=(0.0, -0.18, 0.0),
                    ear_R_2=(0.0, -0.24, 0.0),
                    arm_L_1=(-0.15, 0.12, 0.0),
                    arm_L_2=(0.05, 0.0, 0.0),
                    arm_R_1=(-0.15, -0.12, 0.0),
                    arm_R_2=(0.05, 0.0, 0.0),
                    tail_1=(0.0, -0.06, 0.10),
                    tail_2=(0.0, -0.06, 0.16),
                    tail_3=(0.0, -0.04, 0.20),
                    antenna_1=(0.0, 0.16, 0.0),
                    antenna_2=(0.0, 0.22, 0.0),
                    scarf_1=(0.10, -0.02, 0.0),
                    scarf_2=(0.16, -0.03, 0.0),
                ),
            ),
            (
                1.05,
                p(
                    root_loc=(0.0, 0.0, 0.035),
                    root_scale=(0.98, 0.99, 1.03),
                    spine=(-0.02, 0.0, 0.0),
                    chest=(-0.02, 0.0, 0.0),
                    head=(-0.04, 0.02, 0.0),
                    ear_L_1=(0.0, -0.10, 0.0),
                    ear_L_2=(0.0, -0.14, 0.0),
                    ear_R_1=(0.0, 0.10, 0.0),
                    ear_R_2=(0.0, 0.14, 0.0),
                    arm_L_1=(-0.25, 0.10, 0.0),
                    arm_R_1=(-0.25, -0.10, 0.0),
                    tail_1=(0.0, 0.06, 0.14),
                    tail_2=(0.0, 0.08, 0.22),
                    tail_3=(0.0, 0.06, 0.28),
                    antenna_1=(0.0, -0.06, 0.0),
                    antenna_2=(0.0, -0.08, 0.0),
                    scarf_1=(-0.04, 0.01, 0.0),
                    scarf_2=(-0.06, 0.02, 0.0),
                ),
            ),
            (
                1.30,
                p(
                    root_loc=(0.0, 0.0, -0.008),
                    root_scale=(1.015, 1.01, 0.985),
                    spine=(0.02, 0.0, 0.0),
                    chest=(0.015, 0.0, 0.0),
                    head=(0.02, 0.0, 0.0),
                    ear_L_1=(0.0, 0.04, 0.0),
                    ear_L_2=(0.0, 0.05, 0.0),
                    ear_R_1=(0.0, -0.04, 0.0),
                    ear_R_2=(0.0, -0.05, 0.0),
                    arm_L_1=(-0.06, 0.04, 0.0),
                    arm_R_1=(-0.06, -0.04, 0.0),
                    tail_1=(0.0, 0.02, -0.04),
                    tail_2=(0.0, 0.03, -0.06),
                    tail_3=(0.0, 0.02, -0.08),
                    antenna_1=(0.0, 0.06, 0.0),
                    antenna_2=(0.0, 0.08, 0.0),
                    scarf_1=(0.03, 0.0, 0.0),
                    scarf_2=(0.05, 0.0, 0.0),
                ),
            ),
            (1.6, idle_pose),
        ],
    )

    # 8. learn_eureka (2.4s): sorpresa, salto y aterrizaje con squash
    clips["learn_eureka"] = (
        dict(loop=False),
        [
            (0.0, idle_pose),
            (
                0.32,
                p(
                    root_loc=(0.0, 0.0, -0.035),
                    root_scale=(1.08, 1.06, 0.90),
                    hips=(0.08, 0.0, 0.0),
                    spine=(0.09, 0.0, 0.0),
                    chest=(0.07, 0.0, 0.0),
                    neck=(0.04, 0.0, 0.0),
                    head=(0.12, 0.02, 0.0),
                    ear_L_1=(0.0, 0.12, 0.0),
                    ear_L_2=(0.0, 0.20, 0.0),
                    ear_R_1=(0.0, -0.12, 0.0),
                    ear_R_2=(0.0, -0.20, 0.0),
                    arm_L_1=(0.25, 0.10, 0.0),
                    arm_R_1=(0.25, -0.10, 0.0),
                    tail_1=(0.0, -0.08, 0.0),
                    tail_2=(0.0, -0.14, 0.0),
                    tail_3=(0.0, -0.16, 0.0),
                    antenna_1=(0.0, -0.14, 0.0),
                    antenna_2=(0.0, -0.22, 0.0),
                    scarf_1=(0.08, 0.0, 0.0),
                    scarf_2=(0.12, 0.0, 0.0),
                ),
            ),
            (
                0.62,
                p(
                    root_loc=(0.0, 0.0, 0.20),
                    root_scale=(0.92, 0.94, 1.12),
                    hips=(-0.04, 0.0, 0.0),
                    spine=(-0.06, 0.0, 0.0),
                    chest=(-0.05, 0.0, 0.0),
                    neck=(-0.04, 0.0, 0.0),
                    head=(-0.14, 0.0, 0.0),
                    ear_L_1=(0.0, -0.36, 0.0),
                    ear_L_2=(0.0, -0.52, 0.0),
                    ear_R_1=(0.0, 0.36, 0.0),
                    ear_R_2=(0.0, 0.52, 0.0),
                    arm_L_1=(-1.15, 0.40, 0.0),
                    arm_L_2=(-0.50, 0.0, 0.0),
                    arm_R_1=(-1.15, -0.40, 0.0),
                    arm_R_2=(-0.50, 0.0, 0.0),
                    tail_1=(0.0, 0.24, -0.20),
                    tail_2=(0.0, 0.32, -0.32),
                    tail_3=(0.0, 0.28, -0.42),
                    antenna_1=(0.0, -0.22, 0.0),
                    antenna_2=(0.0, -0.32, 0.0),
                    scarf_1=(-0.14, 0.04, 0.0),
                    scarf_2=(-0.22, 0.06, 0.0),
                ),
            ),
            (
                0.82,
                p(
                    root_loc=(0.0, 0.0, 0.15),
                    root_scale=(0.95, 0.97, 1.08),
                    spine=(-0.03, 0.0, 0.0),
                    chest=(-0.02, 0.0, 0.0),
                    neck=(0.0, 0.0, 0.05),
                    head=(-0.06, 0.08, 0.12),
                    ear_L_1=(0.0, -0.28, 0.0),
                    ear_L_2=(0.0, -0.40, 0.0),
                    ear_R_1=(0.0, 0.28, 0.0),
                    ear_R_2=(0.0, 0.40, 0.0),
                    arm_L_1=(-1.05, 0.44, 0.0),
                    arm_R_1=(-1.05, -0.44, 0.0),
                    tail_1=(0.0, 0.22, 0.18),
                    tail_2=(0.0, 0.28, 0.28),
                    tail_3=(0.0, 0.24, 0.36),
                    antenna_1=(0.0, -0.16, 0.04),
                    antenna_2=(0.0, -0.24, 0.06),
                    scarf_1=(-0.12, -0.03, 0.0),
                    scarf_2=(-0.18, -0.05, 0.0),
                ),
            ),
            (
                1.02,
                p(
                    root_loc=(0.0, 0.0, -0.045),
                    root_scale=(1.09, 1.07, 0.88),
                    hips=(0.08, 0.0, 0.0),
                    spine=(0.08, 0.0, 0.0),
                    chest=(0.06, 0.0, 0.0),
                    neck=(0.03, 0.0, 0.0),
                    head=(0.10, -0.02, 0.0),
                    ear_L_1=(0.0, 0.20, 0.0),
                    ear_L_2=(0.0, 0.30, 0.0),
                    ear_R_1=(0.0, -0.20, 0.0),
                    ear_R_2=(0.0, -0.30, 0.0),
                    arm_L_1=(-0.35, 0.25, 0.0),
                    arm_L_2=(0.05, 0.0, 0.0),
                    arm_R_1=(-0.35, -0.25, 0.0),
                    arm_R_2=(0.05, 0.0, 0.0),
                    tail_1=(0.0, -0.04, 0.12),
                    tail_2=(0.0, 0.0, 0.20),
                    tail_3=(0.0, 0.0, 0.26),
                    antenna_1=(0.0, 0.18, 0.0),
                    antenna_2=(0.0, 0.28, 0.0),
                    scarf_1=(0.12, -0.02, 0.0),
                    scarf_2=(0.18, -0.03, 0.0),
                ),
            ),
            (
                1.32,
                p(
                    root_loc=(0.0, 0.0, 0.04),
                    root_scale=(0.98, 0.99, 1.03),
                    spine=(-0.02, 0.0, 0.0),
                    chest=(-0.02, 0.0, 0.0),
                    neck=(-0.02, 0.03, 0.04),
                    head=(-0.05, 0.08, 0.08),
                    ear_L_1=(0.0, -0.22, 0.0),
                    ear_L_2=(0.0, -0.30, 0.0),
                    ear_R_1=(0.0, 0.22, 0.0),
                    ear_R_2=(0.0, 0.30, 0.0),
                    arm_L_1=(-0.55, 0.28, 0.0),
                    arm_R_1=(-0.45, -0.22, 0.0),
                    tail_1=(0.0, 0.12, -0.16),
                    tail_2=(0.0, 0.16, -0.26),
                    tail_3=(0.0, 0.12, -0.32),
                    antenna_1=(0.0, -0.10, 0.0),
                    antenna_2=(0.0, -0.14, 0.0),
                    scarf_1=(-0.06, 0.02, 0.0),
                    scarf_2=(-0.08, 0.03, 0.0),
                ),
            ),
            (
                1.65,
                p(
                    root_loc=(0.0, 0.0, -0.012),
                    root_scale=(1.025, 1.02, 0.98),
                    spine=(0.02, 0.0, 0.0),
                    chest=(0.015, 0.0, 0.0),
                    neck=(0.0, 0.02, 0.03),
                    head=(0.0, 0.06, 0.05),
                    ear_L_1=(0.0, -0.12, 0.0),
                    ear_L_2=(0.0, -0.16, 0.0),
                    ear_R_1=(0.0, 0.12, 0.0),
                    ear_R_2=(0.0, 0.16, 0.0),
                    arm_L_1=(-0.25, 0.12, 0.0),
                    arm_R_1=(-0.20, -0.10, 0.0),
                    tail_1=(0.0, 0.05, 0.10),
                    tail_2=(0.0, 0.07, 0.16),
                    tail_3=(0.0, 0.05, 0.20),
                    antenna_1=(0.0, 0.08, 0.0),
                    antenna_2=(0.0, 0.12, 0.0),
                    scarf_1=(0.03, 0.0, 0.0),
                    scarf_2=(0.05, 0.0, 0.0),
                ),
            ),
            (
                1.95,
                p(
                    root_loc=(0.0, 0.0, 0.0),
                    root_scale=(1.0, 1.0, 1.0),
                    spine=(0.0, 0.0, 0.0),
                    chest=(0.0, 0.0, 0.0),
                    neck=(0.0, 0.02, 0.03),
                    head=(-0.02, 0.06, 0.06),
                    ear_L_1=(0.0, -0.16, 0.0),
                    ear_L_2=(0.0, -0.22, 0.0),
                    ear_R_1=(0.0, 0.16, 0.0),
                    ear_R_2=(0.0, 0.22, 0.0),
                    arm_L_1=(-0.15, 0.08, 0.0),
                    arm_R_1=(-0.12, -0.06, 0.0),
                    tail_1=(0.0, 0.08, -0.12),
                    tail_2=(0.0, 0.10, -0.20),
                    tail_3=(0.0, 0.08, -0.26),
                    antenna_1=(0.0, -0.06, 0.0),
                    antenna_2=(0.0, -0.08, 0.0),
                    scarf_1=(-0.03, 0.0, 0.0),
                    scarf_2=(-0.05, 0.0, 0.0),
                ),
            ),
            (2.4, idle_pose),
        ],
    )

    # 9. curious_tilt (2.2s)
    clips["curious_tilt"] = (
        dict(loop=False),
        [
            (0.0, idle_pose),
            (
                0.55,
                p(
                    root_scale=(1.0, 1.0, 1.0),
                    spine=(-0.01, -0.04, 0.03),
                    chest=(-0.01, -0.03, 0.04),
                    neck=(0.0, -0.06, 0.06),
                    head=(-0.05, -0.26, 0.12),
                    ear_L_1=(0.0, -0.28, 0.10),
                    ear_L_2=(0.0, -0.34, 0.14),
                    ear_R_1=(0.0, 0.08, 0.04),
                    ear_R_2=(0.0, 0.14, 0.06),
                    arm_L_1=(-0.20, 0.10, 0.0),
                    arm_L_2=(-0.10, 0.0, 0.0),
                    arm_R_1=(0.04, -0.04, 0.0),
                    tail_1=(0.0, 0.08, 0.10),
                    tail_2=(0.0, 0.12, 0.16),
                    tail_3=(0.0, 0.12, 0.22),
                    antenna_1=(0.0, -0.08, 0.06),
                    antenna_2=(0.0, -0.12, 0.10),
                    scarf_1=(0.0, -0.03, 0.0),
                    scarf_2=(0.0, -0.05, 0.0),
                ),
            ),
            (
                1.25,
                p(
                    root_scale=(1.0, 1.0, 1.0),
                    spine=(-0.01, -0.045, 0.03),
                    chest=(-0.01, -0.035, 0.04),
                    neck=(0.0, -0.07, 0.07),
                    head=(-0.07, -0.30, 0.15),
                    ear_L_1=(0.0, -0.32, 0.10),
                    ear_L_2=(0.0, -0.40, 0.14),
                    ear_R_1=(0.0, 0.10, 0.04),
                    ear_R_2=(0.0, 0.16, 0.06),
                    arm_L_1=(-0.24, 0.12, 0.0),
                    arm_L_2=(-0.12, 0.0, 0.0),
                    arm_R_1=(0.04, -0.05, 0.0),
                    tail_1=(0.0, 0.08, -0.08),
                    tail_2=(0.0, 0.12, -0.14),
                    tail_3=(0.0, 0.12, -0.20),
                    antenna_1=(0.0, -0.10, 0.06),
                    antenna_2=(0.0, -0.14, 0.10),
                    scarf_1=(0.0, -0.03, 0.0),
                    scarf_2=(0.0, -0.05, 0.0),
                ),
            ),
            (
                1.75,
                p(
                    root_scale=(1.0, 1.0, 1.0),
                    spine=(-0.005, -0.02, 0.015),
                    chest=(-0.005, -0.015, 0.02),
                    neck=(0.0, -0.03, 0.03),
                    head=(-0.03, -0.14, 0.08),
                    ear_L_1=(0.0, -0.16, 0.05),
                    ear_L_2=(0.0, -0.20, 0.07),
                    ear_R_1=(0.0, 0.04, 0.02),
                    ear_R_2=(0.0, 0.08, 0.03),
                    arm_L_1=(-0.10, 0.06, 0.0),
                    arm_L_2=(-0.05, 0.0, 0.0),
                    arm_R_1=(0.02, -0.02, 0.0),
                    tail_1=(0.0, 0.04, 0.06),
                    tail_2=(0.0, 0.06, 0.10),
                    tail_3=(0.0, 0.06, 0.14),
                    antenna_1=(0.0, -0.02, 0.02),
                    antenna_2=(0.0, -0.03, 0.04),
                    scarf_1=(0.0, -0.01, 0.0),
                    scarf_2=(0.0, -0.02, 0.0),
                ),
            ),
            (2.2, idle_pose),
        ],
    )

    # 10. confused_hmm (2.4s)
    clips["confused_hmm"] = (
        dict(loop=False),
        [
            (0.0, idle_pose),
            (
                0.45,
                p(
                    root_scale=(1.0, 1.0, 1.0),
                    spine=(0.01, 0.05, -0.03),
                    chest=(0.01, 0.04, -0.04),
                    neck=(0.02, 0.05, 0.05),
                    head=(0.04, 0.20, 0.10),
                    ear_L_1=(0.0, -0.04, 0.0),
                    ear_L_2=(0.0, -0.02, 0.0),
                    ear_R_1=(0.0, 0.24, 0.0),
                    ear_R_2=(0.0, 0.34, 0.04),
                    arm_L_1=(-0.18, 0.20, 0.0),
                    arm_L_2=(0.05, 0.0, 0.0),
                    arm_R_1=(-0.10, -0.18, 0.0),
                    tail_1=(0.0, -0.02, 0.0),
                    tail_2=(0.0, -0.04, 0.0),
                    tail_3=(0.0, -0.04, 0.0),
                    antenna_1=(0.0, 0.10, 0.04),
                    antenna_2=(0.0, 0.16, 0.06),
                    scarf_1=(0.02, 0.02, 0.0),
                    scarf_2=(0.03, 0.03, 0.0),
                ),
            ),
            (
                0.95,
                p(
                    root_scale=(1.0, 1.0, 1.0),
                    spine=(0.01, 0.05, -0.03),
                    chest=(0.01, 0.04, -0.04),
                    neck=(0.02, 0.04, -0.06),
                    head=(0.05, 0.16, -0.12),
                    ear_L_1=(0.0, -0.02, 0.0),
                    ear_L_2=(0.0, 0.02, 0.0),
                    ear_R_1=(0.0, 0.26, 0.0),
                    ear_R_2=(0.0, 0.36, 0.04),
                    arm_L_1=(-0.16, 0.22, 0.0),
                    arm_L_2=(0.05, 0.0, 0.0),
                    arm_R_1=(-0.08, -0.20, 0.0),
                    tail_1=(0.0, 0.0, 0.06),
                    tail_2=(0.0, 0.0, 0.10),
                    tail_3=(0.0, 0.0, 0.12),
                    antenna_1=(0.0, 0.06, -0.05),
                    antenna_2=(0.0, 0.10, -0.08),
                    scarf_1=(0.02, -0.02, 0.0),
                    scarf_2=(0.03, -0.03, 0.0),
                ),
            ),
            (
                1.4,
                p(
                    root_scale=(1.0, 1.0, 1.0),
                    spine=(0.015, 0.05, -0.03),
                    chest=(0.015, 0.04, -0.04),
                    neck=(0.02, 0.05, 0.05),
                    head=(0.06, 0.20, 0.10),
                    ear_L_1=(0.0, -0.04, 0.0),
                    ear_L_2=(0.0, 0.0, 0.0),
                    ear_R_1=(0.0, 0.26, 0.0),
                    ear_R_2=(0.0, 0.36, 0.04),
                    arm_L_1=(-0.14, 0.20, 0.0),
                    arm_L_2=(0.05, 0.0, 0.0),
                    arm_R_1=(-0.08, -0.18, 0.0),
                    tail_1=(0.0, -0.02, 0.0),
                    tail_2=(0.0, -0.03, 0.0),
                    tail_3=(0.0, -0.03, 0.0),
                    antenna_1=(0.0, 0.10, 0.04),
                    antenna_2=(0.0, 0.16, 0.06),
                    scarf_1=(0.02, 0.02, 0.0),
                    scarf_2=(0.03, 0.03, 0.0),
                ),
            ),
            (
                1.95,
                p(
                    root_scale=(1.0, 1.0, 1.0),
                    spine=(0.005, 0.02, -0.01),
                    chest=(0.005, 0.015, -0.01),
                    neck=(0.01, 0.02, 0.02),
                    head=(0.02, 0.08, 0.04),
                    ear_L_1=(0.0, -0.02, 0.0),
                    ear_L_2=(0.0, 0.0, 0.0),
                    ear_R_1=(0.0, 0.12, 0.0),
                    ear_R_2=(0.0, 0.18, 0.02),
                    arm_L_1=(-0.06, 0.10, 0.0),
                    arm_L_2=(0.02, 0.0, 0.0),
                    arm_R_1=(-0.04, -0.09, 0.0),
                    tail_1=(0.0, 0.0, 0.02),
                    tail_2=(0.0, 0.0, 0.03),
                    tail_3=(0.0, 0.0, 0.04),
                    antenna_1=(0.0, 0.04, 0.02),
                    antenna_2=(0.0, 0.06, 0.03),
                    scarf_1=(0.01, 0.01, 0.0),
                    scarf_2=(0.01, 0.015, 0.0),
                ),
            ),
            (2.4, idle_pose),
        ],
    )

    # 11. think_paw (loop 2.8s): patita a la barbilla, mira arriba
    clips["think_paw"] = (
        dict(loop=True),
        [
            (
                0.0,
                p(
                    root_scale=(1.0, 1.0, 1.0),
                    spine=(-0.02, -0.03, 0.03),
                    chest=(-0.02, -0.02, 0.04),
                    neck=(-0.03, -0.02, 0.08),
                    head=(-0.14, -0.10, 0.14),
                    ear_L_1=(0.0, -0.24, 0.06),
                    ear_L_2=(0.0, -0.30, 0.10),
                    ear_R_1=(0.0, 0.06, 0.02),
                    ear_R_2=(0.0, 0.12, 0.04),
                    arm_L_1=(-1.35, 0.58, 0.20),
                    arm_L_2=(-0.72, -0.10, 0.10),
                    arm_R_1=(0.06, -0.06, 0.0),
                    arm_R_2=(0.02, 0.0, 0.0),
                    tail_1=(0.0, 0.04, 0.06),
                    tail_2=(0.0, 0.06, 0.10),
                    tail_3=(0.0, 0.05, 0.14),
                    antenna_1=(0.0, -0.06, 0.04),
                    antenna_2=(0.0, -0.10, 0.06),
                    scarf_1=(0.0, -0.02, 0.0),
                    scarf_2=(0.0, -0.03, 0.0),
                ),
            ),
            (
                1.4,
                p(
                    root_scale=(1.0, 1.0, 1.0),
                    spine=(-0.025, -0.035, 0.035),
                    chest=(-0.025, -0.025, 0.045),
                    neck=(-0.035, -0.025, 0.09),
                    head=(-0.17, -0.12, 0.16),
                    ear_L_1=(0.0, -0.28, 0.06),
                    ear_L_2=(0.0, -0.36, 0.10),
                    ear_R_1=(0.0, 0.08, 0.02),
                    ear_R_2=(0.0, 0.14, 0.04),
                    arm_L_1=(-1.40, 0.60, 0.22),
                    arm_L_2=(-0.76, -0.10, 0.10),
                    arm_R_1=(0.06, -0.06, 0.0),
                    arm_R_2=(0.02, 0.0, 0.0),
                    tail_1=(0.0, 0.04, -0.06),
                    tail_2=(0.0, 0.06, -0.10),
                    tail_3=(0.0, 0.05, -0.14),
                    antenna_1=(0.0, -0.08, 0.04),
                    antenna_2=(0.0, -0.12, 0.06),
                    scarf_1=(0.0, -0.02, 0.0),
                    scarf_2=(0.0, -0.03, 0.0),
                ),
            ),
            (
                2.8,
                p(
                    root_scale=(1.0, 1.0, 1.0),
                    spine=(-0.02, -0.03, 0.03),
                    chest=(-0.02, -0.02, 0.04),
                    neck=(-0.03, -0.02, 0.08),
                    head=(-0.14, -0.10, 0.14),
                    ear_L_1=(0.0, -0.24, 0.06),
                    ear_L_2=(0.0, -0.30, 0.10),
                    ear_R_1=(0.0, 0.06, 0.02),
                    ear_R_2=(0.0, 0.12, 0.04),
                    arm_L_1=(-1.35, 0.58, 0.20),
                    arm_L_2=(-0.72, -0.10, 0.10),
                    arm_R_1=(0.06, -0.06, 0.0),
                    arm_R_2=(0.02, 0.0, 0.0),
                    tail_1=(0.0, 0.04, 0.06),
                    tail_2=(0.0, 0.06, 0.10),
                    tail_3=(0.0, 0.05, 0.14),
                    antenna_1=(0.0, -0.06, 0.04),
                    antenna_2=(0.0, -0.10, 0.06),
                    scarf_1=(0.0, -0.02, 0.0),
                    scarf_2=(0.0, -0.03, 0.0),
                ),
            ),
        ],
    )

    # 12. speaking_base (loop 2.8s): gesto conversacional sutil
    clips["speaking_base"] = (
        dict(loop=True),
        [
            (
                0.0,
                p(
                    root_scale=(1.0, 1.0, 1.0),
                    spine=(0.0, 0.0, 0.02),
                    chest=(0.0, 0.0, 0.03),
                    neck=(0.02, 0.02, 0.02),
                    head=(0.02, 0.04, 0.06),
                    ear_L_1=(0.0, -0.10, 0.02),
                    ear_L_2=(0.0, -0.14, 0.04),
                    ear_R_1=(0.0, 0.10, -0.02),
                    ear_R_2=(0.0, 0.14, -0.04),
                    arm_L_1=(-0.22, 0.12, 0.0),
                    arm_L_2=(-0.10, 0.0, 0.0),
                    arm_R_1=(-0.10, -0.08, 0.0),
                    arm_R_2=(-0.05, 0.0, 0.0),
                    tail_1=(0.0, 0.04, 0.06),
                    tail_2=(0.0, 0.06, 0.10),
                    tail_3=(0.0, 0.04, 0.14),
                    antenna_1=(0.0, -0.04, 0.02),
                    antenna_2=(0.0, -0.06, 0.04),
                    scarf_1=(-0.01, 0.0, 0.0),
                    scarf_2=(-0.02, 0.0, 0.0),
                ),
            ),
            (
                0.7,
                p(
                    root_scale=(1.006, 1.006, 0.997),
                    spine=(-0.005, -0.02, 0.03),
                    chest=(-0.005, -0.015, 0.04),
                    neck=(-0.02, 0.0, 0.0),
                    head=(-0.06, 0.0, 0.02),
                    ear_L_1=(0.0, -0.06, 0.0),
                    ear_L_2=(0.0, -0.08, 0.02),
                    ear_R_1=(0.0, 0.14, 0.0),
                    ear_R_2=(0.0, 0.20, 0.0),
                    arm_L_1=(-0.30, 0.16, 0.04),
                    arm_L_2=(-0.16, 0.0, 0.0),
                    arm_R_1=(-0.06, -0.06, 0.0),
                    arm_R_2=(-0.03, 0.0, 0.0),
                    tail_1=(0.0, 0.05, -0.06),
                    tail_2=(0.0, 0.07, -0.10),
                    tail_3=(0.0, 0.05, -0.14),
                    antenna_1=(0.0, -0.02, -0.02),
                    antenna_2=(0.0, -0.03, -0.04),
                    scarf_1=(-0.02, 0.01, 0.0),
                    scarf_2=(-0.03, 0.02, 0.0),
                ),
            ),
            (
                1.4,
                p(
                    root_scale=(1.0, 1.0, 1.0),
                    spine=(0.0, 0.02, 0.0),
                    chest=(0.0, 0.015, 0.01),
                    neck=(0.02, 0.03, 0.04),
                    head=(0.05, 0.06, 0.10),
                    ear_L_1=(0.0, -0.14, 0.02),
                    ear_L_2=(0.0, -0.20, 0.04),
                    ear_R_1=(0.0, 0.08, -0.02),
                    ear_R_2=(0.0, 0.10, -0.04),
                    arm_L_1=(-0.16, 0.08, 0.0),
                    arm_L_2=(-0.08, 0.0, 0.0),
                    arm_R_1=(-0.20, -0.12, -0.04),
                    arm_R_2=(-0.10, 0.0, 0.0),
                    tail_1=(0.0, 0.04, 0.08),
                    tail_2=(0.0, 0.06, 0.12),
                    tail_3=(0.0, 0.04, 0.16),
                    antenna_1=(0.0, -0.02, 0.02),
                    antenna_2=(0.0, -0.04, 0.04),
                    scarf_1=(-0.01, -0.01, 0.0),
                    scarf_2=(-0.02, -0.02, 0.0),
                ),
            ),
            (
                2.1,
                p(
                    root_scale=(1.006, 1.006, 0.997),
                    spine=(-0.005, 0.01, 0.02),
                    chest=(-0.005, 0.01, 0.03),
                    neck=(0.0, 0.0, 0.0),
                    head=(-0.03, 0.02, 0.03),
                    ear_L_1=(0.0, -0.06, 0.0),
                    ear_L_2=(0.0, -0.10, 0.02),
                    ear_R_1=(0.0, 0.14, 0.0),
                    ear_R_2=(0.0, 0.20, 0.0),
                    arm_L_1=(-0.10, 0.06, 0.0),
                    arm_L_2=(-0.05, 0.0, 0.0),
                    arm_R_1=(-0.24, -0.14, 0.0),
                    arm_R_2=(-0.12, 0.0, 0.0),
                    tail_1=(0.0, 0.04, -0.04),
                    tail_2=(0.0, 0.06, -0.08),
                    tail_3=(0.0, 0.04, -0.10),
                    antenna_1=(0.0, -0.04, 0.0),
                    antenna_2=(0.0, -0.06, 0.0),
                    scarf_1=(-0.01, 0.01, 0.0),
                    scarf_2=(-0.02, 0.015, 0.0),
                ),
            ),
            (
                2.8,
                p(
                    root_scale=(1.0, 1.0, 1.0),
                    spine=(0.0, 0.0, 0.02),
                    chest=(0.0, 0.0, 0.03),
                    neck=(0.02, 0.02, 0.02),
                    head=(0.02, 0.04, 0.06),
                    ear_L_1=(0.0, -0.10, 0.02),
                    ear_L_2=(0.0, -0.14, 0.04),
                    ear_R_1=(0.0, 0.10, -0.02),
                    ear_R_2=(0.0, 0.14, -0.04),
                    arm_L_1=(-0.22, 0.12, 0.0),
                    arm_L_2=(-0.10, 0.0, 0.0),
                    arm_R_1=(-0.10, -0.08, 0.0),
                    arm_R_2=(-0.05, 0.0, 0.0),
                    tail_1=(0.0, 0.04, 0.06),
                    tail_2=(0.0, 0.06, 0.10),
                    tail_3=(0.0, 0.04, 0.14),
                    antenna_1=(0.0, -0.04, 0.02),
                    antenna_2=(0.0, -0.06, 0.04),
                    scarf_1=(-0.01, 0.0, 0.0),
                    scarf_2=(-0.02, 0.0, 0.0),
                ),
            ),
        ],
    )

    # 13. listening_base (loop 2.8s): atención, orejas arriba, inclinación
    clips["listening_base"] = (
        dict(loop=True),
        [
            (
                0.0,
                p(
                    root_scale=(1.0, 1.0, 1.0),
                    spine=(0.04, 0.02, 0.02),
                    chest=(0.03, 0.015, 0.02),
                    neck=(-0.03, 0.02, 0.02),
                    head=(-0.04, 0.06, 0.04),
                    ear_L_1=(0.0, -0.34, 0.06),
                    ear_L_2=(0.0, -0.44, 0.08),
                    ear_R_1=(0.0, 0.34, -0.06),
                    ear_R_2=(0.0, 0.44, -0.08),
                    arm_L_1=(-0.20, 0.14, 0.0),
                    arm_L_2=(-0.08, 0.0, 0.0),
                    arm_R_1=(-0.20, -0.14, 0.0),
                    arm_R_2=(-0.08, 0.0, 0.0),
                    tail_1=(0.0, 0.06, -0.08),
                    tail_2=(0.0, 0.09, -0.12),
                    tail_3=(0.0, 0.08, -0.16),
                    antenna_1=(0.0, -0.10, 0.02),
                    antenna_2=(0.0, -0.14, 0.04),
                    scarf_1=(0.015, 0.0, 0.0),
                    scarf_2=(0.02, 0.0, 0.0),
                ),
            ),
            (
                0.9,
                p(
                    root_scale=(1.008, 1.008, 0.995),
                    spine=(0.045, 0.0, 0.01),
                    chest=(0.035, 0.0, 0.01),
                    neck=(-0.04, -0.02, 0.0),
                    head=(-0.06, -0.04, 0.02),
                    ear_L_1=(0.0, -0.40, 0.08),
                    ear_L_2=(0.0, -0.52, 0.10),
                    ear_R_1=(0.0, 0.38, -0.04),
                    ear_R_2=(0.0, 0.48, -0.06),
                    arm_L_1=(-0.16, 0.12, 0.0),
                    arm_L_2=(-0.06, 0.0, 0.0),
                    arm_R_1=(-0.16, -0.12, 0.0),
                    arm_R_2=(-0.06, 0.0, 0.0),
                    tail_1=(0.0, 0.06, 0.08),
                    tail_2=(0.0, 0.09, 0.12),
                    tail_3=(0.0, 0.08, 0.16),
                    antenna_1=(0.0, -0.14, -0.03),
                    antenna_2=(0.0, -0.20, -0.05),
                    scarf_1=(0.01, -0.015, 0.0),
                    scarf_2=(0.015, -0.02, 0.0),
                ),
            ),
            (
                1.85,
                p(
                    root_scale=(1.0, 1.0, 1.0),
                    spine=(0.04, 0.025, 0.03),
                    chest=(0.03, 0.02, 0.02),
                    neck=(-0.03, 0.03, 0.03),
                    head=(-0.03, 0.08, 0.06),
                    ear_L_1=(0.0, -0.32, 0.04),
                    ear_L_2=(0.0, -0.42, 0.06),
                    ear_R_1=(0.0, 0.36, -0.06),
                    ear_R_2=(0.0, 0.47, -0.08),
                    arm_L_1=(-0.20, 0.14, 0.0),
                    arm_L_2=(-0.08, 0.0, 0.0),
                    arm_R_1=(-0.20, -0.14, 0.0),
                    arm_R_2=(-0.08, 0.0, 0.0),
                    tail_1=(0.0, 0.06, -0.06),
                    tail_2=(0.0, 0.09, -0.10),
                    tail_3=(0.0, 0.08, -0.12),
                    antenna_1=(0.0, -0.08, 0.03),
                    antenna_2=(0.0, -0.12, 0.05),
                    scarf_1=(0.015, 0.015, 0.0),
                    scarf_2=(0.02, 0.02, 0.0),
                ),
            ),
            (
                2.8,
                p(
                    root_scale=(1.0, 1.0, 1.0),
                    spine=(0.04, 0.02, 0.02),
                    chest=(0.03, 0.015, 0.02),
                    neck=(-0.03, 0.02, 0.02),
                    head=(-0.04, 0.06, 0.04),
                    ear_L_1=(0.0, -0.34, 0.06),
                    ear_L_2=(0.0, -0.44, 0.08),
                    ear_R_1=(0.0, 0.34, -0.06),
                    ear_R_2=(0.0, 0.44, -0.08),
                    arm_L_1=(-0.20, 0.14, 0.0),
                    arm_L_2=(-0.08, 0.0, 0.0),
                    arm_R_1=(-0.20, -0.14, 0.0),
                    arm_R_2=(-0.08, 0.0, 0.0),
                    tail_1=(0.0, 0.06, -0.08),
                    tail_2=(0.0, 0.09, -0.12),
                    tail_3=(0.0, 0.08, -0.16),
                    antenna_1=(0.0, -0.10, 0.02),
                    antenna_2=(0.0, -0.14, 0.04),
                    scarf_1=(0.015, 0.0, 0.0),
                    scarf_2=(0.02, 0.0, 0.0),
                ),
            ),
        ],
    )

    # 14. error_deflate (2.4s, se queda encogida)
    error_pose = p(
        root_loc=(0.0, 0.0, -0.018),
        root_scale=(1.02, 1.02, 0.97),
        hips=(0.05, 0.0, 0.0),
        spine=(0.10, 0.0, 0.0),
        chest=(0.08, 0.0, 0.0),
        neck=(0.14, 0.0, 0.0),
        head=(0.24, 0.06, -0.04),
        ear_L_1=(0.0, 0.24, 0.0),
        ear_L_2=(0.0, 0.40, 0.0),
        ear_R_1=(0.0, -0.24, 0.0),
        ear_R_2=(0.0, -0.40, 0.0),
        arm_L_1=(0.18, 0.02, 0.0),
        arm_L_2=(0.05, 0.0, 0.0),
        arm_R_1=(0.18, -0.02, 0.0),
        arm_R_2=(0.05, 0.0, 0.0),
        tail_1=(0.0, -0.14, 0.0),
        tail_2=(0.0, -0.22, 0.0),
        tail_3=(0.0, -0.24, 0.0),
        antenna_1=(0.0, 0.22, 0.0),
        antenna_2=(0.0, 0.32, 0.0),
        antenna_3=(0.0, 0.20, 0.0),
        scarf_1=(0.04, 0.0, 0.0),
        scarf_2=(0.06, 0.0, 0.0),
    )
    clips["error_deflate"] = (
        dict(loop=False, hold=True),
        [
            (0.0, idle_pose),
            (
                0.25,
                p(
                    root_loc=(0.0, 0.0, 0.012),
                    root_scale=(0.98, 0.99, 1.03),
                    spine=(-0.04, 0.0, 0.0),
                    chest=(-0.03, 0.0, 0.0),
                    neck=(0.04, 0.0, 0.0),
                    head=(-0.08, 0.0, 0.0),
                    ear_L_1=(0.0, -0.16, 0.0),
                    ear_L_2=(0.0, -0.22, 0.0),
                    ear_R_1=(0.0, 0.16, 0.0),
                    ear_R_2=(0.0, 0.22, 0.0),
                    arm_L_1=(-0.20, 0.12, 0.0),
                    arm_R_1=(-0.20, -0.12, 0.0),
                    tail_1=(0.0, 0.06, 0.0),
                    tail_2=(0.0, 0.10, 0.0),
                    tail_3=(0.0, 0.10, 0.0),
                    antenna_1=(0.0, -0.12, 0.0),
                    antenna_2=(0.0, -0.18, 0.0),
                    scarf_1=(-0.03, 0.0, 0.0),
                    scarf_2=(-0.05, 0.0, 0.0),
                ),
            ),
            (0.95, error_pose),
            (1.5, error_pose),
            (2.0, error_pose),
            (2.4, error_pose),
        ],
    )

    # 15. sleep_enter (sleep_loop lo define la Fase 2D; wake_stretch la Fase 2)
    # Fase 12: Pip se tumba de lado sobre el vientre en 2,8 s. El cuerpo gira
    # en el plano de la cámara (root rx=1.50, rz=-1.45) para que el lomo quede
    # horizontal (cabeza a la izquierda, grupa a la derecha); la cadena
    # cuello/cabeza se resuelve por clave para mantener la cara vertical hacia
    # la cámara mientras se recuesta. Cada clave lleva root_loc z medido para
    # no penetrar el suelo (QA de animación).
    clips["sleep_enter"] = (
        dict(loop=False, hold=True),
        [
            (0.0, idle_pose),
            (
                0.20,
                p(
                    root=(0.075, 0.0, -0.0725),
                    root_loc=(0.0225, 0.013, 0.0241),
                    root_scale=(1.002, 0.993, 1.0),
                    hips=(0.004, 0.0, 0.0),
                    spine=(0.005, 0.0, 0.0),
                    chest=(0.002, 0.0, 0.0),
                    neck=(-0.038, 0.001, 0.023),
                    head=(-0.058, 0.002, 0.034),
                    ear_L_1=(0.0, -0.008, 0.0),
                    ear_L_2=(0.0, -0.015, 0.0),
                    ear_R_1=(0.0, 0.009, 0.0),
                    ear_R_2=(0.0, 0.017, 0.0),
                    arm_L_1=(-0.018, 0.029, 0.0),
                    arm_L_2=(-0.07, 0.0, 0.0),
                    hand_L=(0.01, 0.0, 0.0),
                    arm_R_1=(-0.018, -0.029, 0.0),
                    arm_R_2=(-0.07, 0.0, 0.0),
                    hand_R=(0.01, 0.0, 0.0),
                    leg_L_1=(0.016, 0.0, 0.0),
                    leg_L_2=(-0.01, 0.0, 0.0),
                    foot_L=(-0.55, 0.0, 0.0),
                    leg_R_1=(0.016, 0.0, 0.0),
                    leg_R_2=(-0.01, 0.0, 0.0),
                    foot_R=(-0.55, 0.0, 0.0),
                    tail_1=(0.0, 0.009, 0.048),
                    tail_2=(0.0, 0.015, 0.077),
                    tail_3=(0.0, 0.005, 0.096),
                    antenna_1=(0.0, -0.015, 0.0),
                    antenna_2=(0.0, -0.01, 0.0),
                    antenna_3=(0.0, -0.026, 0.0),
                    scarf_1=(0.01, 0.0, 0.0),
                    scarf_2=(0.014, 0.0, 0.0),
                ),
            ),
            (
                0.45,
                p(
                    root=(0.15, 0.0, -0.145),
                    root_loc=(0.045, 0.026, 0.0366),
                    root_scale=(1.003, 0.986, 1.0),
                    hips=(0.008, 0.0, 0.0),
                    spine=(0.01, 0.0, 0.0),
                    chest=(0.004, 0.0, 0.0),
                    neck=(-0.06, -0.003, 0.039),
                    head=(-0.091, -0.004, 0.058),
                    ear_L_1=(0.0, 0.01, 0.0),
                    ear_L_2=(0.0, 0.007, 0.0),
                    ear_R_1=(0.0, -0.007, 0.0),
                    ear_R_2=(0.0, -0.003, 0.0),
                    arm_L_1=(-0.045, 0.043, 0.0),
                    arm_L_2=(-0.175, 0.0, 0.0),
                    hand_L=(0.025, 0.0, 0.0),
                    arm_R_1=(-0.045, -0.043, 0.0),
                    arm_R_2=(-0.175, 0.0, 0.0),
                    hand_R=(0.025, 0.0, 0.0),
                    leg_L_1=(0.04, 0.0, 0.0),
                    leg_L_2=(-0.025, 0.0, 0.0),
                    foot_L=(-0.55, 0.0, 0.0),
                    leg_R_1=(0.04, 0.0, 0.0),
                    leg_R_2=(-0.025, 0.0, 0.0),
                    foot_R=(-0.55, 0.0, 0.0),
                    tail_1=(0.0, -0.007, 0.045),
                    tail_2=(0.0, -0.008, 0.072),
                    tail_3=(0.0, -0.017, 0.09),
                    antenna_1=(0.0, -0.083, 0.0),
                    antenna_2=(0.0, -0.084, 0.0),
                    antenna_3=(0.0, -0.065, 0.0),
                    scarf_1=(0.025, 0.0, 0.0),
                    scarf_2=(0.035, 0.0, 0.0),
                ),
            ),
            (
                0.68,
                p(
                    root=(0.42, 0.0, -0.406),
                    root_loc=(0.126, 0.0728, 0.0963),
                    root_scale=(1.008, 0.961, 1.0),
                    hips=(0.022, 0.0, 0.0),
                    spine=(0.028, 0.0, 0.0),
                    chest=(0.011, 0.0, 0.0),
                    neck=(-0.168, 0.019, 0.111),
                    head=(-0.251, 0.036, 0.165),
                    ear_L_1=(0.0, 0.046, 0.0),
                    ear_L_2=(0.0, 0.051, 0.0),
                    ear_R_1=(0.0, -0.039, 0.0),
                    ear_R_2=(0.0, -0.043, 0.0),
                    arm_L_1=(-0.099, 0.071, 0.0),
                    arm_L_2=(-0.385, 0.0, 0.0),
                    hand_L=(0.055, 0.0, 0.0),
                    arm_R_1=(-0.099, -0.071, 0.0),
                    arm_R_2=(-0.385, 0.0, 0.0),
                    hand_R=(0.055, 0.0, 0.0),
                    leg_L_1=(0.088, 0.0, 0.0),
                    leg_L_2=(-0.055, 0.0, 0.0),
                    foot_L=(-0.55, 0.0, 0.0),
                    leg_R_1=(0.088, 0.0, 0.0),
                    leg_R_2=(-0.055, 0.0, 0.0),
                    foot_R=(-0.55, 0.0, 0.0),
                    tail_1=(0.0, -0.039, 0.039),
                    tail_2=(0.0, -0.054, 0.062),
                    tail_3=(0.0, -0.061, 0.078),
                    antenna_1=(0.0, -0.219, 0.0),
                    antenna_2=(0.0, -0.233, 0.0),
                    antenna_3=(0.0, -0.143, 0.0),
                    scarf_1=(0.055, 0.0, 0.0),
                    scarf_2=(0.077, 0.0, 0.0),
                ),
            ),
            (
                1.00,
                p(
                    root=(0.75, 0.0, -0.725),
                    root_loc=(0.225, 0.13, 0.1709),
                    root_scale=(1.015, 0.93, 1.0),
                    hips=(0.04, 0.0, 0.0),
                    spine=(0.05, 0.0, 0.0),
                    chest=(0.02, 0.0, 0.0),
                    neck=(-0.297, 0.092, 0.188),
                    head=(-0.44, 0.157, 0.27),
                    ear_L_1=(0.0, 0.106, 0.0),
                    ear_L_2=(0.0, 0.125, 0.0),
                    ear_R_1=(0.0, -0.093, 0.0),
                    ear_R_2=(0.0, -0.109, 0.0),
                    arm_L_1=(-0.189, 0.117, 0.0),
                    arm_L_2=(-0.735, 0.0, 0.0),
                    hand_L=(0.105, 0.0, 0.0),
                    arm_R_1=(-0.189, -0.117, 0.0),
                    arm_R_2=(-0.735, 0.0, 0.0),
                    hand_R=(0.105, 0.0, 0.0),
                    leg_L_1=(0.168, 0.0, 0.0),
                    leg_L_2=(-0.105, 0.0, 0.0),
                    foot_L=(-0.55, 0.0, 0.0),
                    leg_R_1=(0.168, 0.0, 0.0),
                    leg_R_2=(-0.105, 0.0, 0.0),
                    foot_R=(-0.55, 0.0, 0.0),
                    tail_1=(0.0, -0.093, 0.029),
                    tail_2=(0.0, -0.13, 0.046),
                    tail_3=(0.0, -0.135, 0.058),
                    antenna_1=(0.0, -0.445, 0.0),
                    antenna_2=(0.0, -0.481, 0.0),
                    antenna_3=(0.0, -0.273, 0.0),
                    scarf_1=(0.105, 0.0, 0.0),
                    scarf_2=(0.147, 0.0, 0.0),
                ),
            ),
            (
                1.70,
                p(
                    root=(1.29, 0.0, -1.247),
                    root_loc=(0.387, 0.2236, 0.3264),
                    root_scale=(1.026, 0.88, 1.0),
                    hips=(0.069, 0.0, 0.0),
                    spine=(0.086, 0.0, 0.0),
                    chest=(0.034, 0.0, 0.0),
                    neck=(-0.456, 0.332, 0.257),
                    head=(-0.672, 0.531, 0.33),
                    ear_L_1=(0.0, 0.202, 0.0),
                    ear_L_2=(0.0, 0.244, 0.0),
                    ear_R_1=(0.0, -0.18, 0.0),
                    ear_R_2=(0.0, -0.214, 0.0),
                    arm_L_1=(-0.333, 0.19, 0.0),
                    arm_L_2=(-1.295, 0.0, 0.0),
                    hand_L=(0.185, 0.0, 0.0),
                    arm_R_1=(-0.333, -0.19, 0.0),
                    arm_R_2=(-1.295, 0.0, 0.0),
                    hand_R=(0.185, 0.0, 0.0),
                    leg_L_1=(0.296, 0.0, 0.0),
                    leg_L_2=(-0.185, 0.0, 0.0),
                    foot_L=(-0.55, 0.0, 0.0),
                    leg_R_1=(0.296, 0.0, 0.0),
                    leg_R_2=(-0.185, 0.0, 0.0),
                    foot_R=(-0.55, 0.0, 0.0),
                    tail_1=(0.0, -0.18, 0.013),
                    tail_2=(0.0, -0.251, 0.021),
                    tail_3=(0.0, -0.254, 0.026),
                    antenna_1=(0.0, -0.806, 0.0),
                    antenna_2=(0.0, -0.878, 0.0),
                    antenna_3=(0.0, -0.481, 0.0),
                    scarf_1=(0.185, 0.0, 0.0),
                    scarf_2=(0.259, 0.0, 0.0),
                ),
            ),
            (
                2.35,
                p(
                    root=(1.53, 0.0, -1.479),
                    root_loc=(0.459, 0.2652, 0.377),
                    root_scale=(1.031, 0.857, 1.0),
                    hips=(0.082, 0.0, 0.0),
                    spine=(0.102, 0.0, 0.0),
                    chest=(0.041, 0.0, 0.0),
                    neck=(-0.512, 0.452, 0.245),
                    head=(-0.773, 0.708, 0.277),
                    ear_L_1=(0.0, 0.274, 0.0),
                    ear_L_2=(0.0, 0.333, 0.0),
                    ear_R_1=(0.0, -0.245, 0.0),
                    ear_R_2=(0.0, -0.293, 0.0),
                    arm_L_1=(-0.441, 0.245, 0.0),
                    arm_L_2=(-1.715, 0.0, 0.0),
                    hand_L=(0.245, 0.0, 0.0),
                    arm_R_1=(-0.441, -0.245, 0.0),
                    arm_R_2=(-1.715, 0.0, 0.0),
                    hand_R=(0.245, 0.0, 0.0),
                    leg_L_1=(0.392, 0.0, 0.0),
                    leg_L_2=(-0.245, 0.0, 0.0),
                    foot_L=(-0.55, 0.0, 0.0),
                    leg_R_1=(0.392, 0.0, 0.0),
                    leg_R_2=(-0.245, 0.0, 0.0),
                    foot_R=(-0.55, 0.0, 0.0),
                    tail_1=(0.0, -0.245, 0.001),
                    tail_2=(0.0, -0.342, 0.002),
                    tail_3=(0.0, -0.343, 0.002),
                    antenna_1=(0.0, -1.077, 0.0),
                    antenna_2=(0.0, -1.175, 0.0),
                    antenna_3=(0.0, -0.637, 0.0),
                    scarf_1=(0.245, 0.0, 0.0),
                    scarf_2=(0.343, 0.0, 0.0),
                ),
            ),
            (2.80, sleep_pose),
        ],
    )

    clips["wake_stretch"] = (
        dict(loop=False),
        [
            (0.0, sleep_pose),
            (
                0.5,
                merge(
                    sleep_pose,
                    dict(
                        head=(0.10, 0.04, 0.04),
                        neck=(0.04, 0.0, 0.0),
                    ),
                ),
            ),
            (
                1.0,
                p(
                    root_loc=(0.0, 0.0, 0.010),
                    root_scale=(0.98, 1.0, 1.04),
                    spine=(-0.08, 0.0, 0.0),
                    chest=(-0.08, 0.0, 0.0),
                    neck=(-0.12, 0.0, 0.0),
                    head=(-0.24, 0.05, 0.08),
                    ear_L_1=(0.0, -0.10, 0.0),
                    ear_L_2=(0.0, -0.14, 0.0),
                    ear_R_1=(0.0, 0.10, 0.0),
                    ear_R_2=(0.0, 0.14, 0.0),
                    arm_L_1=(-0.95, 0.24, 0.0),
                    arm_L_2=(-0.55, 0.0, 0.0),
                    arm_R_1=(-0.95, -0.24, 0.0),
                    arm_R_2=(-0.55, 0.0, 0.0),
                    tail_1=(0.0, 0.08, 0.0),
                    tail_2=(0.0, 0.14, 0.0),
                    tail_3=(0.0, 0.14, 0.0),
                    antenna_1=(0.0, -0.10, 0.0),
                    antenna_2=(0.0, -0.16, 0.0),
                    scarf_1=(-0.05, 0.0, 0.0),
                    scarf_2=(-0.08, 0.0, 0.0),
                ),
            ),
            (
                1.45,
                p(
                    root_loc=(0.0, 0.0, 0.02),
                    root_scale=(0.97, 0.99, 1.05),
                    spine=(-0.10, 0.0, 0.0),
                    chest=(-0.10, 0.0, 0.0),
                    neck=(-0.15, 0.0, 0.0),
                    head=(-0.30, 0.04, 0.04),
                    ear_L_1=(0.0, -0.20, 0.0),
                    ear_L_2=(0.0, -0.28, 0.0),
                    ear_R_1=(0.0, 0.20, 0.0),
                    ear_R_2=(0.0, 0.28, 0.0),
                    arm_L_1=(-1.15, 0.28, 0.0),
                    arm_L_2=(-0.65, 0.0, 0.0),
                    arm_R_1=(-1.15, -0.28, 0.0),
                    arm_R_2=(-0.65, 0.0, 0.0),
                    tail_1=(0.0, 0.14, 0.0),
                    tail_2=(0.0, 0.22, 0.0),
                    tail_3=(0.0, 0.24, 0.0),
                    antenna_1=(0.0, -0.14, 0.0),
                    antenna_2=(0.0, -0.22, 0.0),
                    scarf_1=(-0.08, 0.0, 0.0),
                    scarf_2=(-0.12, 0.0, 0.0),
                ),
            ),
            (
                1.9,
                p(
                    root_loc=(0.0, 0.0, 0.0),
                    root_scale=(1.01, 1.0, 1.0),
                    spine=(0.02, 0.02, 0.0),
                    chest=(0.015, 0.02, 0.0),
                    neck=(0.0, 0.02, 0.04),
                    head=(0.04, 0.08, -0.14),
                    ear_L_1=(0.0, -0.24, 0.04),
                    ear_L_2=(0.0, -0.34, 0.06),
                    ear_R_1=(0.0, 0.24, -0.04),
                    ear_R_2=(0.0, 0.34, -0.06),
                    arm_L_1=(-0.35, 0.10, 0.0),
                    arm_L_2=(-0.15, 0.0, 0.0),
                    arm_R_1=(-0.35, -0.10, 0.0),
                    arm_R_2=(-0.15, 0.0, 0.0),
                    tail_1=(0.0, 0.04, 0.10),
                    tail_2=(0.0, 0.06, 0.16),
                    tail_3=(0.0, 0.04, 0.20),
                    antenna_1=(0.0, -0.04, 0.04),
                    antenna_2=(0.0, -0.06, 0.06),
                    scarf_1=(0.02, 0.02, 0.0),
                    scarf_2=(0.03, 0.03, 0.0),
                ),
            ),
            (
                2.25,
                p(
                    root_scale=(1.0, 1.0, 1.0),
                    spine=(0.0, -0.02, 0.0),
                    chest=(0.0, -0.02, 0.0),
                    neck=(0.0, -0.02, -0.03),
                    head=(0.02, -0.06, 0.10),
                    ear_L_1=(0.0, -0.16, 0.0),
                    ear_L_2=(0.0, -0.22, 0.0),
                    ear_R_1=(0.0, 0.16, 0.0),
                    ear_R_2=(0.0, 0.22, 0.0),
                    arm_L_1=(-0.10, 0.04, 0.0),
                    arm_R_1=(-0.10, -0.04, 0.0),
                    tail_1=(0.0, 0.04, -0.06),
                    tail_2=(0.0, 0.05, -0.10),
                    tail_3=(0.0, 0.04, -0.12),
                    antenna_1=(0.0, 0.04, -0.03),
                    antenna_2=(0.0, 0.06, -0.05),
                    scarf_1=(-0.02, -0.02, 0.0),
                    scarf_2=(-0.03, -0.03, 0.0),
                ),
            ),
            (2.7, idle_pose),
        ],
    )

    # 16. eat_chew (loop 1.6s)
    clips["eat_chew"] = (
        dict(loop=True),
        [
            (
                0.0,
                p(
                    root_loc=(0.0, 0.0, -0.008),
                    root_scale=(1.015, 1.02, 0.98),
                    spine=(0.08, 0.0, 0.0),
                    chest=(0.07, 0.0, 0.0),
                    neck=(0.08, 0.0, 0.0),
                    head=(0.18, 0.03, 0.0),
                    ear_L_1=(0.0, -0.14, 0.0),
                    ear_L_2=(0.0, -0.20, 0.0),
                    ear_R_1=(0.0, 0.14, 0.0),
                    ear_R_2=(0.0, 0.20, 0.0),
                    arm_L_1=(-0.40, 0.22, 0.0),
                    arm_L_2=(-0.30, 0.0, 0.0),
                    arm_R_1=(-0.40, -0.22, 0.0),
                    arm_R_2=(-0.30, 0.0, 0.0),
                    tail_1=(0.0, 0.10, 0.12),
                    tail_2=(0.0, 0.14, 0.20),
                    tail_3=(0.0, 0.12, 0.26),
                    antenna_1=(0.0, 0.08, 0.0),
                    antenna_2=(0.0, 0.12, 0.0),
                    scarf_1=(0.03, 0.0, 0.0),
                    scarf_2=(0.05, 0.0, 0.0),
                ),
            ),
            (
                0.4,
                p(
                    root_loc=(0.0, 0.0, -0.016),
                    root_scale=(1.025, 1.03, 0.965),
                    spine=(0.10, 0.0, 0.0),
                    chest=(0.09, 0.0, 0.0),
                    neck=(0.12, 0.0, 0.0),
                    head=(0.26, 0.05, 0.03),
                    ear_L_1=(0.0, -0.06, 0.0),
                    ear_L_2=(0.0, -0.10, 0.0),
                    ear_R_1=(0.0, 0.06, 0.0),
                    ear_R_2=(0.0, 0.10, 0.0),
                    arm_L_1=(-0.34, 0.20, 0.0),
                    arm_L_2=(-0.24, 0.0, 0.0),
                    arm_R_1=(-0.34, -0.20, 0.0),
                    arm_R_2=(-0.24, 0.0, 0.0),
                    tail_1=(0.0, 0.10, -0.12),
                    tail_2=(0.0, 0.14, -0.20),
                    tail_3=(0.0, 0.12, -0.26),
                    antenna_1=(0.0, 0.12, 0.0),
                    antenna_2=(0.0, 0.18, 0.0),
                    scarf_1=(0.04, 0.0, 0.0),
                    scarf_2=(0.07, 0.0, 0.0),
                ),
            ),
            (
                0.8,
                p(
                    root_loc=(0.0, 0.0, -0.006),
                    root_scale=(1.012, 1.015, 0.985),
                    spine=(0.075, 0.0, 0.01),
                    chest=(0.065, 0.0, 0.01),
                    neck=(0.07, 0.0, 0.02),
                    head=(0.17, 0.01, -0.04),
                    ear_L_1=(0.0, -0.16, 0.0),
                    ear_L_2=(0.0, -0.24, 0.0),
                    ear_R_1=(0.0, 0.16, 0.0),
                    ear_R_2=(0.0, 0.24, 0.0),
                    arm_L_1=(-0.42, 0.24, 0.0),
                    arm_L_2=(-0.32, 0.0, 0.0),
                    arm_R_1=(-0.42, -0.24, 0.0),
                    arm_R_2=(-0.32, 0.0, 0.0),
                    tail_1=(0.0, 0.10, 0.14),
                    tail_2=(0.0, 0.14, 0.22),
                    tail_3=(0.0, 0.12, 0.28),
                    antenna_1=(0.0, 0.06, 0.02),
                    antenna_2=(0.0, 0.10, 0.04),
                    scarf_1=(0.025, 0.0, 0.0),
                    scarf_2=(0.04, 0.0, 0.0),
                ),
            ),
            (
                1.2,
                p(
                    root_loc=(0.0, 0.0, -0.015),
                    root_scale=(1.025, 1.03, 0.968),
                    spine=(0.10, 0.0, -0.01),
                    chest=(0.09, 0.0, -0.01),
                    neck=(0.11, 0.0, -0.02),
                    head=(0.25, -0.01, 0.02),
                    ear_L_1=(0.0, -0.08, 0.0),
                    ear_L_2=(0.0, -0.12, 0.0),
                    ear_R_1=(0.0, 0.08, 0.0),
                    ear_R_2=(0.0, 0.12, 0.0),
                    arm_L_1=(-0.36, 0.21, 0.0),
                    arm_L_2=(-0.26, 0.0, 0.0),
                    arm_R_1=(-0.36, -0.21, 0.0),
                    arm_R_2=(-0.26, 0.0, 0.0),
                    tail_1=(0.0, 0.10, -0.10),
                    tail_2=(0.0, 0.14, -0.18),
                    tail_3=(0.0, 0.12, -0.24),
                    antenna_1=(0.0, 0.11, -0.02),
                    antenna_2=(0.0, 0.16, -0.04),
                    scarf_1=(0.035, 0.0, 0.0),
                    scarf_2=(0.06, 0.0, 0.0),
                ),
            ),
            (
                1.6,
                p(
                    root_loc=(0.0, 0.0, -0.008),
                    root_scale=(1.015, 1.02, 0.98),
                    spine=(0.08, 0.0, 0.0),
                    chest=(0.07, 0.0, 0.0),
                    neck=(0.08, 0.0, 0.0),
                    head=(0.18, 0.03, 0.0),
                    ear_L_1=(0.0, -0.14, 0.0),
                    ear_L_2=(0.0, -0.20, 0.0),
                    ear_R_1=(0.0, 0.14, 0.0),
                    ear_R_2=(0.0, 0.20, 0.0),
                    arm_L_1=(-0.40, 0.22, 0.0),
                    arm_L_2=(-0.30, 0.0, 0.0),
                    arm_R_1=(-0.40, -0.22, 0.0),
                    arm_R_2=(-0.30, 0.0, 0.0),
                    tail_1=(0.0, 0.10, 0.12),
                    tail_2=(0.0, 0.14, 0.20),
                    tail_3=(0.0, 0.12, 0.26),
                    antenna_1=(0.0, 0.08, 0.0),
                    antenna_2=(0.0, 0.12, 0.0),
                    scarf_1=(0.03, 0.0, 0.0),
                    scarf_2=(0.05, 0.0, 0.0),
                ),
            ),
        ],
    )

    # 17. play_jump (loop 2.2s): salto juguetón con giro y aterrizaje
    clips["play_jump"] = (
        dict(loop=True),
        [
            (0.0, idle_pose),
            (
                0.30,
                p(
                    root_loc=(0.0, 0.0, -0.04),
                    root_scale=(1.09, 1.07, 0.89),
                    spine=(0.10, 0.0, 0.0),
                    chest=(0.08, 0.0, 0.0),
                    neck=(0.04, 0.0, 0.0),
                    head=(0.12, 0.04, -0.10),
                    ear_L_1=(0.0, 0.16, 0.0),
                    ear_L_2=(0.0, 0.24, 0.0),
                    ear_R_1=(0.0, -0.16, 0.0),
                    ear_R_2=(0.0, -0.24, 0.0),
                    arm_L_1=(0.20, 0.10, 0.0),
                    arm_R_1=(0.20, -0.10, 0.0),
                    tail_1=(0.0, -0.06, 0.10),
                    tail_2=(0.0, -0.08, 0.16),
                    tail_3=(0.0, -0.06, 0.20),
                    antenna_1=(0.0, -0.14, 0.0),
                    antenna_2=(0.0, -0.22, 0.0),
                    scarf_1=(0.08, 0.0, 0.0),
                    scarf_2=(0.12, 0.0, 0.0),
                ),
            ),
            (
                0.72,
                p(
                    root_loc=(0.0, -0.02, 0.17),
                    root=(0.0, 0.16, 0.22),
                    root_scale=(0.94, 0.96, 1.10),
                    spine=(-0.04, 0.0, 0.10),
                    chest=(-0.03, 0.0, 0.12),
                    neck=(0.0, 0.0, 0.10),
                    head=(-0.10, 0.12, 0.24),
                    ear_L_1=(0.0, -0.34, 0.10),
                    ear_L_2=(0.0, -0.46, 0.14),
                    ear_R_1=(0.0, 0.34, -0.10),
                    ear_R_2=(0.0, 0.46, -0.14),
                    arm_L_1=(-0.80, 0.45, 0.0),
                    arm_L_2=(-0.30, 0.0, 0.0),
                    arm_R_1=(-0.65, -0.35, 0.0),
                    arm_R_2=(-0.20, 0.0, 0.0),
                    tail_1=(0.0, 0.22, -0.24),
                    tail_2=(0.0, 0.30, -0.38),
                    tail_3=(0.0, 0.26, -0.48),
                    antenna_1=(0.0, -0.16, -0.10),
                    antenna_2=(0.0, -0.24, -0.14),
                    scarf_1=(-0.12, 0.08, 0.0),
                    scarf_2=(-0.18, 0.12, 0.0),
                ),
            ),
            (
                1.10,
                p(
                    root_loc=(0.0, 0.0, -0.035),
                    root=(0.0, 0.0, 0.0),
                    root_scale=(1.08, 1.06, 0.90),
                    spine=(0.08, 0.0, 0.0),
                    chest=(0.06, 0.0, 0.0),
                    neck=(0.03, 0.0, 0.0),
                    head=(0.10, 0.02, 0.04),
                    ear_L_1=(0.0, 0.20, 0.0),
                    ear_L_2=(0.0, 0.30, 0.0),
                    ear_R_1=(0.0, -0.20, 0.0),
                    ear_R_2=(0.0, -0.30, 0.0),
                    arm_L_1=(-0.30, 0.22, 0.0),
                    arm_L_2=(0.02, 0.0, 0.0),
                    arm_R_1=(-0.30, -0.22, 0.0),
                    arm_R_2=(0.02, 0.0, 0.0),
                    tail_1=(0.0, 0.04, 0.14),
                    tail_2=(0.0, 0.08, 0.22),
                    tail_3=(0.0, 0.06, 0.28),
                    antenna_1=(0.0, 0.16, 0.0),
                    antenna_2=(0.0, 0.24, 0.0),
                    scarf_1=(0.10, -0.02, 0.0),
                    scarf_2=(0.16, -0.03, 0.0),
                ),
            ),
            (
                1.45,
                p(
                    root_loc=(0.0, 0.0, 0.035),
                    root=(0.0, 0.0, 0.0),
                    root_scale=(0.98, 0.99, 1.03),
                    spine=(-0.02, 0.0, 0.0),
                    chest=(-0.02, 0.0, 0.0),
                    neck=(0.0, 0.0, 0.0),
                    head=(-0.04, 0.0, -0.04),
                    ear_L_1=(0.0, -0.12, 0.0),
                    ear_L_2=(0.0, -0.18, 0.0),
                    ear_R_1=(0.0, 0.12, 0.0),
                    ear_R_2=(0.0, 0.18, 0.0),
                    arm_L_1=(-0.20, 0.12, 0.0),
                    arm_R_1=(-0.20, -0.12, 0.0),
                    tail_1=(0.0, 0.06, -0.12),
                    tail_2=(0.0, 0.08, -0.20),
                    tail_3=(0.0, 0.06, -0.26),
                    antenna_1=(0.0, -0.08, 0.0),
                    antenna_2=(0.0, -0.12, 0.0),
                    scarf_1=(-0.05, 0.02, 0.0),
                    scarf_2=(-0.08, 0.03, 0.0),
                ),
            ),
            (
                1.85,
                p(
                    root_loc=(0.0, 0.0, 0.0),
                    root_scale=(1.0, 1.0, 1.0),
                    spine=(0.0, 0.0, 0.0),
                    chest=(0.0, 0.0, 0.0),
                    neck=(0.0, 0.0, 0.0),
                    head=(0.0, 0.02, 0.0),
                    ear_L_1=(0.0, -0.06, 0.0),
                    ear_L_2=(0.0, -0.08, 0.0),
                    ear_R_1=(0.0, 0.06, 0.0),
                    ear_R_2=(0.0, 0.08, 0.0),
                    arm_L_1=(-0.10, 0.06, 0.0),
                    arm_R_1=(-0.10, -0.06, 0.0),
                    tail_1=(0.0, 0.04, 0.08),
                    tail_2=(0.0, 0.06, 0.12),
                    tail_3=(0.0, 0.04, 0.16),
                    antenna_1=(0.0, 0.04, 0.0),
                    antenna_2=(0.0, 0.06, 0.0),
                    scarf_1=(0.03, 0.0, 0.0),
                    scarf_2=(0.05, 0.0, 0.0),
                ),
            ),
            (2.2, idle_pose),
        ],
    )

    # 18. affection_nuzzle (loop 2.8s): se acerca y frota la carita
    clips["affection_nuzzle"] = (
        dict(loop=True),
        [
            (
                0.0,
                p(
                    root_loc=(0.0, -0.02, 0.0),
                    root_scale=(1.0, 1.0, 1.0),
                    spine=(0.06, 0.03, 0.0),
                    chest=(0.05, 0.02, 0.0),
                    neck=(0.02, 0.08, 0.02),
                    head=(0.06, 0.20, 0.10),
                    ear_L_1=(0.0, -0.16, 0.0),
                    ear_L_2=(0.0, -0.24, 0.0),
                    ear_R_1=(0.0, 0.16, 0.0),
                    ear_R_2=(0.0, 0.24, 0.0),
                    arm_L_1=(-0.55, 0.30, 0.0),
                    arm_L_2=(-0.25, 0.0, 0.0),
                    arm_R_1=(-0.55, -0.30, 0.0),
                    arm_R_2=(-0.25, 0.0, 0.0),
                    tail_1=(0.0, 0.14, 0.14),
                    tail_2=(0.0, 0.20, 0.22),
                    tail_3=(0.0, 0.18, 0.28),
                    antenna_1=(0.0, 0.10, 0.02),
                    antenna_2=(0.0, 0.14, 0.04),
                    scarf_1=(0.02, 0.0, 0.0),
                    scarf_2=(0.03, 0.0, 0.0),
                ),
            ),
            (
                0.7,
                p(
                    root_loc=(0.0, -0.035, 0.005),
                    root_scale=(1.01, 1.01, 0.995),
                    spine=(0.07, -0.04, 0.02),
                    chest=(0.06, -0.03, 0.02),
                    neck=(0.03, -0.12, 0.04),
                    head=(0.05, -0.26, 0.14),
                    ear_L_1=(0.0, -0.22, 0.02),
                    ear_L_2=(0.0, -0.34, 0.04),
                    ear_R_1=(0.0, 0.12, -0.02),
                    ear_R_2=(0.0, 0.18, -0.04),
                    arm_L_1=(-0.62, 0.34, 0.0),
                    arm_L_2=(-0.28, 0.0, 0.0),
                    arm_R_1=(-0.62, -0.34, 0.0),
                    arm_R_2=(-0.28, 0.0, 0.0),
                    tail_1=(0.0, 0.14, -0.14),
                    tail_2=(0.0, 0.20, -0.22),
                    tail_3=(0.0, 0.18, -0.28),
                    antenna_1=(0.0, 0.06, -0.04),
                    antenna_2=(0.0, 0.10, -0.06),
                    scarf_1=(0.02, 0.02, 0.0),
                    scarf_2=(0.03, 0.03, 0.0),
                ),
            ),
            (
                1.4,
                p(
                    root_loc=(0.0, -0.02, 0.0),
                    root_scale=(1.0, 1.0, 1.0),
                    spine=(0.06, 0.03, 0.0),
                    chest=(0.05, 0.02, 0.0),
                    neck=(0.02, 0.10, 0.02),
                    head=(0.06, 0.24, 0.10),
                    ear_L_1=(0.0, -0.18, 0.0),
                    ear_L_2=(0.0, -0.28, 0.0),
                    ear_R_1=(0.0, 0.18, 0.0),
                    ear_R_2=(0.0, 0.28, 0.0),
                    arm_L_1=(-0.55, 0.30, 0.0),
                    arm_L_2=(-0.25, 0.0, 0.0),
                    arm_R_1=(-0.55, -0.30, 0.0),
                    arm_R_2=(-0.25, 0.0, 0.0),
                    tail_1=(0.0, 0.14, 0.14),
                    tail_2=(0.0, 0.20, 0.22),
                    tail_3=(0.0, 0.18, 0.28),
                    antenna_1=(0.0, 0.10, 0.04),
                    antenna_2=(0.0, 0.14, 0.06),
                    scarf_1=(0.02, -0.01, 0.0),
                    scarf_2=(0.03, -0.015, 0.0),
                ),
            ),
            (
                2.1,
                p(
                    root_loc=(0.0, -0.035, 0.005),
                    root_scale=(1.01, 1.01, 0.995),
                    spine=(0.07, -0.04, 0.02),
                    chest=(0.06, -0.03, 0.02),
                    neck=(0.03, -0.10, 0.04),
                    head=(0.05, -0.24, 0.02),
                    ear_L_1=(0.0, -0.22, 0.02),
                    ear_L_2=(0.0, -0.34, 0.04),
                    ear_R_1=(0.0, 0.12, -0.02),
                    ear_R_2=(0.0, 0.18, -0.04),
                    arm_L_1=(-0.62, 0.34, 0.0),
                    arm_L_2=(-0.28, 0.0, 0.0),
                    arm_R_1=(-0.62, -0.34, 0.0),
                    arm_R_2=(-0.28, 0.0, 0.0),
                    tail_1=(0.0, 0.14, -0.14),
                    tail_2=(0.0, 0.20, -0.22),
                    tail_3=(0.0, 0.18, -0.28),
                    antenna_1=(0.0, 0.04, 0.04),
                    antenna_2=(0.0, 0.07, 0.06),
                    scarf_1=(0.02, 0.02, 0.0),
                    scarf_2=(0.03, 0.03, 0.0),
                ),
            ),
            (
                2.8,
                p(
                    root_loc=(0.0, -0.02, 0.0),
                    root_scale=(1.0, 1.0, 1.0),
                    spine=(0.06, 0.03, 0.0),
                    chest=(0.05, 0.02, 0.0),
                    neck=(0.02, 0.08, 0.02),
                    head=(0.06, 0.20, 0.10),
                    ear_L_1=(0.0, -0.16, 0.0),
                    ear_L_2=(0.0, -0.24, 0.0),
                    ear_R_1=(0.0, 0.16, 0.0),
                    ear_R_2=(0.0, 0.24, 0.0),
                    arm_L_1=(-0.55, 0.30, 0.0),
                    arm_L_2=(-0.25, 0.0, 0.0),
                    arm_R_1=(-0.55, -0.30, 0.0),
                    arm_R_2=(-0.25, 0.0, 0.0),
                    tail_1=(0.0, 0.14, 0.14),
                    tail_2=(0.0, 0.20, 0.22),
                    tail_3=(0.0, 0.18, 0.28),
                    antenna_1=(0.0, 0.10, 0.02),
                    antenna_2=(0.0, 0.14, 0.04),
                    scarf_1=(0.02, 0.0, 0.0),
                    scarf_2=(0.03, 0.0, 0.0),
                ),
            ),
        ],
    )

    # 19. idle_bored (loop 4.2s): leve desgano (energía media/baja)
    clips["idle_bored"] = (
        dict(loop=True),
        [
            (
                0.0,
                p(
                    root_loc=(0.0, 0.0, -0.006),
                    root_scale=(1.01, 1.01, 0.99),
                    hips=(0.02, 0.0, 0.0),
                    spine=(0.035, 0.02, 0.0),
                    chest=(0.03, 0.015, 0.0),
                    neck=(0.04, 0.02, 0.02),
                    head=(0.08, 0.08, 0.05),
                    ear_L_1=(0.0, 0.06, 0.0),
                    ear_L_2=(0.0, 0.12, 0.0),
                    ear_R_1=(0.0, -0.06, 0.0),
                    ear_R_2=(0.0, -0.12, 0.0),
                    arm_L_1=(0.06, 0.02, 0.0),
                    arm_R_1=(0.06, -0.02, 0.0),
                    tail_1=(0.0, -0.04, 0.04),
                    tail_2=(0.0, -0.06, 0.06),
                    tail_3=(0.0, -0.06, 0.08),
                    antenna_1=(0.0, 0.08, 0.0),
                    antenna_2=(0.0, 0.12, 0.0),
                    scarf_1=(0.02, 0.0, 0.0),
                    scarf_2=(0.03, 0.0, 0.0),
                ),
            ),
            (
                1.4,
                p(
                    root_loc=(0.0, 0.0, -0.010),
                    root_scale=(1.015, 1.015, 0.985),
                    hips=(0.025, 0.02, 0.0),
                    spine=(0.045, 0.0, 0.0),
                    chest=(0.035, 0.0, 0.0),
                    neck=(0.06, 0.0, 0.0),
                    head=(0.13, 0.04, 0.02),
                    ear_L_1=(0.0, 0.10, 0.0),
                    ear_L_2=(0.0, 0.18, 0.0),
                    ear_R_1=(0.0, -0.10, 0.0),
                    ear_R_2=(0.0, -0.18, 0.0),
                    arm_L_1=(0.08, 0.03, 0.0),
                    arm_R_1=(0.08, -0.03, 0.0),
                    tail_1=(0.0, -0.05, -0.06),
                    tail_2=(0.0, -0.08, -0.10),
                    tail_3=(0.0, -0.08, -0.12),
                    antenna_1=(0.0, 0.10, 0.0),
                    antenna_2=(0.0, 0.15, 0.0),
                    scarf_1=(0.025, 0.0, 0.0),
                    scarf_2=(0.04, 0.0, 0.0),
                ),
            ),
            (
                2.8,
                p(
                    root_loc=(0.0, 0.0, -0.006),
                    root_scale=(1.01, 1.01, 0.99),
                    hips=(0.02, -0.015, 0.0),
                    spine=(0.035, -0.02, 0.0),
                    chest=(0.03, -0.015, 0.0),
                    neck=(0.04, -0.02, -0.02),
                    head=(0.08, -0.02, -0.04),
                    ear_L_1=(0.0, 0.04, 0.0),
                    ear_L_2=(0.0, 0.10, 0.0),
                    ear_R_1=(0.0, -0.04, 0.0),
                    ear_R_2=(0.0, -0.10, 0.0),
                    arm_L_1=(0.06, 0.02, 0.0),
                    arm_R_1=(0.06, -0.02, 0.0),
                    tail_1=(0.0, -0.04, 0.04),
                    tail_2=(0.0, -0.06, 0.06),
                    tail_3=(0.0, -0.06, 0.08),
                    antenna_1=(0.0, 0.07, 0.0),
                    antenna_2=(0.0, 0.10, 0.0),
                    scarf_1=(0.02, 0.0, 0.0),
                    scarf_2=(0.03, 0.0, 0.0),
                ),
            ),
            (
                4.2,
                p(
                    root_loc=(0.0, 0.0, -0.006),
                    root_scale=(1.01, 1.01, 0.99),
                    hips=(0.02, 0.0, 0.0),
                    spine=(0.035, 0.02, 0.0),
                    chest=(0.03, 0.015, 0.0),
                    neck=(0.04, 0.02, 0.02),
                    head=(0.08, 0.08, 0.05),
                    ear_L_1=(0.0, 0.06, 0.0),
                    ear_L_2=(0.0, 0.12, 0.0),
                    ear_R_1=(0.0, -0.06, 0.0),
                    ear_R_2=(0.0, -0.12, 0.0),
                    arm_L_1=(0.06, 0.02, 0.0),
                    arm_R_1=(0.06, -0.02, 0.0),
                    tail_1=(0.0, -0.04, 0.04),
                    tail_2=(0.0, -0.06, 0.06),
                    tail_3=(0.0, -0.06, 0.08),
                    antenna_1=(0.0, 0.08, 0.0),
                    antenna_2=(0.0, 0.12, 0.0),
                    scarf_1=(0.02, 0.0, 0.0),
                    scarf_2=(0.03, 0.0, 0.0),
                ),
            ),
        ],
    )

    clips.update(define_locomotion_clips(rig))
    return clips


# ---------------------------------------------------------------------------
# Locomoción bípeda (S4e): IK de piernas, pies planos, brazos humanos
# ---------------------------------------------------------------------------
ANKLE_Z = 0.045
FOOT_BASE_Y = 0.035
STAND_ROOT_Z = 0.05
ARM_HANG_RX = 0.22
ARM_OUT = 0.075
ARM_ELBOW = -0.16
HAND_REST = -0.08


def _leg_rest():
    bd = {name: (Vector(h), Vector(t)) for name, h, t, _p, _c in BONE_DEFS}
    p0, p1 = bd["leg_L_1"]
    _p1b, p2 = bd["leg_L_2"]
    _p2b, p3 = bd["foot_L"]
    v1 = p1 - p0
    v2 = p2 - p1
    vf = p3 - p2
    return {
        "hip_y": p0.y,
        "hip_z": p0.z,
        "l1": v1.length,
        "l2": v2.length,
        "a1": math.atan2(-v1.y, -v1.z),  # ángulo hacia delante (-Y) desde abajo
        "a2": math.atan2(-v2.y, -v2.z),
        "af": math.atan2(-vf.y, -vf.z),
    }


LEG_REST = _leg_rest()


def solve_leg(tag, ankle_y, ankle_z, root_z, root_y=0.0, foot_pitch=0.0):
    """IK analítico de 2 huesos en el plano sagital (eje X). Devuelve las
    rotaciones mundo (rx) de muslo, caña y pie para que el tobillo llegue al
    objetivo y la planta conserve la inclinación pedida (0 = plana)."""
    g = LEG_REST
    hip_y = g["hip_y"] + root_y
    hip_z = g["hip_z"] + root_z
    front = hip_y - ankle_y
    down = hip_z - ankle_z
    l1, l2 = g["l1"], g["l2"]
    r = math.hypot(front, down)
    r = max(abs(l1 - l2) + 1e-4, min(l1 + l2 - 1e-4, r))
    beta = math.atan2(front, down)
    cos_gamma = max(-1.0, min(1.0, (l1 * l1 + r * r - l2 * l2) / (2.0 * l1 * r)))
    gamma = math.acos(cos_gamma)
    # Rodilla hacia delante: el muslo va por delante de la línea cadera-tobillo.
    alpha1 = beta + gamma
    f2 = front - l1 * math.sin(alpha1)
    d2 = down - l1 * math.cos(alpha1)
    alpha2 = math.atan2(f2, d2)
    theta1_total = g["a1"] - alpha1
    theta2_total = g["a2"] - alpha2
    leg1_rx = theta1_total
    leg2_rx = theta2_total - theta1_total
    foot_rx = foot_pitch - theta2_total
    return leg1_rx, leg2_rx, foot_rx


def biped_pose(
    root_z,
    left_foot,
    right_foot,
    *,
    root_y=0.0,
    spine=(0.04, 0.0, 0.0),
    chest=(0.015, 0.0, 0.0),
    neck=(-0.02, 0.0, 0.0),
    head=(-0.03, 0.0, 0.0),
    arm_swing_l=0.0,
    arm_swing_r=0.0,
    arm_out_l=ARM_OUT,
    arm_out_r=ARM_OUT,
    elbow_l=ARM_ELBOW,
    elbow_r=ARM_ELBOW,
    hand_l=HAND_REST,
    hand_r=HAND_REST,
    toe_l=0.0,
    toe_r=0.0,
    tail1=(0.0, 0.0, 0.05),
    tail2=(0.0, 0.0, 0.07),
    tail3=(0.0, 0.0, 0.09),
    ear_l=(0.0, -0.02, 0.0),
    ear_r=(0.0, 0.02, 0.0),
    scarf1=(0.0, 0.0, 0.0),
    scarf2=(0.0, 0.0, 0.0),
    antenna1=(0.0, 0.02, 0.0),
    antenna2=(0.0, 0.03, 0.0),
):
    """Pose de pie con planta en `left_foot/right_foot` (y, z, pitch) sobre
    el plano del suelo (z absoluto del tobillo). El tronco nunca rota hips
    para que el IK de piernas siga siendo exacto en el plano X."""
    ly, lz, lp = left_foot[:3]
    ry, rz, rp = right_foot[:3]
    l1, l2, lf = solve_leg("L", ly, lz, root_z, root_y=root_y, foot_pitch=lp)
    r1, r2, rf = solve_leg("R", ry, rz, root_z, root_y=root_y, foot_pitch=rp)
    return p(
        root_loc=(0.0, root_y, root_z),
        root=(0.0, 0.0, 0.0),
        root_scale=(1.0, 1.0, 1.0),
        hips=(0.0, 0.0, 0.0),
        spine=spine,
        chest=chest,
        neck=neck,
        head=head,
        leg_L_1=(l1, 0.0, 0.0),
        leg_L_2=(l2, 0.0, 0.0),
        foot_L=(lf, 0.0, 0.0),
        toe_L=(toe_l, 0.0, 0.0),
        leg_R_1=(r1, 0.0, 0.0),
        leg_R_2=(r2, 0.0, 0.0),
        foot_R=(rf, 0.0, 0.0),
        toe_R=(toe_r, 0.0, 0.0),
        arm_L_1=(ARM_HANG_RX + arm_swing_l, -arm_out_l, 0.0),
        arm_L_2=(elbow_l, 0.0, 0.0),
        hand_L=(hand_l, 0.0, 0.0),
        arm_R_1=(ARM_HANG_RX + arm_swing_r, arm_out_r, 0.0),
        arm_R_2=(elbow_r, 0.0, 0.0),
        hand_R=(hand_r, 0.0, 0.0),
        tail_1=tail1,
        tail_2=tail2,
        tail_3=tail3,
        ear_L_1=ear_l,
        ear_R_1=ear_r,
        scarf_1=scarf1,
        scarf_2=scarf2,
        antenna_1=antenna1,
        antenna_2=antenna2,
    )


def stand_pose():
    return biped_pose(
        STAND_ROOT_Z,
        (FOOT_BASE_Y, ANKLE_Z, 0.0),
        (FOOT_BASE_Y, ANKLE_Z, 0.0),
    )


def gait_pose(
    u,
    *,
    stride,
    duty,
    lift,
    base_z,
    bob,
    arm_amp,
    elbow_base,
    elbow_amp,
    lean,
    twist,
    roll,
    tail_amp,
    ear_amp,
):
    """Un instante de la marcha bípeda. `u` en [0,1): u=0 es el contacto
    del pie izquierdo delante. Durante el apoyo el pie va de delante a atrás
    con la planta plana; en el vuelo se eleva y vuelve adelante."""

    def foot(offset):
        p_phase = (u + offset) % 1.0
        if p_phase < duty:
            prog = p_phase / duty
            y = FOOT_BASE_Y + stride * (-1.0 + 2.0 * prog)
            # Planta completamente plana y a nivel del suelo durante el apoyo.
            return (y, ANKLE_Z, 0.0, 0.0)
        swing = (p_phase - duty) / (1.0 - duty)
        eased = swing * swing * (3.0 - 2.0 * swing)
        y = FOOT_BASE_Y + stride * (1.0 - 2.0 * eased)
        z = ANKLE_Z + lift * math.sin(math.pi * swing)
        pitch = -0.15 * math.sin(math.pi * swing)
        toe = 0.22 * math.sin(math.pi * swing)
        return (y, z, pitch, toe)

    left = foot(0.0)
    right = foot(0.5)
    w = 2.0 * math.pi * u
    c = math.cos(w)
    s = math.sin(w)
    c2 = math.cos(2.0 * w)
    root_z = base_z + bob * math.cos(2.0 * w - 2.0 * math.pi * (duty * 0.5))
    # Balanceo lateral: el peso cae sobre el pie en apoyo (pico a mitad de stance).
    weight = math.cos(w - math.pi * duty)
    spine = (
        lean * 0.55 + 0.008 * c2,
        roll * 0.95 * weight,
        -twist * 0.45 * c,
    )
    chest = (
        lean * 0.45 - 0.012 * c2,
        roll * 0.35 * weight,
        twist * 1.05 * c,
    )
    neck = (-lean * 0.35, -roll * 0.35 * weight, -twist * 0.35 * c)
    head = (
        -lean * 0.35 - 0.012 * c2,
        -roll * 0.65 * weight,
        -twist * 0.45 * c,
    )
    elbow_l = elbow_base - elbow_amp * max(0.0, -c)
    elbow_r = elbow_base - elbow_amp * max(0.0, c)
    # La mano/pata llega tarde al balanceo: flexiona algo más al ir delante.
    c_lag = math.cos(w - 0.35)
    hand_l = HAND_REST - 0.18 * max(0.0, -c_lag)
    hand_r = HAND_REST - 0.18 * max(0.0, c_lag)
    tail_yaw = tail_amp * math.sin(w - 0.6)
    return biped_pose(
        root_z,
        left[:3],
        right[:3],
        toe_l=left[3],
        toe_r=right[3],
        spine=spine,
        chest=chest,
        neck=neck,
        head=head,
        arm_swing_l=arm_amp * c,
        arm_swing_r=-arm_amp * c,
        elbow_l=elbow_l,
        elbow_r=elbow_r,
        hand_l=hand_l,
        hand_r=hand_r,
        tail1=(0.0, 0.3 * tail_amp * s, tail_yaw),
        tail2=(0.0, 0.25 * tail_amp * s, 0.75 * tail_yaw),
        tail3=(0.0, 0.2 * tail_amp * s, 0.55 * tail_yaw),
        ear_l=(0.025 * ear_amp * c2, -0.02 - 0.03 * ear_amp, 0.0),
        ear_r=(0.025 * ear_amp * c2, 0.02 + 0.03 * ear_amp, 0.0),
        scarf1=(0.02 * ear_amp * s, 0.0, 0.0),
        scarf2=(0.035 * ear_amp * math.sin(w - 0.4), 0.0, 0.0),
        antenna1=(0.015 * ear_amp * math.sin(w - 0.3), 0.03, 0.0),
        antenna2=(0.02 * ear_amp * math.sin(w - 0.5), 0.04, 0.0),
    )


def define_locomotion_clips(rig):
    clips = {}
    base = stand_pose()
    foot_stand = (FOOT_BASE_Y, ANKLE_Z, 0.0)

    # --- stand_idle: de pie, peso en ambos pies, brazos colgando ---
    idle_keys = []
    for i in range(5):
        t = i * 0.8
        ph = (i / 4.0) * math.pi * 2.0
        breathe = math.sin(ph)
        sway = math.sin(ph)
        idle_keys.append(
            (
                t,
                biped_pose(
                    STAND_ROOT_Z + 0.003 * breathe,
                    foot_stand,
                    foot_stand,
                    root_y=0.0,
                    spine=(0.04 + 0.006 * breathe, 0.012 * sway, 0.008 * sway),
                    chest=(0.015 + 0.008 * breathe, 0.006 * sway, -0.012 * sway),
                    neck=(-0.02 - 0.005 * breathe, -0.006 * sway, 0.004 * sway),
                    head=(
                        -0.03 - 0.008 * breathe,
                        0.01 * sway,
                        0.035 * sway,
                    ),
                    arm_swing_l=0.03 * sway,
                    arm_swing_r=-0.03 * sway,
                    elbow_l=ARM_ELBOW - 0.03 + 0.02 * breathe,
                    elbow_r=ARM_ELBOW - 0.03 + 0.02 * breathe,
                    tail1=(
                        0.0,
                        0.03 * math.sin(ph - 0.4),
                        0.05 + 0.04 * math.sin(ph - 0.4),
                    ),
                    tail2=(
                        0.0,
                        0.02 * math.sin(ph - 0.6),
                        0.07 + 0.03 * math.sin(ph - 0.6),
                    ),
                    ear_l=(0.01 * math.sin(ph), -0.03, 0.0),
                    ear_r=(0.01 * math.sin(ph), 0.03, 0.0),
                    antenna1=(0.01 * math.sin(ph - 0.3), 0.03, 0.0),
                    antenna2=(0.015 * math.sin(ph - 0.5), 0.04, 0.0),
                ),
            )
        )
    clips["stand_idle"] = (dict(loop=True), idle_keys)

    # --- sit_to_stand / stand_to_sit ---
    rest = p(root_loc=(0.0, 0.0, 0.0), root_scale=(1.0, 1.0, 1.0))
    clips["sit_to_stand"] = (
        dict(loop=False),
        [
            (0.0, rest),
            # anticipación: peso al frente, brazos van a apoyarse
            (
                0.16,
                biped_pose(
                    0.015,
                    (-0.015, ANKLE_Z, -0.06),
                    (-0.015, ANKLE_Z, -0.06),
                    spine=(0.14, 0.0, 0.0),
                    chest=(0.07, 0.0, 0.0),
                    neck=(-0.06, 0.0, 0.0),
                    head=(-0.03, 0.0, 0.0),
                    arm_swing_l=-0.42,
                    arm_swing_r=-0.42,
                    elbow_l=-0.48,
                    elbow_r=-0.48,
                    hand_l=-0.22,
                    hand_r=-0.22,
                ),
            ),
            # empuje de piernas; el torso se incorpora
            (
                0.32,
                biped_pose(
                    0.042,
                    (0.015, ANKLE_Z, 0.0),
                    (0.015, ANKLE_Z, 0.0),
                    spine=(0.08, 0.0, 0.0),
                    chest=(0.035, 0.0, 0.0),
                    neck=(-0.035, 0.0, 0.0),
                    head=(-0.035, 0.0, 0.0),
                    arm_swing_l=-0.52,
                    arm_swing_r=-0.52,
                    elbow_l=-0.36,
                    elbow_r=-0.36,
                    hand_l=-0.16,
                    hand_r=-0.16,
                ),
            ),
            # ligero overshoot al quedar erguida
            (
                0.5,
                biped_pose(
                    0.058,
                    (FOOT_BASE_Y, ANKLE_Z, 0.0),
                    (FOOT_BASE_Y, ANKLE_Z, 0.0),
                    spine=(0.012, 0.0, 0.0),
                    chest=(0.002, 0.0, 0.0),
                    head=(-0.05, 0.0, 0.0),
                    arm_swing_l=0.10,
                    arm_swing_r=0.10,
                    elbow_l=-0.2,
                    elbow_r=-0.2,
                    hand_l=-0.05,
                    hand_r=-0.05,
                ),
            ),
            (0.62, base),
        ],
    )
    clips["stand_to_sit"] = (
        dict(loop=False),
        [
            (0.0, base),
            # pequeña anticipación antes de bajar
            (
                0.14,
                biped_pose(
                    0.054,
                    foot_stand,
                    foot_stand,
                    spine=(0.03, 0.0, 0.0),
                    head=(-0.03, 0.0, 0.0),
                    arm_swing_l=-0.06,
                    arm_swing_r=-0.06,
                    elbow_l=-0.22,
                    elbow_r=-0.22,
                ),
            ),
            # flexiona rodillas y adelanta brazos para frenar la caída
            (
                0.32,
                biped_pose(
                    0.032,
                    (0.005, ANKLE_Z, 0.0),
                    (0.005, ANKLE_Z, 0.0),
                    spine=(0.085, 0.0, 0.0),
                    chest=(0.04, 0.0, 0.0),
                    neck=(-0.045, 0.0, 0.0),
                    head=(-0.02, 0.0, 0.0),
                    arm_swing_l=-0.32,
                    arm_swing_r=-0.32,
                    elbow_l=-0.38,
                    elbow_r=-0.38,
                    hand_l=-0.2,
                    hand_r=-0.2,
                ),
            ),
            # se deja caer sobre los cuartos traseros
            (
                0.48,
                biped_pose(
                    0.012,
                    (-0.005, ANKLE_Z, 0.0),
                    (-0.005, ANKLE_Z, 0.0),
                    spine=(0.12, 0.0, 0.0),
                    chest=(0.06, 0.0, 0.0),
                    head=(-0.01, 0.0, 0.0),
                    arm_swing_l=-0.22,
                    arm_swing_r=-0.22,
                    elbow_l=-0.32,
                    elbow_r=-0.32,
                    hand_l=-0.16,
                    hand_r=-0.16,
                ),
            ),
            (0.62, rest),
        ],
    )

    # --- walk_loop / trot_loop: bucles exactos de marcha bípeda ---
    def gait_clip(duration, samples, **kwargs):
        keys = []
        for i in range(samples + 1):
            t = duration * i / samples
            u = i / samples
            keys.append((t, gait_pose(u, **kwargs)))
        return keys

    clips["walk_loop"] = (
        dict(loop=True),
        gait_clip(
            1.0,
            15,
            stride=0.11,
            duty=0.62,
            lift=0.07,
            base_z=0.05,
            bob=0.012,
            arm_amp=0.55,
            elbow_base=-0.16,
            elbow_amp=0.30,
            lean=0.05,
            twist=0.11,
            roll=0.042,
            tail_amp=0.12,
            ear_amp=1.05,
        ),
    )
    clips["trot_loop"] = (
        dict(loop=True),
        gait_clip(
            0.6,
            9,
            stride=0.135,
            duty=0.52,
            lift=0.09,
            base_z=0.055,
            bob=0.022,
            arm_amp=0.72,
            elbow_base=-0.34,
            elbow_amp=0.34,
            lean=0.075,
            twist=0.14,
            roll=0.045,
            tail_amp=0.15,
            ear_amp=1.4,
        ),
    )

    # --- turn_left / turn_right: pasos de pivote en el sitio ---
    def turn_keys(dir_sign):
        keys = []
        for i in range(9):
            t = 0.8 * i / 8
            u = i / 8.0
            w = 2.0 * math.pi * u
            s = math.sin(w)
            c = math.cos(w)
            lift_l = max(0.0, c)
            lift_r = max(0.0, -c)
            # Un pie pivota plantado mientras el otro se recoloca.
            left = (
                FOOT_BASE_Y
                + 0.02 * dir_sign * (1 - lift_l)
                - 0.015 * dir_sign * lift_l,
                ANKLE_Z + 0.05 * lift_l,
                -0.10 * lift_l,
            )
            right = (
                FOOT_BASE_Y
                - 0.02 * dir_sign * (1 - lift_r)
                + 0.015 * dir_sign * lift_r,
                ANKLE_Z + 0.05 * lift_r,
                -0.10 * lift_r,
            )
            keys.append(
                (
                    t,
                    biped_pose(
                        STAND_ROOT_Z + 0.006 * math.cos(2.0 * w),
                        left,
                        right,
                        spine=(
                            0.045,
                            0.04 * dir_sign + 0.02 * s,
                            0.05 * dir_sign + 0.02 * s,
                        ),
                        chest=(
                            0.02,
                            0.02 * dir_sign,
                            0.05 * dir_sign - 0.02 * s,
                        ),
                        neck=(-0.02, -0.01 * dir_sign, -0.03 * dir_sign),
                        head=(-0.03, -0.02 * dir_sign, -0.09 * dir_sign),
                        arm_swing_l=0.15 * s,
                        arm_swing_r=-0.15 * s,
                        arm_out_l=ARM_OUT + 0.06,
                        arm_out_r=ARM_OUT + 0.06,
                        elbow_l=-0.26 + 0.06 * s,
                        elbow_r=-0.26 - 0.06 * s,
                        tail1=(0.0, 0.05 * dir_sign, 0.11 * dir_sign + 0.05 * s),
                        tail2=(0.0, 0.03 * dir_sign, 0.07 * dir_sign + 0.04 * s),
                        ear_l=(0.02 * c, -0.03, 0.0),
                        ear_r=(0.02 * c, 0.03, 0.0),
                    ),
                )
            )
        return keys

    clips["turn_left"] = (dict(loop=True), turn_keys(-1.0))
    clips["turn_right"] = (dict(loop=True), turn_keys(1.0))
    return clips


def define_fase2_upgrades(clips):
    """Fase 2 — mejora de animación corporal (solo clips aprobados).

    Reemplaza de forma explícita las entradas de los clips del alcance; el resto
    de clips se conservan exactamente igual que en `define_clips()`. Todas las
    poses usan los helpers existentes (`biped_pose`, `solve_leg`, `p`) para no
    alterar el pipeline ni el formato del GLB.
    """
    base = stand_pose()
    idle_pose = clips["idle_breath"][1][0][1]
    sleep_pose = clips["sleep_pose"]

    def f2_biped(root_z, feet, root_scale=(1.0, 1.0, 1.0), root_x=0.0, **kw):
        pose = biped_pose(root_z, feet[0], feet[1], **kw)
        pose["root_scale"] = tuple(root_scale)
        if root_x:
            rl = pose.get("root_loc", (0.0, 0.0, root_z))
            pose["root_loc"] = (root_x, rl[1], rl[2])
        return pose

    def flat(y, lift=0.0, pitch=0.0):
        return (y, ANKLE_Z + lift, pitch)

    # --- Fase 2A: sit_to_stand / stand_to_sit -----------------------------
    # 1,10 s con anticipación, empuje, overshoot y asentamiento. Los tobillos
    # permanecen en el suelo (ANKLE_Z, planta plana) y el IK los recoloca bajo
    # el cuerpo mientras sube la raíz; nunca hay penetración de suelo.
    rest = p(root_loc=(0.0, 0.0, 0.0), root_scale=(1.0, 1.0, 1.0))
    clips["sit_to_stand"] = (
        dict(loop=False),
        [
            (0.0, rest),
            # Anticipación: se inclina al frente y las patitas se preparan.
            (
                0.14,
                f2_biped(
                    0.002,
                    (flat(-0.192), flat(-0.192)),
                    root_scale=(0.992, 1.0, 0.992),
                    root_y=-0.004,
                    spine=(0.13, 0.02, 0.0),
                    chest=(0.065, 0.01, 0.0),
                    neck=(-0.04, -0.01, 0.0),
                    head=(-0.05, -0.02, 0.02),
                    arm_swing_l=-0.34,
                    arm_swing_r=-0.31,
                    arm_out_l=0.03,
                    arm_out_r=0.03,
                    elbow_l=-0.30,
                    elbow_r=-0.27,
                    hand_l=-0.12,
                    hand_r=-0.11,
                    tail1=(0.0, 0.04, 0.04),
                    tail2=(0.0, 0.05, 0.06),
                    tail3=(0.0, 0.04, 0.07),
                    ear_l=(0.01, -0.03, 0.0),
                    ear_r=(0.01, 0.03, 0.0),
                    scarf1=(0.01, 0.0, 0.0),
                    scarf2=(0.015, 0.0, 0.0),
                    antenna1=(0.0, -0.02, 0.0),
                    antenna2=(0.0, -0.03, 0.0),
                ),
            ),
            # Empuje: la cadera sube, los pies se recogen por el suelo y el
            # torso se incorpora con las orejas y la bufanda con retardo.
            (
                0.34,
                f2_biped(
                    0.018,
                    (flat(-0.140), flat(-0.140)),
                    root_scale=(0.985, 1.0, 1.025),
                    root_y=-0.006,
                    spine=(0.155, 0.01, 0.0),
                    chest=(0.08, 0.005, -0.005),
                    neck=(-0.075, 0.0, 0.0),
                    head=(-0.095, 0.0, 0.0),
                    arm_swing_l=-0.48,
                    arm_swing_r=-0.48,
                    arm_out_l=0.025,
                    arm_out_r=0.025,
                    elbow_l=-0.34,
                    elbow_r=-0.34,
                    hand_l=-0.12,
                    hand_r=-0.12,
                    tail1=(0.0, 0.07, 0.05),
                    tail2=(0.0, 0.10, 0.08),
                    tail3=(0.0, 0.08, 0.10),
                    ear_l=(-0.015, -0.05, 0.0),
                    ear_r=(-0.015, 0.05, 0.0),
                    scarf1=(-0.03, 0.0, 0.0),
                    scarf2=(-0.05, 0.0, 0.0),
                    antenna1=(0.0, -0.05, 0.0),
                    antenna2=(0.0, -0.08, 0.0),
                ),
            ),
            # Paso intermedio: se sueltan las patitas y el peso pasa al centro.
            (
                0.52,
                f2_biped(
                    0.035,
                    (flat(-0.078), flat(-0.078)),
                    root_scale=(0.992, 1.0, 1.012),
                    root_y=-0.007,
                    spine=(0.095, 0.01, 0.01),
                    chest=(0.04, 0.005, 0.0),
                    neck=(-0.045, 0.0, 0.0),
                    head=(-0.06, 0.0, -0.01),
                    arm_swing_l=-0.22,
                    arm_swing_r=-0.20,
                    arm_out_l=0.06,
                    arm_out_r=0.055,
                    elbow_l=-0.26,
                    elbow_r=-0.24,
                    hand_l=-0.08,
                    hand_r=-0.08,
                    tail1=(0.0, 0.03, -0.03),
                    tail2=(0.0, 0.04, -0.05),
                    tail3=(0.0, 0.03, -0.06),
                    ear_l=(0.02, 0.02, 0.0),
                    ear_r=(0.02, -0.02, 0.0),
                    scarf1=(0.04, 0.0, 0.0),
                    scarf2=(0.065, 0.0, 0.0),
                    antenna1=(0.0, 0.06, 0.0),
                    antenna2=(0.0, 0.09, 0.0),
                ),
            ),
            # Overshoot: se yergue un pelín de más; brazos y orejas rebotan.
            (
                0.70,
                f2_biped(
                    0.054,
                    (flat(0.014), flat(0.014)),
                    root_scale=(1.012, 0.995, 1.012),
                    root_y=-0.002,
                    spine=(0.028, 0.0, -0.01),
                    chest=(0.006, 0.0, 0.005),
                    neck=(-0.03, 0.0, 0.005),
                    head=(-0.055, 0.0, 0.01),
                    arm_swing_l=0.10,
                    arm_swing_r=0.08,
                    arm_out_l=0.075,
                    arm_out_r=0.075,
                    elbow_l=-0.17,
                    elbow_r=-0.16,
                    hand_l=-0.06,
                    hand_r=-0.06,
                    tail1=(0.0, -0.03, 0.06),
                    tail2=(0.0, -0.04, 0.09),
                    tail3=(0.0, -0.03, 0.11),
                    ear_l=(-0.02, -0.05, 0.0),
                    ear_r=(-0.02, 0.05, 0.0),
                    scarf1=(-0.03, 0.0, 0.0),
                    scarf2=(-0.05, 0.0, 0.0),
                    antenna1=(0.0, -0.04, 0.0),
                    antenna2=(0.0, -0.07, 0.0),
                ),
            ),
            # Asentamiento con micro-rebote.
            (
                0.88,
                f2_biped(
                    0.048,
                    (flat(0.035), flat(0.035)),
                    root_scale=(0.996, 1.0, 0.995),
                    root_y=0.0,
                    spine=(0.048, 0.0, 0.005),
                    chest=(0.02, 0.0, 0.0),
                    neck=(-0.012, 0.0, 0.0),
                    head=(-0.02, 0.0, 0.005),
                    arm_swing_l=-0.015,
                    arm_swing_r=-0.015,
                    arm_out_l=0.075,
                    arm_out_r=0.075,
                    elbow_l=-0.15,
                    elbow_r=-0.15,
                    hand_l=-0.08,
                    hand_r=-0.08,
                    tail1=(0.0, 0.0, 0.03),
                    tail2=(0.0, 0.0, 0.05),
                    tail3=(0.0, 0.0, 0.06),
                    ear_l=(0.01, -0.02, 0.0),
                    ear_r=(0.01, 0.02, 0.0),
                    scarf1=(0.015, 0.0, 0.0),
                    scarf2=(0.025, 0.0, 0.0),
                    antenna1=(0.0, 0.02, 0.0),
                    antenna2=(0.0, 0.03, 0.0),
                ),
            ),
            (1.10, base),
        ],
    )
    clips["stand_to_sit"] = (
        dict(loop=False),
        [
            (0.0, base),
            # Anticipación: pequeño impulso hacia arriba y mirada al frente.
            (
                0.12,
                f2_biped(
                    0.053,
                    (flat(0.035), flat(0.035)),
                    root_scale=(0.996, 1.0, 1.004),
                    root_y=-0.002,
                    spine=(0.055, 0.0, -0.005),
                    chest=(0.028, 0.0, 0.0),
                    neck=(-0.02, 0.0, 0.0),
                    head=(-0.04, 0.0, 0.01),
                    arm_swing_l=-0.08,
                    arm_swing_r=-0.08,
                    arm_out_l=0.06,
                    arm_out_r=0.06,
                    elbow_l=-0.20,
                    elbow_r=-0.20,
                    hand_l=-0.07,
                    hand_r=-0.07,
                    tail1=(0.0, -0.02, 0.04),
                    tail2=(0.0, -0.03, 0.06),
                    tail3=(0.0, -0.02, 0.07),
                    ear_l=(0.0, 0.01, 0.0),
                    ear_r=(0.0, -0.01, 0.0),
                    scarf1=(-0.015, 0.0, 0.0),
                    scarf2=(-0.025, 0.0, 0.0),
                    antenna1=(0.0, -0.02, 0.0),
                    antenna2=(0.0, -0.03, 0.0),
                ),
            ),
            # Flexiona y adelanta los brazos para acompañar la bajada.
            (
                0.30,
                f2_biped(
                    0.036,
                    (flat(0.012, 0.001), flat(0.012, 0.001)),
                    root_scale=(1.004, 1.0, 0.996),
                    root_y=0.001,
                    spine=(0.075, 0.0, 0.005),
                    chest=(0.04, 0.0, 0.0),
                    neck=(-0.03, 0.0, 0.0),
                    head=(-0.02, 0.0, -0.01),
                    arm_swing_l=-0.25,
                    arm_swing_r=-0.25,
                    arm_out_l=0.05,
                    arm_out_r=0.05,
                    elbow_l=-0.30,
                    elbow_r=-0.30,
                    hand_l=-0.10,
                    hand_r=-0.10,
                    tail1=(0.0, 0.03, -0.03),
                    tail2=(0.0, 0.04, -0.05),
                    tail3=(0.0, 0.03, -0.06),
                    ear_l=(-0.015, -0.04, 0.0),
                    ear_r=(-0.015, 0.04, 0.0),
                    scarf1=(0.025, 0.0, 0.0),
                    scarf2=(0.04, 0.0, 0.0),
                    antenna1=(0.0, 0.04, 0.0),
                    antenna2=(0.0, 0.06, 0.0),
                ),
            ),
            # Baja la grupa; los pies se deslizan al frente por el suelo.
            (
                0.48,
                f2_biped(
                    0.017,
                    (flat(-0.075, 0.008), flat(-0.075, 0.008)),
                    root_scale=(1.008, 1.0, 0.992),
                    root_y=0.004,
                    spine=(0.11, 0.0, -0.005),
                    chest=(0.06, 0.0, 0.0),
                    neck=(-0.03, 0.0, 0.0),
                    head=(0.005, 0.0, 0.01),
                    arm_swing_l=-0.36,
                    arm_swing_r=-0.36,
                    arm_out_l=0.04,
                    arm_out_r=0.04,
                    elbow_l=-0.42,
                    elbow_r=-0.42,
                    hand_l=-0.12,
                    hand_r=-0.12,
                    tail1=(0.0, 0.06, -0.04),
                    tail2=(0.0, 0.08, -0.06),
                    tail3=(0.0, 0.06, -0.08),
                    ear_l=(-0.03, -0.05, 0.0),
                    ear_r=(-0.03, 0.05, 0.0),
                    scarf1=(0.06, 0.0, 0.0),
                    scarf2=(0.09, 0.0, 0.0),
                    antenna1=(0.0, 0.07, 0.0),
                    antenna2=(0.0, 0.10, 0.0),
                ),
            ),
            # Contacto con el suelo: pequeño squash y rebote de orejas.
            (
                0.66,
                f2_biped(
                    0.002,
                    (flat(-0.158, 0.006), flat(-0.158, 0.006)),
                    root_scale=(1.011, 1.0, 0.986),
                    root_y=0.003,
                    spine=(0.13, 0.0, 0.0),
                    chest=(0.07, 0.0, 0.0),
                    neck=(-0.02, 0.0, 0.0),
                    head=(0.035, 0.0, -0.01),
                    arm_swing_l=-0.30,
                    arm_swing_r=-0.30,
                    arm_out_l=0.03,
                    arm_out_r=0.03,
                    elbow_l=-0.36,
                    elbow_r=-0.36,
                    hand_l=-0.12,
                    hand_r=-0.12,
                    tail1=(0.0, 0.08, 0.02),
                    tail2=(0.0, 0.11, 0.03),
                    tail3=(0.0, 0.08, 0.04),
                    ear_l=(0.025, -0.02, 0.0),
                    ear_r=(0.025, 0.02, 0.0),
                    scarf1=(0.09, 0.0, 0.0),
                    scarf2=(0.13, 0.0, 0.0),
                    antenna1=(0.0, 0.11, 0.0),
                    antenna2=(0.0, 0.15, 0.0),
                ),
            ),
            # Asentamiento: patitas delanteras vuelven al reposo y la cola
            # se acomoda con un vaivén suave.
            (
                0.82,
                f2_biped(
                    0.0,
                    (flat(-0.20), flat(-0.20)),
                    root_scale=(1.007, 1.0, 0.993),
                    root_y=0.0,
                    spine=(0.022, 0.0, 0.0),
                    chest=(0.006, 0.0, 0.0),
                    neck=(-0.005, 0.0, 0.0),
                    head=(-0.015, 0.0, 0.0),
                    arm_swing_l=-0.245,
                    arm_swing_r=-0.245,
                    arm_out_l=0.01,
                    arm_out_r=0.01,
                    elbow_l=-0.10,
                    elbow_r=-0.10,
                    hand_l=-0.04,
                    hand_r=-0.04,
                    tail1=(0.0, 0.02, 0.08),
                    tail2=(0.0, 0.03, 0.12),
                    tail3=(0.0, 0.02, 0.15),
                    ear_l=(-0.015, -0.03, 0.0),
                    ear_r=(-0.015, 0.03, 0.0),
                    scarf1=(0.015, 0.0, 0.0),
                    scarf2=(0.025, 0.0, 0.0),
                    antenna1=(0.0, -0.02, 0.0),
                    antenna2=(0.0, -0.03, 0.0),
                ),
            ),
            (1.10, rest),
        ],
    )

    # --- Fase 2B: turn_left / turn_right ----------------------------------
    # Más desplazamiento de peso, contragiro de hombros/cadera, cabeza
    # adelantándose al giro y cola/orejas con retardo. Sin yaw en root: el
    # rumbo sigue siendo responsabilidad del gaitRoot del runtime.
    def f2_turn_keys(dir_sign):
        keys = []
        for i in range(9):
            t = 0.8 * i / 8.0
            u = i / 8.0
            w = 2.0 * math.pi * u
            s = math.sin(w)
            c = math.cos(w)
            lift_l = max(0.0, c)
            lift_r = max(0.0, -c)
            lift = max(lift_l, lift_r)
            left = (
                FOOT_BASE_Y + dir_sign * (0.020 * (1.0 - lift_l) - 0.022 * lift_l),
                ANKLE_Z + 0.062 * lift_l,
                -0.12 * lift_l,
            )
            right = (
                FOOT_BASE_Y - dir_sign * (0.020 * (1.0 - lift_r) - 0.022 * lift_r),
                ANKLE_Z + 0.062 * lift_r,
                -0.12 * lift_r,
            )
            root_x = 0.014 * lift_r - 0.014 * lift_l
            pose = f2_biped(
                STAND_ROOT_Z - 0.006 * lift + 0.0015 * math.sin(2.0 * w),
                (left, right),
                root_x=root_x,
                spine=(
                    0.052 + 0.006 * c,
                    0.045 * dir_sign + 0.020 * s,
                    0.060 * dir_sign + 0.025 * s,
                ),
                chest=(
                    0.020,
                    0.035 * dir_sign + 0.015 * s,
                    0.090 * dir_sign + 0.035 * s,
                ),
                neck=(-0.02, -0.015 * dir_sign, 0.03 * dir_sign),
                head=(
                    -0.03 + 0.010 * c,
                    -0.025 * dir_sign + 0.020 * math.sin(w - 0.3),
                    0.14 * dir_sign + 0.04 * math.sin(w - 0.4),
                ),
                arm_swing_l=0.26 * s,
                arm_swing_r=-0.26 * s,
                arm_out_l=ARM_OUT + 0.10,
                arm_out_r=ARM_OUT + 0.10,
                elbow_l=-0.26 + 0.08 * s,
                elbow_r=-0.26 - 0.08 * s,
                toe_l=0.18 * lift_l,
                toe_r=0.18 * lift_r,
                tail1=(
                    0.0,
                    0.05 * dir_sign,
                    0.13 * dir_sign + 0.05 * math.sin(w - 0.6),
                ),
                tail2=(
                    0.0,
                    0.03 * dir_sign,
                    0.10 * dir_sign + 0.06 * math.sin(w - 0.8),
                ),
                tail3=(
                    0.0,
                    0.02 * dir_sign,
                    0.12 * dir_sign + 0.08 * math.sin(w - 1.0),
                ),
                ear_l=(0.025 * math.sin(w - 0.3), -0.04, -0.03 * dir_sign),
                ear_r=(0.025 * math.sin(w - 0.3), 0.04, -0.03 * dir_sign),
                scarf1=(0.02 * math.sin(w - 0.5), -0.02 * dir_sign, 0.0),
                scarf2=(0.03 * math.sin(w - 0.7), -0.03 * dir_sign, 0.0),
                antenna1=(0.015 * math.sin(w - 0.4), 0.03, -0.03 * dir_sign),
                antenna2=(0.02 * math.sin(w - 0.6), 0.04, -0.05 * dir_sign),
            )
            keys.append((t, pose))
        return keys

    clips["turn_left"] = (dict(loop=True), f2_turn_keys(-1.0))
    clips["turn_right"] = (dict(loop=True), f2_turn_keys(1.0))

    # --- Fase 2C: think_paw ------------------------------------------------
    # Bucle de 2,8 s con la patita descansando bajo el mentón (sin tapar la
    # boca) y dos toquecitos de "estoy pensando". Respiración, cabeza, orejas
    # y cola acompañan con desfases distintos para que no sea mecánico.
    think_base = p(
        root_scale=(1.0, 1.0, 1.0),
        spine=(-0.02, -0.03, 0.03),
        chest=(-0.02, -0.02, 0.04),
        neck=(-0.03, -0.02, 0.08),
        head=(-0.14, -0.10, 0.14),
        ear_L_1=(0.0, -0.24, 0.06),
        ear_L_2=(0.0, -0.30, 0.10),
        ear_R_1=(0.0, 0.06, 0.02),
        ear_R_2=(0.0, 0.12, 0.04),
        arm_L_1=(-0.92, 0.34, 0.10),
        arm_L_2=(-0.55, 0.0, 0.0),
        arm_R_1=(0.06, -0.06, 0.0),
        arm_R_2=(0.02, 0.0, 0.0),
        tail_1=(0.0, 0.04, 0.06),
        tail_2=(0.0, 0.06, 0.10),
        tail_3=(0.0, 0.05, 0.14),
        antenna_1=(0.0, -0.06, 0.04),
        antenna_2=(0.0, -0.10, 0.06),
        scarf_1=(0.0, -0.02, 0.0),
        scarf_2=(0.0, -0.03, 0.0),
    )
    clips["think_paw"] = (
        dict(loop=True),
        [
            (0.0, think_base),
            # Inhala y ladea un poco más la cabeza.
            (
                0.36,
                merge(
                    think_base,
                    dict(
                        root_scale=(0.998, 1.0, 1.002),
                        spine=(-0.025, -0.03, 0.03),
                        chest=(-0.028, -0.02, 0.04),
                        neck=(-0.035, -0.02, 0.085),
                        head=(-0.17, -0.11, 0.15),
                        arm_L_1=(-0.90, 0.34, 0.10),
                        arm_L_2=(-0.50, 0.0, 0.0),
                        ear_L_1=(0.0, -0.26, 0.06),
                        ear_L_2=(0.0, -0.33, 0.10),
                        ear_R_1=(0.0, 0.07, 0.02),
                        ear_R_2=(0.0, 0.13, 0.04),
                        tail_1=(0.0, 0.04, -0.04),
                        tail_2=(0.0, 0.06, -0.07),
                        tail_3=(0.0, 0.05, -0.10),
                        antenna_1=(0.0, -0.07, 0.04),
                        antenna_2=(0.0, -0.11, 0.06),
                    ),
                ),
            ),
            # Primer toquecito: la patita sube al mentón, la cabeza asiente.
            (
                0.74,
                merge(
                    think_base,
                    dict(
                        root_scale=(1.002, 1.0, 0.996),
                        spine=(-0.018, -0.03, 0.03),
                        chest=(-0.018, -0.02, 0.04),
                        neck=(-0.025, -0.025, 0.085),
                        head=(-0.105, -0.115, 0.16),
                        arm_L_1=(-0.975, 0.36, 0.09),
                        arm_L_2=(-0.74, 0.0, 0.0),
                        ear_L_1=(0.0, -0.22, 0.06),
                        ear_L_2=(0.0, -0.27, 0.10),
                        ear_R_1=(0.0, 0.05, 0.02),
                        ear_R_2=(0.0, 0.10, 0.04),
                        tail_1=(0.0, 0.04, 0.10),
                        tail_2=(0.0, 0.06, 0.16),
                        tail_3=(0.0, 0.05, 0.20),
                        antenna_1=(0.0, -0.04, 0.04),
                        antenna_2=(0.0, -0.07, 0.06),
                    ),
                ),
            ),
            # Suelta con un pequeño rebote.
            (
                1.04,
                merge(
                    think_base,
                    dict(
                        root_scale=(0.998, 1.0, 1.001),
                        neck=(-0.032, -0.02, 0.08),
                        head=(-0.15, -0.095, 0.135),
                        arm_L_1=(-0.905, 0.33, 0.11),
                        arm_L_2=(-0.52, 0.0, 0.0),
                        ear_L_1=(0.0, -0.25, 0.06),
                        ear_L_2=(0.0, -0.32, 0.10),
                        ear_R_1=(0.0, 0.065, 0.02),
                        ear_R_2=(0.0, 0.125, 0.04),
                        tail_1=(0.0, 0.04, -0.01),
                        tail_2=(0.0, 0.06, -0.02),
                        tail_3=(0.0, 0.05, -0.03),
                        antenna_1=(0.0, -0.055, 0.04),
                        antenna_2=(0.0, -0.09, 0.06),
                    ),
                ),
            ),
            # Segundo pensamiento: ladea al otro lado y toca más suave.
            (
                1.46,
                merge(
                    think_base,
                    dict(
                        root_scale=(0.999, 1.0, 1.001),
                        spine=(-0.022, -0.025, 0.02),
                        chest=(-0.022, -0.015, 0.03),
                        neck=(-0.03, -0.015, 0.07),
                        head=(-0.16, -0.055, 0.12),
                        arm_L_1=(-0.93, 0.35, 0.10),
                        arm_L_2=(-0.51, 0.0, 0.0),
                        ear_L_1=(0.0, -0.25, 0.05),
                        ear_L_2=(0.0, -0.32, 0.09),
                        ear_R_1=(0.0, 0.07, 0.02),
                        ear_R_2=(0.0, 0.14, 0.04),
                        tail_1=(0.0, 0.04, -0.07),
                        tail_2=(0.0, 0.06, -0.11),
                        tail_3=(0.0, 0.05, -0.15),
                        antenna_1=(0.0, -0.065, 0.03),
                        antenna_2=(0.0, -0.105, 0.05),
                    ),
                ),
            ),
            (
                1.80,
                merge(
                    think_base,
                    dict(
                        root_scale=(1.001, 1.0, 0.998),
                        spine=(-0.02, -0.028, 0.028),
                        chest=(-0.02, -0.018, 0.038),
                        neck=(-0.026, -0.02, 0.08),
                        head=(-0.12, -0.075, 0.15),
                        arm_L_1=(-0.955, 0.355, 0.095),
                        arm_L_2=(-0.70, 0.0, 0.0),
                        ear_L_1=(0.0, -0.23, 0.05),
                        ear_L_2=(0.0, -0.29, 0.09),
                        ear_R_1=(0.0, 0.06, 0.02),
                        ear_R_2=(0.0, 0.12, 0.04),
                        tail_1=(0.0, 0.04, 0.03),
                        tail_2=(0.0, 0.06, 0.05),
                        tail_3=(0.0, 0.05, 0.07),
                        antenna_1=(0.0, -0.05, 0.04),
                        antenna_2=(0.0, -0.08, 0.06),
                    ),
                ),
            ),
            (
                2.12,
                merge(
                    think_base,
                    dict(
                        root_scale=(0.998, 1.0, 1.001),
                        head=(-0.145, -0.085, 0.135),
                        arm_L_1=(-0.91, 0.335, 0.105),
                        arm_L_2=(-0.54, 0.0, 0.0),
                        ear_L_1=(0.0, -0.245, 0.06),
                        ear_L_2=(0.0, -0.31, 0.10),
                        tail_1=(0.0, 0.04, 0.10),
                        tail_2=(0.0, 0.06, 0.16),
                        tail_3=(0.0, 0.05, 0.21),
                        antenna_1=(0.0, -0.06, 0.04),
                        antenna_2=(0.0, -0.10, 0.06),
                    ),
                ),
            ),
            (
                2.46,
                merge(
                    think_base,
                    dict(
                        root_scale=(1.0, 1.0, 0.999),
                        head=(-0.135, -0.10, 0.145),
                        tail_1=(0.0, 0.04, 0.02),
                        tail_2=(0.0, 0.06, 0.04),
                        tail_3=(0.0, 0.05, 0.05),
                    ),
                ),
            ),
            (2.80, think_base),
        ],
    )

    # --- Fase 2D: sleep_loop (Fase 9: respiración tumbada) ---------------
    # Dos respiraciones lentas y ligeramente distintas sobre la pose tumbada.
    # La caja del cuerpo se expande en vertical con `root_scale` en el eje Y
    # de reposo de la raíz (que tras inclinarse mira hacia arriba) y se
    # compensa con root_loc z para que las patitas y el vientre no se
    # despeguen del suelo. Cabeza, orejas, patitas, cola, antena y bufanda
    # siguen con retardos; el loop empieza y termina exactamente en `sleep_pose`.
    def f2_sleep_breath(
        scale_y=0.0,
        head_extra=0.0,
        sway=0.0,
        ear_extra=0.0,
        tail_extra=0.0,
        arm_extra=0.0,
        scarf_extra=0.0,
    ):
        # El eje local Z de la raíz (Y de reposo) apunta hacia abajo tras
        # inclinarse: al expandir la caja las patitas bajarían; se sube la
        # raíz ~0.325 por unidad de escala para dejarlas apoyadas (+2 mm).
        z_lift = 0.30 * scale_y
        base_scale = sleep_pose["root_scale"]
        return merge(
            sleep_pose,
            dict(
                root_loc=(
                    sleep_pose["root_loc"][0],
                    sleep_pose["root_loc"][1],
                    sleep_pose["root_loc"][2] + z_lift,
                ),
                root_scale=(
                    base_scale[0] * (1.0 + scale_y * 0.15),
                    base_scale[1] * (1.0 + scale_y),
                    base_scale[2] * (1.0 + scale_y * 0.10),
                ),
                hips=(sleep_pose["hips"][0], 0.0, sway * 0.15),
                spine=(sleep_pose["spine"][0], 0.0, sway * 0.30),
                chest=(sleep_pose["chest"][0], 0.0, sway * 0.25),
                neck=(
                    sleep_pose["neck"][0] - head_extra * 0.35,
                    0.0,
                    sway * 0.20,
                ),
                head=(
                    sleep_pose["head"][0] + head_extra,
                    sleep_pose["head"][1] + sway,
                    sleep_pose["head"][2],
                ),
                ear_L_1=(0.0, sleep_pose["ear_L_1"][1] + ear_extra, 0.0),
                ear_L_2=(0.0, sleep_pose["ear_L_2"][1] + ear_extra * 1.6, 0.0),
                ear_R_1=(0.0, sleep_pose["ear_R_1"][1] - ear_extra, 0.0),
                ear_R_2=(0.0, sleep_pose["ear_R_2"][1] - ear_extra * 1.6, 0.0),
                arm_L_1=(
                    sleep_pose["arm_L_1"][0] + arm_extra,
                    sleep_pose["arm_L_1"][1],
                    0.0,
                ),
                arm_R_1=(
                    sleep_pose["arm_R_1"][0] + arm_extra,
                    sleep_pose["arm_R_1"][1],
                    0.0,
                ),
                arm_L_2=(sleep_pose["arm_L_2"][0] - arm_extra * 0.4, 0.0, 0.0),
                arm_R_2=(sleep_pose["arm_R_2"][0] - arm_extra * 0.4, 0.0, 0.0),
                tail_1=(0.0, sleep_pose["tail_1"][1], tail_extra * 0.4),
                tail_2=(0.0, sleep_pose["tail_2"][1], tail_extra * 0.8),
                tail_3=(0.0, sleep_pose["tail_3"][1], tail_extra),
                antenna_1=(
                    0.0,
                    sleep_pose["antenna_1"][1] - ear_extra * 0.8,
                    0.02 * sway,
                ),
                antenna_2=(
                    0.0,
                    sleep_pose["antenna_2"][1] - ear_extra * 1.3,
                    0.03 * sway,
                ),
                antenna_3=(
                    0.0,
                    sleep_pose.get("antenna_3", (0.0, 0.0, 0.0))[1] - ear_extra * 1.0,
                    0.03 * sway,
                ),
                scarf_1=(sleep_pose["scarf_1"][0] + scarf_extra * 0.5, 0.0, 0.0),
                scarf_2=(sleep_pose["scarf_2"][0] + scarf_extra, 0.0, 0.0),
            ),
        )

    clips["sleep_loop"] = (
        dict(loop=True, hold=True),
        [
            (0.0, sleep_pose),
            # Primera inspiración.
            (0.55, f2_sleep_breath(0.008, -0.004, 0.004, 0.005, 0.008, 0.004, 0.004)),
            (1.25, f2_sleep_breath(0.022, -0.012, 0.008, 0.012, 0.018, 0.010, 0.010)),
            # Al soltar el aire la cabeza se le vence un pelín y las orejas
            # y la antena llegan tarde.
            (1.95, f2_sleep_breath(0.010, 0.008, 0.002, -0.004, -0.008, 0.002, 0.002)),
            (
                2.60,
                f2_sleep_breath(0.001, 0.003, -0.003, -0.003, -0.010, -0.001, -0.002),
            ),
            # Segunda inspiración (un poco más corta y con balanceo opuesto).
            (3.05, f2_sleep_breath(0.007, -0.003, -0.004, 0.005, -0.006, 0.004, 0.004)),
            (3.80, f2_sleep_breath(0.019, -0.010, -0.007, 0.010, -0.014, 0.009, 0.009)),
            (4.38, f2_sleep_breath(0.009, 0.007, -0.002, -0.004, 0.006, 0.002, 0.002)),
            (4.88, f2_sleep_breath(0.001, 0.003, 0.002, -0.002, 0.008, -0.001, -0.001)),
            (5.20, sleep_pose),
        ],
    )

    # --- Fase 2E: eat_chew ------------------------------------------------
    # Bucle de 1,6 s: sujeta un bocadito con las dos patitas a la altura del
    # pecho y da dos mordiscos con cabeceo, squash suave, orejas y cola con
    # retardo. La cara (morphs) la superpone el runtime.
    eat_base = p(
        root_scale=(1.0, 1.0, 1.0),
        spine=(0.055, 0.0, 0.0),
        chest=(0.043, 0.0, 0.0),
        neck=(0.05, 0.0, 0.0),
        head=(0.10, 0.0, -0.02),
        ear_L_1=(0.0, -0.05, 0.0),
        ear_L_2=(0.0, -0.08, 0.0),
        ear_R_1=(0.0, 0.05, 0.0),
        ear_R_2=(0.0, 0.08, 0.0),
        arm_L_1=(-0.82, 0.34, 0.10),
        arm_L_2=(-0.95, 0.0, 0.0),
        arm_R_1=(-0.82, -0.34, -0.10),
        arm_R_2=(-0.95, 0.0, 0.0),
        tail_1=(0.0, 0.08, 0.08),
        tail_2=(0.0, 0.10, 0.12),
        tail_3=(0.0, 0.08, 0.14),
        antenna_1=(0.0, 0.04, 0.0),
        antenna_2=(0.0, 0.06, 0.0),
        scarf_1=(0.02, 0.0, 0.0),
        scarf_2=(0.03, 0.0, 0.0),
    )

    def f2_eat(bite=0.0, lift=0.0, tilt=0.0, sway=0.0, ear=0.0, scarf=0.0, ant=0.0):
        return merge(
            eat_base,
            dict(
                root_scale=(
                    1.0 + 0.007 * max(0.0, bite),
                    1.0 + 0.005 * max(0.0, bite),
                    1.0 - 0.011 * max(0.0, bite) + 0.005 * max(0.0, -bite),
                ),
                spine=(0.055 + 0.032 * bite, 0.0, sway * 0.008),
                chest=(0.043 + 0.024 * bite, 0.0, sway * 0.006),
                neck=(0.05 + 0.050 * bite, tilt * 0.015, sway * 0.012),
                head=(0.10 + 0.135 * bite, tilt * 0.05, -0.02 + tilt * 0.035),
                ear_L_1=(0.0, -0.05 + ear, 0.0),
                ear_L_2=(0.0, -0.08 + ear * 1.5, 0.0),
                ear_R_1=(0.0, 0.05 - ear, 0.0),
                ear_R_2=(0.0, 0.08 - ear * 1.5, 0.0),
                arm_L_1=(-0.82 - 0.12 * lift, 0.34 + 0.045 * lift, 0.10 - 0.02 * lift),
                arm_L_2=(-0.95 + 0.10 * lift, 0.0, 0.0),
                arm_R_1=(
                    -0.82 - 0.12 * lift,
                    -0.34 - 0.045 * lift,
                    -0.10 + 0.02 * lift,
                ),
                arm_R_2=(-0.95 + 0.10 * lift, 0.0, 0.0),
                tail_1=(0.0, 0.08 + 0.01 * sway, 0.08 + 0.07 * sway),
                tail_2=(0.0, 0.10 + 0.015 * sway, 0.12 + 0.10 * sway),
                tail_3=(0.0, 0.08 + 0.01 * sway, 0.14 + 0.13 * sway),
                antenna_1=(0.0, 0.04 + ant, 0.0),
                antenna_2=(0.0, 0.06 + ant * 1.4, 0.0),
                scarf_1=(0.02 + scarf * 0.5, 0.0, 0.0),
                scarf_2=(0.03 + scarf, 0.0, 0.0),
            ),
        )

    clips["eat_chew"] = (
        dict(loop=True),
        [
            (0.0, f2_eat(0.0, 0.0, 0.0, 0.8, 0.0, 0.0, 0.0)),
            # Anticipación: levanta la vista y las patitas, orejas atentas.
            (0.18, f2_eat(-0.18, 0.70, -0.2, 0.2, 0.035, -0.01, -0.015)),
            # Mordisco 1 (ladeado a un lado).
            (0.38, f2_eat(1.0, 1.0, -0.6, -1.0, -0.05, 0.04, 0.05)),
            (0.56, f2_eat(0.15, 0.55, -0.1, -0.4, 0.03, -0.02, 0.02)),
            # Anticipación 2 (más corta, leve ladeo al otro lado).
            (0.72, f2_eat(-0.12, 0.75, 0.2, 0.1, 0.025, -0.008, -0.01)),
            # Mordisco 2.
            (0.92, f2_eat(0.9, 1.0, 0.5, 1.0, -0.04, 0.035, 0.045)),
            (1.10, f2_eat(0.12, 0.50, 0.1, 0.5, 0.025, -0.015, 0.018)),
            # Rebote y asentamiento antes de cerrar el bucle.
            (1.28, f2_eat(-0.08, 0.25, 0.0, 0.2, 0.012, -0.005, -0.008)),
            (1.44, f2_eat(0.05, 0.08, 0.0, 0.5, -0.005, 0.004, 0.006)),
            (1.60, f2_eat(0.0, 0.0, 0.0, 0.8, 0.0, 0.0, 0.0)),
        ],
    )

    # --- Fase 2F: idle_yawn / idle_stretch / wake_stretch -----------------
    # Los brazos suben abiertos en V (nunca cruzados delante de la cara).
    clips["idle_yawn"] = (
        dict(loop=False),
        [
            (0.0, idle_pose),
            # Anticipación: inhala y empieza a subir la patita izquierda.
            (
                0.42,
                merge(
                    idle_pose,
                    dict(
                        root_scale=(0.995, 1.0, 1.004),
                        spine=(-0.02, 0.0, 0.0),
                        chest=(-0.025, 0.0, 0.0),
                        neck=(-0.045, 0.0, 0.0),
                        head=(-0.07, 0.02, 0.02),
                        ear_L_1=(0.0, -0.015, 0.0),
                        ear_L_2=(0.0, -0.02, 0.0),
                        ear_R_1=(0.0, 0.015, 0.0),
                        ear_R_2=(0.0, 0.02, 0.0),
                        arm_L_1=(-0.42, 0.22, 0.05),
                        arm_L_2=(-0.28, 0.0, 0.0),
                        arm_R_1=(0.02, -0.04, 0.0),
                        arm_R_2=(-0.02, 0.0, 0.0),
                        tail_1=(0.0, 0.0, 0.02),
                        tail_2=(0.0, 0.01, 0.03),
                        tail_3=(0.0, 0.0, 0.04),
                        antenna_1=(0.0, -0.01, 0.0),
                        antenna_2=(0.0, -0.02, 0.0),
                        scarf_1=(-0.01, 0.0, 0.0),
                        scarf_2=(-0.015, 0.0, 0.0),
                    ),
                ),
            ),
            # Bostezo: cabeza atrás, pecho abierto y patita tímida junto al
            # hocico (sin tapar la boca del todo).
            (
                0.95,
                p(
                    root_scale=(0.982, 0.995, 1.03),
                    hips=(-0.02, 0.0, 0.0),
                    spine=(-0.065, 0.0, 0.0),
                    chest=(-0.075, 0.0, 0.0),
                    neck=(-0.13, 0.01, 0.0),
                    head=(-0.24, 0.05, -0.02),
                    ear_L_1=(0.0, 0.08, 0.0),
                    ear_L_2=(0.0, 0.16, 0.0),
                    ear_R_1=(0.0, -0.08, 0.0),
                    ear_R_2=(0.0, -0.16, 0.0),
                    arm_L_1=(-0.95, 0.36, 0.12),
                    arm_L_2=(-0.75, 0.0, 0.0),
                    arm_R_1=(0.05, -0.04, 0.0),
                    arm_R_2=(-0.07, 0.0, 0.0),
                    tail_1=(0.0, -0.04, 0.0),
                    tail_2=(0.0, -0.08, 0.02),
                    tail_3=(0.0, -0.08, 0.03),
                    antenna_1=(0.0, 0.10, 0.0),
                    antenna_2=(0.0, 0.15, 0.0),
                    scarf_1=(0.03, 0.0, 0.0),
                    scarf_2=(0.05, 0.0, 0.0),
                ),
            ),
            (
                1.35,
                p(
                    root_scale=(0.98, 0.995, 1.035),
                    hips=(-0.022, 0.0, 0.0),
                    spine=(-0.075, 0.0, 0.0),
                    chest=(-0.085, 0.0, 0.0),
                    neck=(-0.15, 0.012, 0.0),
                    head=(-0.30, 0.07, 0.02),
                    ear_L_1=(0.0, 0.10, 0.0),
                    ear_L_2=(0.0, 0.21, 0.0),
                    ear_R_1=(0.0, -0.10, 0.0),
                    ear_R_2=(0.0, -0.21, 0.0),
                    arm_L_1=(-0.99, 0.37, 0.12),
                    arm_L_2=(-0.80, 0.0, 0.02),
                    arm_R_1=(0.07, -0.07, 0.0),
                    arm_R_2=(-0.09, 0.0, 0.0),
                    tail_1=(0.0, -0.06, 0.0),
                    tail_2=(0.0, -0.11, 0.03),
                    tail_3=(0.0, -0.13, 0.05),
                    antenna_1=(0.0, 0.15, 0.01),
                    antenna_2=(0.0, 0.22, 0.02),
                    scarf_1=(0.05, 0.0, 0.0),
                    scarf_2=(0.08, 0.0, 0.0),
                ),
            ),
            # Suelta el aire y baja la patita con un pequeño rebote.
            (
                1.72,
                p(
                    root_scale=(1.008, 1.0, 0.994),
                    spine=(0.02, 0.0, 0.0),
                    chest=(0.025, 0.0, 0.0),
                    neck=(0.03, 0.0, 0.0),
                    head=(0.05, 0.0, -0.04),
                    ear_L_1=(0.0, 0.03, 0.0),
                    ear_L_2=(0.0, 0.06, 0.0),
                    ear_R_1=(0.0, -0.03, 0.0),
                    ear_R_2=(0.0, -0.06, 0.0),
                    arm_L_1=(-0.38, 0.05, 0.11),
                    arm_L_2=(-0.24, 0.0, 0.04),
                    arm_R_1=(-0.02, -0.03, 0.0),
                    arm_R_2=(-0.01, 0.0, 0.0),
                    tail_1=(0.0, 0.02, -0.04),
                    tail_2=(0.0, 0.03, -0.06),
                    tail_3=(0.0, 0.02, -0.07),
                    antenna_1=(0.0, -0.04, 0.0),
                    antenna_2=(0.0, -0.06, 0.0),
                    scarf_1=(-0.02, 0.0, 0.0),
                    scarf_2=(-0.03, 0.0, 0.0),
                ),
            ),
            (
                2.08,
                merge(
                    idle_pose,
                    dict(
                        root_scale=(1.001, 1.0, 0.999),
                        head=(0.0, 0.02, 0.02),
                        ear_L_1=(0.0, -0.01, 0.0),
                        ear_L_2=(0.0, -0.015, 0.0),
                        ear_R_1=(0.0, 0.01, 0.0),
                        ear_R_2=(0.0, 0.015, 0.0),
                        arm_L_1=(-0.015, 0.02, 0.0),
                        arm_L_2=(-0.01, 0.0, 0.0),
                        arm_R_1=(-0.01, -0.02, 0.0),
                        arm_R_2=(-0.005, 0.0, 0.0),
                        tail_1=(0.0, 0.025, 0.065),
                        tail_2=(0.0, 0.035, 0.095),
                        tail_3=(0.0, 0.025, 0.115),
                        antenna_1=(0.0, 0.035, 0.0),
                        antenna_2=(0.0, 0.045, 0.0),
                    ),
                ),
            ),
            (2.40, idle_pose),
        ],
    )

    clips["idle_stretch"] = (
        dict(loop=False),
        [
            (0.0, idle_pose),
            # Anticipación: encoge un poco los hombros mientras abre los brazos.
            (
                0.55,
                merge(
                    idle_pose,
                    dict(
                        root_scale=(0.995, 1.0, 1.003),
                        spine=(-0.03, 0.0, 0.0),
                        chest=(-0.035, 0.0, 0.0),
                        neck=(-0.05, 0.01, 0.0),
                        head=(-0.09, 0.03, -0.04),
                        ear_L_1=(0.0, 0.02, 0.0),
                        ear_L_2=(0.0, 0.05, 0.0),
                        ear_R_1=(0.0, -0.02, 0.0),
                        ear_R_2=(0.0, -0.05, 0.0),
                        arm_L_1=(-0.78, -0.10, 0.36),
                        arm_L_2=(-0.50, 0.0, 0.15),
                        arm_R_1=(-0.66, 0.09, -0.30),
                        arm_R_2=(-0.42, 0.0, -0.12),
                        tail_1=(0.0, 0.02, -0.02),
                        tail_2=(0.0, 0.03, -0.03),
                        tail_3=(0.0, 0.02, -0.04),
                        antenna_1=(0.0, 0.06, 0.0),
                        antenna_2=(0.0, 0.09, 0.0),
                        scarf_1=(0.02, 0.0, 0.0),
                        scarf_2=(0.03, 0.0, 0.0),
                    ),
                ),
            ),
            # Estiramiento en V: pecho abierto, cabeza atrás y cola arriba.
            (
                1.20,
                p(
                    root_scale=(0.978, 1.0, 1.035),
                    hips=(-0.02, 0.0, 0.0),
                    spine=(-0.085, 0.0, 0.02),
                    chest=(-0.085, 0.0, 0.01),
                    neck=(-0.11, 0.0, -0.02),
                    head=(-0.20, 0.05, -0.08),
                    ear_L_1=(0.0, -0.06, 0.0),
                    ear_L_2=(0.0, -0.08, 0.0),
                    ear_R_1=(0.0, 0.06, 0.0),
                    ear_R_2=(0.0, 0.08, 0.0),
                    arm_L_1=(-1.40, -0.12, 0.60),
                    arm_L_2=(-0.40, 0.0, 0.24),
                    arm_R_1=(-1.42, 0.12, -0.62),
                    arm_R_2=(-0.38, 0.0, -0.22),
                    tail_1=(0.0, 0.10, 0.08),
                    tail_2=(0.0, 0.15, 0.12),
                    tail_3=(0.0, 0.14, 0.15),
                    antenna_1=(0.0, 0.14, -0.04),
                    antenna_2=(0.0, 0.21, -0.06),
                    scarf_1=(0.06, -0.03, 0.0),
                    scarf_2=(0.10, -0.05, 0.0),
                ),
            ),
            # Micro-impulso extra con la cabeza ladeándose al otro lado.
            (
                1.62,
                p(
                    root_scale=(0.975, 1.0, 1.038),
                    hips=(-0.022, 0.0, 0.0),
                    spine=(-0.09, 0.0, -0.01),
                    chest=(-0.088, 0.0, 0.0),
                    neck=(-0.12, 0.0, 0.02),
                    head=(-0.22, 0.02, 0.05),
                    ear_L_1=(0.0, -0.075, 0.0),
                    ear_L_2=(0.0, -0.10, 0.0),
                    ear_R_1=(0.0, 0.075, 0.0),
                    ear_R_2=(0.0, 0.10, 0.0),
                    arm_L_1=(-1.44, -0.13, 0.64),
                    arm_L_2=(-0.35, 0.0, 0.26),
                    arm_R_1=(-1.40, 0.12, -0.60),
                    arm_R_2=(-0.36, 0.0, -0.23),
                    tail_1=(0.0, 0.11, 0.02),
                    tail_2=(0.0, 0.16, 0.03),
                    tail_3=(0.0, 0.16, 0.04),
                    antenna_1=(0.0, 0.16, -0.02),
                    antenna_2=(0.0, 0.24, -0.03),
                    scarf_1=(0.07, -0.015, 0.0),
                    scarf_2=(0.12, -0.025, 0.0),
                ),
            ),
            # Suelta con rebote hacia delante y brazos que bajan con retardo.
            (
                2.02,
                p(
                    root_scale=(1.006, 1.0, 0.996),
                    spine=(0.025, 0.02, 0.0),
                    chest=(0.02, 0.01, 0.0),
                    neck=(0.01, 0.02, -0.02),
                    head=(0.06, 0.06, 0.08),
                    ear_L_1=(0.0, 0.03, 0.0),
                    ear_L_2=(0.0, 0.06, 0.0),
                    ear_R_1=(0.0, -0.03, 0.0),
                    ear_R_2=(0.0, -0.06, 0.0),
                    arm_L_1=(-0.42, -0.02, 0.22),
                    arm_L_2=(-0.22, 0.0, 0.08),
                    arm_R_1=(-0.38, 0.02, -0.20),
                    arm_R_2=(-0.20, 0.0, -0.07),
                    tail_1=(0.0, 0.04, -0.08),
                    tail_2=(0.0, 0.06, -0.12),
                    tail_3=(0.0, 0.05, -0.15),
                    antenna_1=(0.0, -0.04, 0.03),
                    antenna_2=(0.0, -0.06, 0.05),
                    scarf_1=(-0.03, 0.02, 0.0),
                    scarf_2=(-0.05, 0.03, 0.0),
                ),
            ),
            # Asentamiento con micro-rebote.
            (
                2.40,
                merge(
                    idle_pose,
                    dict(
                        root_scale=(0.999, 1.0, 1.001),
                        spine=(-0.01, 0.01, 0.0),
                        chest=(-0.008, 0.0, 0.0),
                        head=(-0.02, 0.03, 0.02),
                        ear_L_1=(0.0, -0.01, 0.0),
                        ear_L_2=(0.0, -0.015, 0.0),
                        ear_R_1=(0.0, 0.01, 0.0),
                        ear_R_2=(0.0, 0.015, 0.0),
                        arm_L_1=(-0.12, 0.02, 0.04),
                        arm_L_2=(-0.05, 0.0, 0.01),
                        arm_R_1=(-0.10, -0.02, -0.035),
                        arm_R_2=(-0.045, 0.0, -0.01),
                        tail_1=(0.0, 0.025, 0.065),
                        tail_2=(0.0, 0.035, 0.095),
                        tail_3=(0.0, 0.025, 0.115),
                        antenna_1=(0.0, 0.035, 0.0),
                        antenna_2=(0.0, 0.045, 0.0),
                    ),
                ),
            ),
            (2.80, idle_pose),
        ],
    )

    clips["wake_stretch"] = (
        dict(loop=False),
        [
            (0.0, sleep_pose),
            (
                0.45,
                p(
                    root=(1.38, 0.0, -1.334),
                    root_loc=(0.414, 0.2392, 0.3215),
                    root_scale=(1.028, 0.871, 1.0),
                    hips=(0.074, 0.0, 0.0),
                    spine=(0.092, 0.0, 0.0),
                    chest=(0.037, 0.0, 0.0),
                    neck=(-0.481, 0.38, 0.263),
                    head=(-0.714, 0.604, 0.326),
                    ear_L_1=(0.0, 0.256, 0.0),
                    ear_L_2=(0.0, 0.31, 0.0),
                    ear_R_1=(0.0, -0.228, 0.0),
                    ear_R_2=(0.0, -0.274, 0.0),
                    arm_L_1=(-0.414, 0.232, 0.0),
                    arm_L_2=(-1.61, 0.0, 0.0),
                    hand_L=(0.23, 0.0, 0.0),
                    arm_R_1=(-0.414, -0.232, 0.0),
                    arm_R_2=(-1.61, 0.0, 0.0),
                    hand_R=(0.23, 0.0, 0.0),
                    leg_L_1=(0.368, 0.0, 0.0),
                    leg_L_2=(-0.23, 0.0, 0.0),
                    foot_L=(-0.55, 0.0, 0.0),
                    leg_R_1=(0.368, 0.0, 0.0),
                    leg_R_2=(-0.23, 0.0, 0.0),
                    foot_R=(-0.55, 0.0, 0.0),
                    tail_1=(0.0, -0.228, 0.004),
                    tail_2=(0.0, -0.32, 0.006),
                    tail_3=(0.0, -0.32, 0.008),
                    antenna_1=(0.0, -1.01, 0.0),
                    antenna_2=(0.0, -1.101, 0.0),
                    antenna_3=(0.0, -0.598, 0.0),
                    scarf_1=(0.23, 0.0, 0.0),
                    scarf_2=(0.322, 0.0, 0.0),
                ),
            ),
            (
                0.68,
                p(
                    root=(1.2, 0.0, -1.16),
                    root_loc=(0.36, 0.208, 0.2729),
                    root_scale=(1.024, 0.888, 1.0),
                    hips=(0.064, 0.0, 0.0),
                    spine=(0.08, 0.0, 0.0),
                    chest=(0.032, 0.0, 0.0),
                    neck=(-0.445, 0.298, 0.27),
                    head=(-0.652, 0.483, 0.356),
                    ear_L_1=(0.0, 0.22, 0.0),
                    ear_L_2=(0.0, 0.266, 0.0),
                    ear_R_1=(0.0, -0.196, 0.0),
                    ear_R_2=(0.0, -0.234, 0.0),
                    arm_L_1=(-0.36, 0.204, 0.0),
                    arm_L_2=(-1.4, 0.0, 0.0),
                    hand_L=(0.2, 0.0, 0.0),
                    arm_R_1=(-0.36, -0.204, 0.0),
                    arm_R_2=(-1.4, 0.0, 0.0),
                    hand_R=(0.2, 0.0, 0.0),
                    leg_L_1=(0.32, 0.0, 0.0),
                    leg_L_2=(-0.2, 0.0, 0.0),
                    foot_L=(-0.55, 0.0, 0.0),
                    leg_R_1=(0.32, 0.0, 0.0),
                    leg_R_2=(-0.2, 0.0, 0.0),
                    foot_R=(-0.55, 0.0, 0.0),
                    tail_1=(0.0, -0.196, 0.01),
                    tail_2=(0.0, -0.274, 0.016),
                    tail_3=(0.0, -0.276, 0.02),
                    antenna_1=(0.0, -0.874, 0.0),
                    antenna_2=(0.0, -0.952, 0.0),
                    antenna_3=(0.0, -0.52, 0.0),
                    scarf_1=(0.2, 0.0, 0.0),
                    scarf_2=(0.28, 0.0, 0.0),
                ),
            ),
            (
                0.90,
                p(
                    root=(0.825, 0.0, -0.7975),
                    root_loc=(0.2475, 0.143, 0.1958),
                    root_scale=(1.016, 0.923, 1.0),
                    hips=(0.044, 0.0, 0.0),
                    spine=(0.055, 0.0, 0.0),
                    chest=(0.022, 0.0, 0.0),
                    neck=(-0.343, 0.142, 0.228),
                    head=(-0.503, 0.239, 0.323),
                    ear_L_1=(0.0, 0.145, 0.0),
                    ear_L_2=(0.0, 0.174, 0.0),
                    ear_R_1=(0.0, -0.129, 0.0),
                    ear_R_2=(0.0, -0.151, 0.0),
                    arm_L_1=(-0.25, 0.15, 0.35),
                    arm_L_2=(-0.95, 0.0, 0.0),
                    hand_L=(0.138, 0.0, 0.0),
                    arm_R_1=(-0.25, -0.15, -0.35),
                    arm_R_2=(-0.95, 0.0, 0.0),
                    hand_R=(0.138, 0.0, 0.0),
                    leg_L_1=(0.22, 0.0, 0.0),
                    leg_L_2=(-0.138, 0.0, 0.0),
                    foot_L=(-0.55, 0.0, 0.0),
                    leg_R_1=(0.22, 0.0, 0.0),
                    leg_R_2=(-0.138, 0.0, 0.0),
                    foot_R=(-0.55, 0.0, 0.0),
                    tail_1=(0.0, -0.129, 0.022),
                    tail_2=(0.0, -0.179, 0.036),
                    tail_3=(0.0, -0.184, 0.045),
                    antenna_1=(0.0, -0.592, 0.0),
                    antenna_2=(0.0, -0.642, 0.0),
                    antenna_3=(0.0, -0.358, 0.0),
                    scarf_1=(0.138, 0.0, 0.0),
                    scarf_2=(0.193, 0.0, 0.0),
                ),
            ),
            (
                1.40,
                p(
                    root=(0.33, 0.0, -0.319),
                    root_loc=(0.099, 0.0572, 0.085),
                    root_scale=(0.99, 1.0, 1.02),
                    hips=(0.018, 0.0, 0.0),
                    spine=(-0.008, 0.0, 0.0),
                    chest=(-0.021, 0.0, 0.0),
                    neck=(-0.157, 0.009, 0.104),
                    head=(-0.234, 0.019, 0.156),
                    ear_L_1=(0.0, 0.046, 0.0),
                    ear_L_2=(0.0, 0.051, 0.0),
                    ear_R_1=(0.0, -0.039, 0.0),
                    ear_R_2=(0.0, -0.043, 0.0),
                    arm_L_1=(-0.20, 0.12, 0.45),
                    arm_L_2=(-0.35, 0.0, 0.0),
                    hand_L=(0.055, 0.0, 0.0),
                    arm_R_1=(-0.20, -0.12, -0.45),
                    arm_R_2=(-0.35, 0.0, 0.0),
                    hand_R=(0.055, 0.0, 0.0),
                    leg_L_1=(0.088, 0.0, 0.0),
                    leg_L_2=(-0.055, 0.0, 0.0),
                    foot_L=(-0.55, 0.0, 0.0),
                    leg_R_1=(0.088, 0.0, 0.0),
                    leg_R_2=(-0.055, 0.0, 0.0),
                    foot_R=(-0.55, 0.0, 0.0),
                    tail_1=(0.0, -0.039, 0.039),
                    tail_2=(0.0, -0.054, 0.062),
                    tail_3=(0.0, -0.061, 0.078),
                    antenna_1=(0.0, -0.219, 0.0),
                    antenna_2=(0.0, -0.233, 0.0),
                    antenna_3=(0.0, -0.143, 0.0),
                    scarf_1=(0.055, 0.0, 0.0),
                    scarf_2=(0.077, 0.0, 0.0),
                ),
            ),
            # Gran estiramiento en V con la cabeza ladeándose (bostezo).
            (
                1.95,
                p(
                    root_loc=(0.0, 0.0, 0.0),
                    root_scale=(0.975, 0.995, 1.04),
                    spine=(-0.085, 0.0, 0.015),
                    chest=(-0.085, 0.0, 0.0),
                    neck=(-0.13, 0.0, 0.0),
                    head=(-0.26, -0.04, 0.06),
                    ear_L_1=(0.0, -0.08, 0.0),
                    ear_L_2=(0.0, -0.12, 0.0),
                    ear_R_1=(0.0, 0.08, 0.0),
                    ear_R_2=(0.0, 0.12, 0.0),
                    arm_L_1=(-1.46, -0.13, 0.64),
                    arm_L_2=(-0.34, 0.0, 0.24),
                    arm_R_1=(-1.44, 0.12, -0.61),
                    arm_R_2=(-0.36, 0.0, -0.22),
                    tail_1=(0.0, 0.12, 0.06),
                    tail_2=(0.0, 0.18, 0.09),
                    tail_3=(0.0, 0.16, 0.11),
                    antenna_1=(0.0, 0.16, 0.03),
                    antenna_2=(0.0, 0.24, 0.05),
                    antenna_3=(0.0, 0.12, 0.03),
                    scarf_1=(0.07, 0.03, 0.0),
                    scarf_2=(0.11, 0.05, 0.0),
                ),
            ),
            # Asentamiento con rebote antes de volver al reposo.
            (
                2.35,
                merge(
                    idle_pose,
                    dict(
                        root_scale=(1.0, 1.0, 0.995),
                        spine=(0.01, 0.0, 0.0),
                        chest=(0.01, 0.0, 0.0),
                        neck=(0.01, 0.0, 0.0),
                        head=(0.02, 0.03, 0.02),
                        ear_L_1=(0.0, -0.10, 0.0),
                        ear_L_2=(0.0, -0.14, 0.0),
                        ear_R_1=(0.0, 0.10, 0.0),
                        ear_R_2=(0.0, 0.14, 0.0),
                        arm_L_1=(-0.10, 0.06, 0.20),
                        arm_L_2=(-0.04, 0.0, 0.0),
                        arm_R_1=(-0.10, -0.06, -0.20),
                        arm_R_2=(-0.04, 0.0, 0.0),
                        tail_1=(0.0, 0.03, 0.02),
                        tail_2=(0.0, 0.04, 0.03),
                        tail_3=(0.0, 0.03, 0.04),
                        antenna_1=(0.0, 0.0, 0.0),
                        antenna_2=(0.0, 0.0, 0.0),
                        antenna_3=(0.0, 0.0, 0.0),
                        scarf_1=(0.0, 0.0, 0.0),
                        scarf_2=(0.0, 0.0, 0.0),
                    ),
                ),
            ),
            (2.70, idle_pose),
        ],
    )
    return clips


# ---------------------------------------------------------------------------
# Fase 8 — corrección de penetración de suelo (auditoría 31 dic 2026)
# ---------------------------------------------------------------------------
# Clips que la QA de Fase 7 dejó con baseline heredado de penetración. La
# corrección es determinista: se eleva la raíz del clip (canal location de
# `root`) lo justo para que el mínimo del cuerpo y de los dedos quede a
# +0.5 mm del suelo, sin tocar el resto de la animación. Es un offset
# constante por clip, así que los bucles siguen cerrados y los saltos
# conservan su forma.
F8_GROUND_FIX_CLIPS = (
    "error_deflate",
    "greet_wave",
    "happy_bounce",
    "idle_bored",
    "idle_shift",
    "learn_eureka",
    "play_jump",
    "trot_loop",
)
F8_GROUND_MARGIN = 0.0005


def _f8_body_min_z(body, dg):
    import numpy as np

    ev = body.evaluated_get(dg)
    me = ev.to_mesh()
    n = len(me.vertices)
    arr = np.empty(n * 3, dtype=np.float32)
    me.vertices.foreach_get("co", arr)
    arr = arr.reshape(-1, 3)
    mw = np.array(ev.matrix_world)
    z = arr @ mw[2, :3] + mw[2, 3]
    value = float(z.min())
    ev.to_mesh_clear()
    return value


def _f8_action_fcurves(action):
    out = []
    if hasattr(action, "layers"):
        for layer in action.layers:
            for strip in layer.strips:
                if hasattr(strip, "channelbags"):
                    for bag in strip.channelbags:
                        out.extend(list(bag.fcurves))
    return out


def _f8_offset_quat_key(action, bone, frame, rx, ry, rz):
    """Aplica una rotación mundo extra a la clave cuaternión de un hueso."""
    dp = f'pose.bones["{bone}"].rotation_quaternion'
    curves = sorted(
        [fc for fc in _f8_action_fcurves(action) if fc.data_path == dp],
        key=lambda fc: fc.array_index,
    )
    if len(curves) != 4:
        raise RuntimeError(f"F8: {action.name}/{bone} sin 4 curvas de rotación")
    kps = []
    for fc in curves:
        kp = next((k for k in fc.keyframe_points if abs(k.co.x - frame) < 0.01), None)
        if kp is None:
            raise RuntimeError(f"F8: {action.name}/{bone} sin clave en frame {frame}")
        kps.append(kp)
    q = Quaternion(tuple(k.co.y for k in kps))
    q.normalize()
    qn = world_rot_to_local_quat(bone, rx, ry, rz) @ q
    qn.normalize()
    for idx, (fc, kp) in enumerate(zip(curves, kps)):
        kp.co.y = qn[idx]
        kp.handle_left.y = kp.co.y
        kp.handle_right.y = kp.co.y
        fc.update()


def f8_fix_arm_contact(rig):
    """Elimina el contacto/penetración manos-manos en idle_yawn.

    - idle_yawn frame 4: la mano izquierda roza la derecha al iniciar el
      bostezo; se abre 0.08 rad hacia fuera en la clave de 0.42 s (frame 13).
    (Fase 9: wake_stretch ya no hereda manos cruzadas: parte de la pose
    tumbada con las patitas delanteras apoyadas bajo la cabeza.)
    """
    yawn = bpy.data.actions.get("idle_yawn")
    if yawn is None:
        raise RuntimeError("F8: falta idle_yawn")
    _f8_offset_quat_key(yawn, "arm_L_1", 13, 0.0, -0.08, 0.0)
    print("F8 ARM CONTACT FIX: idle_yawn@13 L")


def f8_fix_ground_penetration(rig):
    """Eleva los clips con baseline de suelo hasta dejar el mínimo en +0.5 mm."""
    scene = bpy.context.scene
    body = bpy.data.objects[PREFIX + "Body"]
    ad = rig.animation_data
    for track in ad.nla_tracks:
        track.mute = True
    dg = bpy.context.evaluated_depsgraph_get()
    root = rig.pose.bones["root"]
    world_to_local = (
        rig.matrix_world.to_3x3() @ root.bone.matrix_local.to_3x3()
    ).inverted()
    report = {}
    for name in F8_GROUND_FIX_CLIPS:
        action = bpy.data.actions.get(name)
        if action is None:
            raise RuntimeError(f"F8: no existe la acción {name}")
        ad.action = action
        if hasattr(ad, "action_slot") and action.slots:
            ad.action_slot = action.slots[0]
        f0, f1 = map(int, action.frame_range)
        min_body = 1e9
        min_toe = 1e9
        for fr in range(f0, f1 + 1):
            scene.frame_set(fr)
            dg.update()
            min_body = min(min_body, _f8_body_min_z(body, dg))
            toe_l = float((rig.matrix_world @ rig.pose.bones["toe_L"].tail).z)
            toe_r = float((rig.matrix_world @ rig.pose.bones["toe_R"].tail).z)
            min_toe = min(min_toe, toe_l, toe_r)
        low = min(min_body, min_toe)
        lift = (-low + F8_GROUND_MARGIN) if low < -1e-4 else 0.0
        if lift > 0.0:
            delta = world_to_local @ Vector((0.0, 0.0, lift))
            root_curves = [
                fc
                for fc in action_fcurves(action)
                if fc.data_path == 'pose.bones["root"].location'
            ]
            if len(root_curves) != 3:
                raise RuntimeError(f"F8: {name} no tiene las 3 curvas de root.location")
            for fc in root_curves:
                d = float(delta[fc.array_index])
                if abs(d) < 1e-12:
                    continue
                for kp in fc.keyframe_points:
                    kp.co.y += d
                    kp.handle_left.y += d
                    kp.handle_right.y += d
                fc.update()
        report[name] = {
            "body_min_before": round(min_body, 5),
            "toe_min_before": round(min_toe, 5),
            "lift": round(lift, 5),
        }
    ad.action = None
    apply_pose(rig, {})
    scene.frame_set(0)
    print("F8 GROUND FIX:", report)
    return report


def build_animations(rig, clips):
    recalc_rest(rig)
    # quitar NLA previas y acciones viejas
    if rig.animation_data is not None:
        rig.animation_data_clear()
    rig.animation_data_create()
    for name, entry in clips.items():
        if name == "sleep_pose":
            continue
        opts, keys = entry
        create_clip(rig, name, keys, FPS, loop=opts.get("loop", False))

    # Todas las acciones -> NLA track propia (una pista por clip)
    ad = rig.animation_data
    for track in list(ad.nla_tracks):
        ad.nla_tracks.remove(track)
    exported = []
    for action in sorted(bpy.data.actions, key=lambda a: a.name):
        if not action.name in clips:
            continue
        track = ad.nla_tracks.new()
        track.name = action.name
        start = 0
        strip = track.strips.new(action.name, start, action)
        strip.name = action.name
        if action.slots:
            strip.action_slot = action.slots[0]
        strip.action_frame_start = action.curve_frame_range[0]
        strip.action_frame_end = action.curve_frame_range[1]
        strip.frame_start = start
        strip.frame_end = start + (
            action.curve_frame_range[1] - action.curve_frame_range[0]
        )
        track.mute = True  # se exporta por pista; no debe apilarse en viewport
        exported.append(action.name)
    ad.action = None
    apply_pose(rig, {})
    print("ACTIONS:", len(exported), exported)
    return exported


# ---------------------------------------------------------------------------
# Fase 6 — fusión de mallas solo para exportar (mismo material y morphs)
# ---------------------------------------------------------------------------
F6_MERGE_GROUPS = [
    (("PipV4_Brow_L", "PipV4_Brow_R"), "PipV4_F6_Brows"),
    (("PipV4_Eye_L", "PipV4_Eye_R"), "PipV4_F6_Eyes"),
    (("PipV4_GlintMain_L", "PipV4_GlintMain_R"), "PipV4_F6_GlintMain"),
    (("PipV4_GlintSmall_L", "PipV4_GlintSmall_R"), "PipV4_F6_GlintSmall"),
    (("PipV4_UpperLid_L", "PipV4_UpperLid_R"), "PipV4_F6_UpperLids"),
    (("PipV4_UpperLidFold_L", "PipV4_UpperLidFold_R"), "PipV4_F6_UpperLidFolds"),
    (("PipV4_LowerLid_L", "PipV4_LowerLid_R"), "PipV4_F6_LowerLids"),
    (("PipV4_Ear_L", "PipV4_Ear_R"), "PipV4_F6_Ears"),
    (
        (
            "PipV4_CrownTuft0",
            "PipV4_CrownTuft1",
            "PipV4_CrownTuft2",
            "PipV4_CrownTuft3",
        ),
        "PipV4_F6_CrownTufts",
    ),
    (
        ("PipV4_ScarfEnd", "PipV4_ScarfLoopLow", "PipV4_ScarfLoopUp"),
        "PipV4_F6_ScarfKnit",
    ),
]


def f6_prepare_export_meshes():
    """Duplica y une grupos compatibles solo en memoria para exportar.
    El .blend guardado conserva las mallas originales (editables)."""
    story = {ob.name: ob for ob in story_meshes()}
    merged_list = []
    temp_objs = []
    exclude = set()
    for names, new_name in F6_MERGE_GROUPS:
        objs = [story[n] for n in names if n in story]
        if len(objs) < 2:
            continue
        key_sets = [
            tuple(k.name for k in o.data.shape_keys.key_blocks[1:])
            if o.data.shape_keys
            else ()
            for o in objs
        ]
        mats = [tuple(m.name if m else "" for m in o.data.materials) for o in objs]
        if len(set(key_sets)) != 1 or len(set(mats)) != 1:
            print("F6 MERGE SKIP (incompatible):", names, set(key_sets), set(mats))
            continue
        copies = []
        for o in objs:
            c = o.copy()
            c.data = o.data.copy()
            c.name = "F6TMP_" + o.name
            bpy.context.scene.collection.objects.link(c)
            copies.append(c)
            temp_objs.append(c)
        bpy.ops.object.select_all(action="DESELECT")
        for c in copies:
            c.select_set(True)
        bpy.context.view_layer.objects.active = copies[0]
        bpy.ops.object.join()
        merged = copies[0]
        merged.name = new_name
        merged.data.name = new_name + "_Mesh"
        merged_list.append(merged)
        exclude.update(names)
        print("F6 MERGED:", new_name, "<-", names)
    export_meshes = merged_list + [
        ob for ob in story_meshes() if ob.name not in exclude and ob not in merged_list
    ]
    return export_meshes, temp_objs


def f6_cleanup_export_meshes(temp_objs, export_meshes):
    seen = set()
    for ob in list(temp_objs) + list(export_meshes):
        try:
            name = ob.name
        except Exception:
            continue
        if name in seen or name not in bpy.data.objects:
            continue
        if not (name.startswith("F6TMP_") or name.startswith("PipV4_F6_")):
            continue
        seen.add(name)
        try:
            data = ob.data
            bpy.data.objects.remove(ob, do_unlink=True)
            if data is not None and data.users == 0:
                bpy.data.meshes.remove(data)
        except Exception:
            pass


def export_glb(path=OUT_GLB):
    scene = bpy.context.scene
    rig = bpy.data.objects["PipV4_Rig"]
    apply_pose(rig, {})
    if rig.animation_data is not None:
        rig.animation_data.action = None
    # seleccionar criatura + armature (sin estudio). Fase 6: los grupos de
    # mallas compatibles se fusionan en copias temporales solo para exportar.
    export_meshes, temp_objs = f6_prepare_export_meshes()
    bpy.ops.object.select_all(action="DESELECT")
    for ob in export_meshes:
        ob.select_set(True)
    rig.select_set(True)
    bpy.context.view_layer.objects.active = rig
    opts = dict(
        filepath=path,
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
    try:
        bpy.ops.export_scene.gltf(**opts)
    finally:
        f6_cleanup_export_meshes(temp_objs, export_meshes)
    add_portable_facial_clips(path)
    print("GLB CHARACTER:", path, os.path.getsize(path), "bytes")
    return path


def save_blend(path=OUT_BLEND):
    bpy.context.scene.frame_set(0)
    bpy.ops.wm.save_as_mainfile(filepath=path)
    print("Saved blend:", path)
    return path


def render_verification(rig=None):
    """Renders de verificación (poses de clips + expresiones) en renders/v4_anim."""
    rig = rig or bpy.data.objects["PipV4_Rig"]
    os.makedirs(RENDERS, exist_ok=True)
    scene = bpy.context.scene
    cam = scene.camera
    rigmod.setup_render(scene, res=720)
    scene.render.image_settings.color_mode = "RGBA"
    # mantener todas las pistas NLA mudas durante la revisión por acción activa
    for tr in rig.animation_data.nla_tracks:
        tr.mute = True

    def shot(name, view, face=None, clip=None, frame=0):
        rigmod.set_pose(face or {})
        if clip:
            action = bpy.data.actions[clip]
            rig.animation_data.action = action
            if action.slots:
                rig.animation_data.action_slot = action.slots[0]
            scene.frame_set(frame)
            bpy.context.view_layer.update()
        else:
            rig.animation_data.action = None
            scene.frame_set(0)
            apply_pose(rig, {})
            bpy.context.view_layer.update()
        loc, target, lens = rigmod.VIEWS[view]
        cam.location = loc
        cam.data.lens = lens
        rigmod.point_at(cam, target)
        path = os.path.join(RENDERS, name + ".png")
        scene.render.filepath = path
        bpy.ops.render.render(write_still=True)
        print("RENDER", path, flush=True)
        return path

    happy_face = {"open_happy": 0.85, "smile": 0.5, "joy": 0.85, "cheek": 0}
    shot("char_rest_front", "front")
    shot("char_rest_3q", "three_quarter")
    shot("char_happy_face", "face", face=happy_face)
    shot("char_yawn_face", "face", face={"yawn": 0.85, "half": 0.35, "brow_up": 0.2})
    shot(
        "clip_greet_wave", "three_quarter", face=happy_face, clip="greet_wave", frame=20
    )
    shot(
        "clip_greet_wave_b",
        "three_quarter",
        face=happy_face,
        clip="greet_wave",
        frame=30,
    )
    shot(
        "clip_think_paw",
        "three_quarter",
        face={"half": 0.35, "wavy": 0.5, "gaze_up": 0.5, "gaze_left": 0.25},
        clip="think_paw",
        frame=0,
    )
    shot(
        "clip_learn_jump",
        "three_quarter",
        face={"lid_raise": 0.7, "brow_up": 0.9, "open_happy": 0.6, "joy": 0.5},
        clip="learn_eureka",
        frame=19,
    )
    shot("clip_play_jump", "three_quarter", face=happy_face, clip="play_jump", frame=22)
    shot(
        "clip_sleep",
        "three_quarter",
        face={"sleepy": 0.95, "gaze_down": 0.2},
        clip="sleep_loop",
        frame=0,
    )
    shot(
        "clip_eat",
        "three_quarter",
        face={"open_happy": 0.35, "smile": 0.4, "joy": 0.4},
        clip="eat_chew",
        frame=12,
    )
    shot(
        "clip_affection",
        "three_quarter",
        face={"joy": 0.9, "smile": 0.6, "open_happy": 0.3},
        clip="affection_nuzzle",
        frame=21,
    )
    shot(
        "clip_idle_look",
        "three_quarter",
        face={"smile": 0.25},
        clip="idle_look",
        frame=30,
    )
    shot(
        "clip_confused",
        "three_quarter",
        face={"half": 0.45, "wavy": 0.85, "brow_inner_up": 0.7, "o": 0.3},
        clip="confused_hmm",
        frame=14,
    )
    shot(
        "clip_error",
        "three_quarter",
        face={"sad": 0.7, "frown": 0.8, "tiny": 0.3, "gaze_down": 0.25},
        clip="error_deflate",
        frame=60,
    )
    # restaurar
    rig.animation_data.action = None
    apply_pose(rig, {})
    rigmod.set_pose({})
    scene.frame_set(0)
    cam.location, cam.data.lens = (
        rigmod.VIEWS["three_quarter"][0],
        rigmod.VIEWS["three_quarter"][2],
    )
    rigmod.point_at(cam, rigmod.VIEWS["three_quarter"][1])


# ---------------------------------------------------------------------------
# Fase 4 — rig de control IK/FK (solo autoría en Blender; no se exporta al GLB)
# ---------------------------------------------------------------------------
CONTROL_BONE_DEFS = [
    # nombre, head, tail, padre
    ("CTRL_root", (0.0, 0.0, 0.0), (0.0, 0.0, 0.18), None),
    ("IK_foot_L", (0.21, -0.20, 0.045), (0.21, -0.32, 0.035), "CTRL_root"),
    ("IK_foot_R", (-0.21, -0.20, 0.045), (-0.21, -0.32, 0.035), "CTRL_root"),
    ("POLE_knee_L", (0.21, -0.55, 0.20), (0.21, -0.55, 0.30), "CTRL_root"),
    ("POLE_knee_R", (-0.21, -0.55, 0.20), (-0.21, -0.55, 0.30), "CTRL_root"),
    ("IK_hand_L", (0.115, -0.17, 0.04), (0.115, -0.27, 0.03), "CTRL_root"),
    ("IK_hand_R", (-0.115, -0.17, 0.04), (-0.115, -0.27, 0.03), "CTRL_root"),
    ("POLE_elbow_L", (0.30, 0.30, 0.30), (0.30, 0.30, 0.40), "CTRL_root"),
    ("POLE_elbow_R", (-0.30, 0.30, 0.30), (-0.30, 0.30, 0.40), "CTRL_root"),
]
CONTROL_PROPS = ("ik_leg_L", "ik_leg_R", "ik_arm_L", "ik_arm_R", "ctrl_root")


def _f4_driver(owner_path_owner, prop_name, ctrl_rig, target_attr="influence"):
    """Añade un driver simple: influencia = ctrl_rig["prop"]."""
    fc = owner_path_owner.driver_add(target_attr)
    drv = fc.driver
    drv.type = "SCRIPTED"
    drv.expression = "var"
    var = drv.variables.new()
    var.name = "var"
    var.type = "SINGLE_PROP"
    tgt = var.targets[0]
    tgt.id = ctrl_rig
    tgt.data_path = '["%s"]' % prop_name
    return fc


def build_control_rig(rig):
    """Crea PipV4_ControlRig (no exportado) con IK de pies/manos, polos y
    conmutadores IK/FK por propiedad. En modo FK (por defecto 0) los huesos
    de deformación siguen funcionando con sus acciones existentes."""
    old_obj = bpy.data.objects.get("PipV4_ControlRig")
    if old_obj is not None:
        old_arm = old_obj.data
        bpy.data.objects.remove(old_obj, do_unlink=True)
        if old_arm.users == 0:
            bpy.data.armatures.remove(old_arm)
    # limpiar constraints F4 previas del rig de deformación
    for pb in rig.pose.bones:
        for con in list(pb.constraints):
            if con.name.startswith("F4_"):
                pb.constraints.remove(con)

    col = bpy.data.collections.get("05_CONTROLS")
    if col is None:
        col = bpy.data.collections.new("05_CONTROLS")
        bpy.context.scene.collection.children.link(col)
    arm = bpy.data.armatures.new("PipV4_ControlRig_Arm")
    ctrl = bpy.data.objects.new("PipV4_ControlRig", arm)
    col.objects.link(ctrl)
    ctrl.show_in_front = True
    ctrl.display_type = "WIRE"
    arm.display_type = "STICK"

    prev_active = bpy.context.view_layer.objects.active
    bpy.context.view_layer.objects.active = ctrl
    ctrl.select_set(True)
    bpy.ops.object.mode_set(mode="EDIT")
    created = {}
    for name, head, tail, parent in CONTROL_BONE_DEFS:
        eb = arm.edit_bones.new(name)
        eb.head = Vector(head)
        eb.tail = Vector(tail)
        eb.roll = 0.0
        eb.use_deform = False
        if parent:
            eb.parent = created[parent]
            eb.use_connect = False
        created[name] = eb
    bpy.ops.object.mode_set(mode="OBJECT")
    ctrl.select_set(False)
    if prev_active is not None:
        bpy.context.view_layer.objects.active = prev_active

    for prop in CONTROL_PROPS:
        ctrl[prop] = 0.0
        try:
            ctrl.id_properties_ui(prop).update(
                min=0.0,
                max=1.0,
                soft_min=0.0,
                soft_max=1.0,
                description="Fase 4: 0 = FK (acciones), 1 = IK con este control",
            )
        except Exception:
            pass

    def add_ik(pb_name, target_bone, pole_bone, prop, pole_angle):
        pb = rig.pose.bones[pb_name]
        con = pb.constraints.new("IK")
        con.name = "F4_IK_" + pb_name
        con.target = ctrl
        con.subtarget = target_bone
        con.chain_count = 2
        con.use_stretch = False
        con.pole_target = ctrl
        con.pole_subtarget = pole_bone
        con.pole_angle = pole_angle
        con.influence = 0.0
        _f4_driver(con, prop, ctrl)

    def add_copy_rot(pb_name, target_bone, prop):
        pb = rig.pose.bones[pb_name]
        con = pb.constraints.new("COPY_ROTATION")
        con.name = "F4_ROT_" + pb_name
        con.target = ctrl
        con.subtarget = target_bone
        con.owner_space = "WORLD"
        con.target_space = "WORLD"
        con.influence = 0.0
        _f4_driver(con, prop, ctrl)

    add_ik("leg_L_2", "IK_foot_L", "POLE_knee_L", "ik_leg_L", math.radians(-30.0))
    add_ik("leg_R_2", "IK_foot_R", "POLE_knee_R", "ik_leg_R", math.radians(-30.0))
    add_copy_rot("foot_L", "IK_foot_L", "ik_leg_L")
    add_copy_rot("foot_R", "IK_foot_R", "ik_leg_R")
    add_ik("arm_L_2", "IK_hand_L", "POLE_elbow_L", "ik_arm_L", math.radians(60.0))
    add_ik("arm_R_2", "IK_hand_R", "POLE_elbow_R", "ik_arm_R", math.radians(60.0))
    add_copy_rot("hand_L", "IK_hand_L", "ik_arm_L")
    add_copy_rot("hand_R", "IK_hand_R", "ik_arm_R")

    pb = rig.pose.bones["root"]
    con = pb.constraints.new("COPY_TRANSFORMS")
    con.name = "F4_CTRL_root"
    con.target = ctrl
    con.subtarget = "CTRL_root"
    con.target_space = "WORLD"
    con.owner_space = "WORLD"
    con.influence = 0.0
    _f4_driver(con, "ctrl_root", ctrl)
    print("CONTROL RIG: PipV4_ControlRig (IK/FK en .blend, no exportado)")
    return ctrl


# ---------------------------------------------------------------------------
# Fase 6 — optimización de geometría (decimación base idempotente)
# ---------------------------------------------------------------------------
F6_DECIMATE_RATIOS = {
    "PipV4_Body": 0.50,
    "PipV4_Head": 0.47,
    "PipV4_Ear_L": 0.58,
    "PipV4_Ear_R": 0.58,
    "PipV4_Eye_L": 0.14,
    "PipV4_Eye_R": 0.14,
    "PipV4_FrontLeg_L": 0.50,
    "PipV4_FrontLeg_R": 0.50,
    "PipV4_Antenna": 0.32,
    "PipV4_Tail": 0.42,
    "PipV4_ScarfEnd": 0.40,
    "PipV4_ScarfLoopLow": 0.38,
    "PipV4_ScarfLoopUp": 0.38,
    "PipV4_ScarfFringe": 0.42,
    "PipV4_Brow_L": 0.55,
    "PipV4_Brow_R": 0.55,
    "PipV4_CrownTuft0": 0.42,
    "PipV4_CrownTuft1": 0.42,
    "PipV4_CrownTuft2": 0.42,
    "PipV4_CrownTuft3": 0.42,
    "PipV4_GlintMain_L": 0.32,
    "PipV4_GlintMain_R": 0.32,
    "PipV4_GlintSmall_L": 0.32,
    "PipV4_GlintSmall_R": 0.32,
    "PipV4_LowerLid_L": 0.52,
    "PipV4_LowerLid_R": 0.52,
    "PipV4_LowerLip": 0.54,
    "PipV4_Mouth": 0.52,
    "PipV4_Nose": 0.46,
    "PipV4_Orb": 0.42,
    "PipV4_Tongue": 0.52,
    "PipV4_UpperLid_L": 0.42,
    "PipV4_UpperLid_R": 0.42,
    "PipV4_UpperLidFold_L": 0.42,
    "PipV4_UpperLidFold_R": 0.42,
}


def decimate_base_meshes():
    """Decima la geometría base antes de reconstruir morphs, rig y pesos.
    Idempotente por flag en los datos de malla (no vuelve a decimar)."""
    for ob in story_meshes():
        if ob.data.get("f6_decimated"):
            continue
        ratio = F6_DECIMATE_RATIOS.get(ob.name)
        if ratio is None or ratio >= 1.0:
            continue
        if ob.data.shape_keys is not None:
            ob.shape_key_clear()
        if ob.data.users > 1:
            ob.data = ob.data.copy()
        for mod in list(ob.modifiers):
            if mod.type == "ARMATURE":
                ob.modifiers.remove(mod)
        mod = ob.modifiers.new("F6_Decimate", "DECIMATE")
        mod.decimate_type = "COLLAPSE"
        mod.ratio = ratio
        mod.use_collapse_triangulate = True
        bpy.ops.object.select_all(action="DESELECT")
        ob.select_set(True)
        bpy.context.view_layer.objects.active = ob
        bpy.ops.object.modifier_apply(modifier=mod.name)
        ob.data["f6_decimated"] = True
        ob.data["f6_decimate_ratio"] = float(ratio)
        ob.select_set(False)
    total = 0
    for ob in story_meshes():
        ob.data.calc_loop_triangles()
        total += len(ob.data.loop_triangles)
    print("F6 DECIMATED TOTAL TRIS:", total)


def build(save=True, export=True):
    bpy.context.scene.render.fps = FPS
    bpy.context.scene.render.fps_base = 1.0
    decimate_base_meshes()
    rigmod.apply_rig()  # rehace los 18 morphs base (idempotente)
    build_extra_morphs()
    build_fase3_morphs()
    rig = create_armature()
    bind_meshes(rig)
    clips = define_clips(rig)
    clips = define_fase2_upgrades(clips)
    build_animations(rig, clips)
    f8_fix_ground_penetration(rig)
    f8_fix_arm_contact(rig)
    build_control_rig(rig)
    if save:
        save_blend()
    if export:
        export_glb()
    print("=== PIP V4 CHARACTER READY ===")


if __name__ == "__main__":
    build()
