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
    # Patas traseras bípedas (S4e): muslo + caña + pie/tobillo.
    ("leg_L_1", (0.20, 0.05, 0.18), (0.21, -0.09, 0.11), "hips", False),
    ("leg_L_2", (0.21, -0.09, 0.11), (0.21, -0.20, 0.045), "leg_L_1", True),
    ("foot_L", (0.21, -0.20, 0.045), (0.21, -0.32, 0.035), "leg_L_2", True),
    ("toe_L", (0.21, -0.32, 0.035), (0.21, -0.365, 0.025), "foot_L", True),
    ("leg_R_1", (-0.20, 0.05, 0.18), (-0.21, -0.09, 0.11), "hips", False),
    ("leg_R_2", (-0.21, -0.09, 0.11), (-0.21, -0.20, 0.045), "leg_R_1", True),
    ("foot_R", (-0.21, -0.20, 0.045), (-0.21, -0.32, 0.035), "leg_R_2", True),
    ("toe_R", (-0.21, -0.32, 0.035), (-0.21, -0.365, 0.025), "foot_R", True),
]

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


def chain_weights(ob, rig, bones, power=2.5, base_bone=None, base_fn=None):
    segs = bone_segments(rig)
    out = []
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
        out.append(wmap)
    assign_weights(ob, out)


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
    """Torso por altura + cadena trasera de 3 huesos (muslo/caña/pie) en los
    bloques laterales bajos de Body. El pie queda separado de la caña para
    que la planta pueda quedarse plana y apoyada con IK."""
    bdefs = {name: (Vector(h), Vector(t)) for name, h, t, _p, _c in BONE_DEFS}
    out = []
    for v in ob.data.vertices:
        p = v.co
        z = p.z
        hips = 1.0 - smoothstep(0.22, 0.36, z)
        chest = smoothstep(0.38, 0.50, z)
        spine = max(0.0, 1.0 - hips - chest)
        base = {"hips": hips, "spine": spine, "chest": chest}
        side = smoothstep(0.10, 0.17, abs(p.x)) * (1.0 - smoothstep(0.21, 0.31, z))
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
            out.append(wmap)
        else:
            out.append(base)
    assign_weights(ob, out)


def head_base_weights(ob):
    """Cabeza rígida al hueso head salvo el borde inferior (oculto en la
    bufanda), que comparte un poco con neck para que el giro no parezca que
    el cráneo rota sobre un eje metido en la cara."""
    out = []
    for v in ob.data.vertices:
        z = v.co.z
        w_neck = (1.0 - smoothstep(0.49, 0.60, z)) * 0.55
        out.append({"head": 1.0 - w_neck, "neck": w_neck})
    assign_weights(ob, out)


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

    # Bufanda: vueltas al cuello/pecho, extremo y flecos a cadena
    for suffix in ("ScarfLoopLow", "ScarfLoopUp"):
        ob = by_name[PREFIX + suffix]
        assign_weights(ob, [{"chest": 0.72, "neck": 0.28} for _ in ob.data.vertices])
    chain_weights(
        by_name[PREFIX + "ScarfEnd"], rig, ["scarf_1", "scarf_2", "scarf_3"], power=2.4
    )
    chain_weights(
        by_name[PREFIX + "ScarfFringe"],
        rig,
        ["scarf_1", "scarf_2", "scarf_3"],
        power=2.4,
    )

    # Orejas: base anclada a la cabeza para que no se despegue
    for tag in ("L", "R"):
        ear = by_name[PREFIX + "Ear_" + tag]
        chain_weights(
            ear,
            rig,
            ["ear_%s_1" % tag, "ear_%s_2" % tag],
            power=2.6,
            base_bone="head",
            base_fn=lambda p: 1.0 - smoothstep(0.20, 0.31, abs(p.x)),
        )

    # Cola: raíz anclada a hips (oculta dentro de la grupa)
    tail_root = Vector((-0.035, 0.11, 0.19))
    chain_weights(
        by_name[PREFIX + "Tail"],
        rig,
        ["tail_1", "tail_2", "tail_3"],
        power=2.4,
        base_bone="hips",
        base_fn=lambda p: 1.0 - smoothstep(0.04, 0.14, (p - tail_root).length),
    )

    # Antena: base anclada a head
    ant_base = Vector((-0.005, 0.01, 0.985))
    chain_weights(
        by_name[PREFIX + "Antenna"],
        rig,
        ["antenna_1", "antenna_2", "antenna_3"],
        power=2.4,
        base_bone="head",
        base_fn=lambda p: 1.0 - smoothstep(0.02, 0.09, (p - ant_base).length),
    )

    # Brazos (hombro-codo-mano) para que la pata delantera tenga muñeca
    for tag in ("L", "R"):
        leg = by_name[PREFIX + "FrontLeg_" + tag]
        chain_weights(
            leg,
            rig,
            ["arm_%s_1" % tag, "arm_%s_2" % tag, "hand_%s" % tag],
            power=2.4,
            base_bone="chest",
            base_fn=lambda p: smoothstep(0.47, 0.57, p.z) * 0.65,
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
    for i, (lo, hi) in enumerate(HEAD_CHAIN_LIMITS):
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
    sleep_pose = p(
        root_loc=(0.0, 0.0, -0.012),
        root_scale=(1.02, 1.02, 0.97),
        hips=(0.04, 0.0, 0.0),
        spine=(0.06, 0.0, 0.0),
        chest=(0.05, 0.0, 0.0),
        neck=(0.10, 0.0, 0.0),
        head=(0.20, 0.06, 0.06),
        ear_L_1=(0.0, -0.12, 0.0),
        ear_L_2=(0.0, -0.22, 0.0),
        ear_R_1=(0.0, 0.12, 0.0),
        ear_R_2=(0.0, 0.22, 0.0),
        arm_L_1=(0.08, 0.04, 0.0),
        arm_L_2=(-0.10, 0.0, 0.0),
        arm_R_1=(0.08, -0.04, 0.0),
        arm_R_2=(-0.10, 0.0, 0.0),
        tail_1=(0.0, -0.05, 0.0),
        tail_2=(0.0, -0.10, 0.0),
        tail_3=(0.0, -0.12, 0.0),
        antenna_1=(0.0, 0.10, 0.0),
        antenna_2=(0.0, 0.16, 0.0),
        antenna_3=(0.0, 0.12, 0.0),
        scarf_1=(0.02, 0.0, 0.0),
        scarf_2=(0.03, 0.0, 0.0),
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
                    arm_L_1=(-2.2, 0.92, 0.05),
                    arm_L_2=(-0.25, 0.0, 0.0),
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
                    arm_L_1=(-2.2, 0.72, 0.25),
                    arm_L_2=(-0.24, 0.0, 0.20),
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
                    arm_L_1=(-2.2, 0.94, -0.22),
                    arm_L_2=(-0.25, 0.0, -0.20),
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
                    arm_L_1=(-2.0, 0.78, 0.14),
                    arm_L_2=(-0.22, 0.0, 0.10),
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
                    arm_L_1=(-0.30, 0.10, 0.0),
                    arm_L_2=(-0.10, 0.0, 0.0),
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

    # 15. sleep_enter / sleep_loop / wake_stretch
    clips["sleep_enter"] = (
        dict(loop=False, hold=True),
        [
            (0.0, idle_pose),
            (
                0.6,
                p(
                    root_loc=(0.0, 0.0, -0.005),
                    root_scale=(1.005, 1.005, 0.995),
                    hips=(0.02, 0.0, 0.0),
                    spine=(0.03, 0.0, 0.0),
                    chest=(0.025, 0.0, 0.0),
                    neck=(0.05, 0.0, 0.0),
                    head=(0.12, 0.03, 0.03),
                    ear_L_1=(0.0, -0.02, 0.0),
                    ear_L_2=(0.0, -0.02, 0.0),
                    ear_R_1=(0.0, 0.02, 0.0),
                    ear_R_2=(0.0, 0.02, 0.0),
                    arm_L_1=(0.05, 0.02, 0.0),
                    arm_R_1=(0.05, -0.02, 0.0),
                    tail_1=(0.0, -0.02, 0.0),
                    tail_2=(0.0, -0.04, 0.0),
                    tail_3=(0.0, -0.04, 0.0),
                    antenna_1=(0.0, 0.04, 0.0),
                    antenna_2=(0.0, 0.06, 0.0),
                    scarf_1=(0.01, 0.0, 0.0),
                    scarf_2=(0.015, 0.0, 0.0),
                ),
            ),
            (
                1.35,
                merge(
                    sleep_pose,
                    dict(
                        head=(0.26, 0.06, 0.06),
                        neck=(0.13, 0.0, 0.0),
                    ),
                ),
            ),
            (2.4, sleep_pose),
        ],
    )

    def sleep_breath(dz, head_extra, chest_extra):
        return merge(
            sleep_pose,
            dict(
                root_loc=(0.0, 0.0, -0.012 + dz),
                root_scale=(1.02, 1.02, 0.97 + dz * 2.2),
                spine=(0.06 + chest_extra, 0.0, 0.0),
                chest=(0.05 + chest_extra * 1.2, 0.0, 0.0),
                head=(0.20 + head_extra, 0.06, 0.06),
                antenna_1=(0.0, 0.10 - head_extra * 0.5, 0.0),
                antenna_2=(0.0, 0.16 - head_extra * 0.8, 0.0),
            ),
        )

    clips["sleep_loop"] = (
        dict(loop=True, hold=True),
        [
            (0.0, sleep_pose),
            (1.3, sleep_breath(0.006, -0.015, 0.012)),
            (2.6, sleep_pose),
            (3.9, sleep_breath(0.005, 0.012, -0.006)),
            (5.2, sleep_pose),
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


def export_glb(path=OUT_GLB):
    scene = bpy.context.scene
    rig = bpy.data.objects["PipV4_Rig"]
    apply_pose(rig, {})
    if rig.animation_data is not None:
        rig.animation_data.action = None
    # seleccionar criatura + armature (sin estudio)
    creature = story_meshes()
    bpy.ops.object.select_all(action="DESELECT")
    for ob in creature:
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
    bpy.ops.export_scene.gltf(**opts)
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


def build(save=True, export=True):
    bpy.context.scene.render.fps = FPS
    bpy.context.scene.render.fps_base = 1.0
    rigmod.apply_rig()  # rehace los 18 morphs base (idempotente)
    build_extra_morphs()
    rig = create_armature()
    bind_meshes(rig)
    clips = define_clips(rig)
    build_animations(rig, clips)
    if save:
        save_blend()
    if export:
        export_glb()
    print("=== PIP V4 CHARACTER READY ===")


if __name__ == "__main__":
    build()
