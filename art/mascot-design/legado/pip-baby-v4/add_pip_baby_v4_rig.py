#!/usr/bin/env python3
"""Rig facial de Pip V4: añade los shape keys canónicos a la escena Pip_V4.

No reescribe la geometría en reposo: cada morph es una shape key calculada
sobre los vértices originales (Basis). Se ejecuta en el Blender vivo vía MCP:

    exec(compile(open(path).read(), path, "exec"),
         {"__name__": "__main__", "__file__": path})

o desde línea de comandos sobre el .blend de trabajo:
    blender -b pip_baby_v4.blend --python add_pip_baby_v4_rig.py

Salidas (sin sobrescribir V4 original):
  - `pip_baby_v4_rig.blend`
  - `pip_baby_v4_rig.glb`
  - `renders/v4_rig/*.png` (pruebas de expresión)

Morphs implementados (vocabulario canónico de docs/architecture/pet-gestures.md):
  párpados: blink, half, sleepy, sad, lid_raise
  cejas:    brow_up, brow_inner_up, brow_down
  boca:     smile, open_happy, o, frown, wavy, tiny
  mirada:   gaze_left, gaze_right, gaze_up, gaze_down

Técnica (sin geometría nueva):
  - `blink`: el globo y los brillos se aplastan en Z y se retiran un poco;
    la línea de pestaña (UpperLid) rota ~96° alrededor del eje X del ojo y
    el pliegue de piel (UpperLidFold) ~74°, de modo que la pestaña queda como
    línea curva cerrada y el pliegue por encima, tapando el ojo. El párpado
    inferior sube a acompañar.
  - `half`/`sleepy`/`sad`: misma lógica con ángulos y aplastado parciales.
  - `lid_raise`: abre más el ojo (pestaña/pliegue rotan hacia atrás, globo
    se estira en Z).
  - Cejas: desplazamientos suaves en Z (y leve Y) ponderados hacia el extremo
    interno para `brow_inner_up`/`brow_down`.
  - Boca: transformaciones de la boca + labio inferior + lengua con anclaje
    en el borde superior (z=0.684) para no despegarse de la nariz: ensanchar
    (`smile`), abrir hacia abajo (`open_happy`), estrechar/redondear (`o`),
    aplanar y bajar comisuras (`frown`), onda vertical (`wavy`) y encoger
    (`tiny`). La lengua se encoge/retira cuando la boca se cierra o redondea.
  - Mirada: rotación del globo y sus brillos alrededor del centro del ojo
    (±13° horizontal, ±10° vertical); los párpados no se mueven.
"""

import math
import os
import sys

import bpy
from mathutils import Matrix, Vector

HERE = (
    os.path.dirname(os.path.abspath(__file__))
    if "__file__" in globals()
    and os.path.isdir(os.path.dirname(os.path.abspath(__file__)))
    else "/home/mejudev/Escritorio/Proyectos/la-mascota-del-mundo/art/mascot-design/pip-baby-v4"
)
RENDERS = os.path.join(HERE, "renders", "v4_rig")
RIG_BLEND = os.path.join(HERE, "pip_baby_v4_rig.blend")
RIG_GLB = os.path.join(HERE, "pip_baby_v4_rig.glb")
PREFIX = "PipV4_"
SCENE_NAME = "Pip_V4"

# Datos del build de V4 (build_eye): centro del globo por lado y radios.
EYE_CENTER = {
    "L": Vector((0.140, -0.152, 0.792)),
    "R": Vector((-0.140, -0.152, 0.792)),
}
EYE_RADII = Vector((0.095, 0.091, 0.105))

# Parámetros de cada morph de párpado.
# eye_sz: factor de aplastado en Z del globo/brillos; eye_ty: desplazamiento +Y
# (hacia atrás); glint_own: tamaño propio de los brillos; lash/fold: giro en
# radianes alrededor del eje X del ojo; lower_dz/dy: desplazamiento del
# párpado inferior.
LID_PARAMS = {
    "blink": dict(
        eye_sz=0.035,
        eye_ty=0.012,
        glint_own=0.02,
        lash=math.radians(96.0),
        fold=math.radians(74.0),
        lower_dz=0.012,
        lower_dy=-0.004,
    ),
    "half": dict(
        eye_sz=0.56,
        eye_ty=0.004,
        glint_own=1.0,
        lash=math.radians(38.0),
        fold=math.radians(30.0),
        lower_dz=0.004,
        lower_dy=0.0,
    ),
    "sleepy": dict(
        eye_sz=0.42,
        eye_ty=0.006,
        glint_own=0.65,
        lash=math.radians(55.0),
        fold=math.radians(43.0),
        lower_dz=0.008,
        lower_dy=-0.002,
    ),
    "sad": dict(
        eye_sz=0.72,
        eye_ty=0.002,
        glint_own=0.9,
        lash=math.radians(24.0),
        fold=math.radians(18.0),
        lower_dz=0.0,
        lower_dy=0.0,
    ),
    "lid_raise": dict(
        eye_sz=1.06,
        eye_ty=-0.001,
        glint_own=1.04,
        lash=math.radians(-10.0),
        fold=math.radians(-8.0),
        lower_dz=-0.004,
        lower_dy=0.0,
    ),
}

BROW_PARAMS = {
    # dz_base y dz_inner se suman ponderados por cercanía al extremo interno.
    "brow_up": dict(base=0.030, inner=0.006, dy=-0.004),
    "brow_inner_up": dict(base=0.0, inner=0.028, dy=-0.002),
    "brow_down": dict(base=-0.011, inner=-0.016, dy=0.002),
}

# Mirada: (ángulo eje X en radianes, ángulo eje Z en radianes) alrededor del
# centro del ojo. Eje Z positivo = hacia la izquierda del personaje (+X).
GAZE_PARAMS = {
    "gaze_left": (0.0, math.radians(13.0)),
    "gaze_right": (0.0, math.radians(-13.0)),
    "gaze_up": (math.radians(-10.0), 0.0),
    "gaze_down": (math.radians(10.0), 0.0),
}

# Boca: transformaciones relativas al borde superior de la boca.
#   sx/sz: escala horizontal/vertical anclada en MOUTH_TOP_Z
#   corner: subida (+)/bajada (−) de comisuras (z)
#   wave: amplitud de la onda vertical a lo largo de X
#   dy: desplazamiento en Y (negativo = hacia delante, -Y)
#   ts: escala propia de la lengua; ty: desplazamiento Y de la lengua (+ = atrás)
MOUTH_TOP_Z = 0.684
MOUTH_HALF_WIDTH = 0.077
TONGUE_CENTER = Vector((0.0, -0.246, 0.642))
MOUTH_PARAMS = {
    "smile": dict(sx=1.16, sz=1.04, corner=0.006, wave=0.0, dy=0.0, ts=1.0, ty=0.0),
    "open_happy": dict(
        sx=1.08, sz=1.45, corner=0.006, wave=0.0, dy=0.0, ts=1.10, ty=0.0
    ),
    "o": dict(
        sx=0.52, sz=0.95, corner=0.0, wave=0.0, slant=0.0, dy=-0.010, ts=0.35, ty=0.020
    ),
    # frown baja comisuras y separa el labio inferior para que la boca triste
    # siga leyéndose aunque se combine con `tiny` (error).
    "frown": dict(
        sx=0.88,
        sz=0.72,
        corner=-0.024,
        wave=0.0,
        slant=0.0,
        dy=-0.012,
        ts=0.30,
        ty=0.012,
        lip_dz=-0.018,
    ),
    # wavy = boca oblicua/escéptica (inclinación suave, sin deformar la
    # abertura); se combina bien con `o` (confused) y con párpados (thinking).
    "wavy": dict(
        sx=1.0, sz=1.0, corner=0.0, wave=0.0, slant=0.012, dy=0.0, ts=1.0, ty=0.0
    ),
    "tiny": dict(
        sx=0.56, sz=0.55, corner=0.0, wave=0.0, slant=0.0, dy=-0.010, ts=0.30, ty=0.008
    ),
}


# ------------------------------------------------------------------ utilidades
def rot_x_about(v, center, angle):
    """Rota un punto alrededor del eje X que pasa por `center`."""
    c, s = math.cos(angle), math.sin(angle)
    d = v - center
    y = d.y * c - d.z * s
    z = d.y * s + d.z * c
    return Vector((v.x, center.y + y, center.z + z))


def scale_z_about(v, center, factor, ty=0.0):
    """Escala Z respecto a `center` y desplaza en Y."""
    return Vector((v.x, v.y + ty, center.z + (v.z - center.z) * factor))


def rot_z_about(v, center, angle):
    """Rota un punto alrededor del eje Z que pasa por `center`."""
    c, s = math.cos(angle), math.sin(angle)
    d = v - center
    x = d.x * c - d.y * s
    y = d.x * s + d.y * c
    return Vector((center.x + x, center.y + y, v.z))


def gaze_about(v, center, ax, az):
    """Aplica la rotación de mirada (X y luego Z) alrededor del ojo."""
    p = rot_x_about(v, center, ax)
    return rot_z_about(p, center, az)


def mouth_transform(v, p, extra_dz=0.0):
    """Transformación de boca/labio anclada al borde superior."""
    rel = (abs(v.x) / MOUTH_HALF_WIDTH) ** 1.6
    tilt = (v.x / MOUTH_HALF_WIDTH) * p.get("slant", 0.0)
    wave = math.sin(v.x / MOUTH_HALF_WIDTH * math.pi) * p.get("wave", 0.0)
    return Vector(
        (
            v.x * p["sx"],
            v.y + p["dy"],
            MOUTH_TOP_Z
            + (v.z - MOUTH_TOP_Z) * p["sz"]
            + p["corner"] * rel
            + tilt
            + wave
            + extra_dz,
        )
    )


def lip_transform(v, p):
    return mouth_transform(v, p, extra_dz=p.get("lip_dz", 0.0))


def tongue_transform(v, p):
    """La lengua se encoge sobre sí misma y luego sigue a la boca."""
    shrunk = TONGUE_CENTER + (v - TONGUE_CENTER) * p["ts"]
    moved = mouth_transform(shrunk, p)
    return Vector((moved.x, moved.y + p["ty"], moved.z))


def smoothstep(e0, e1, x):
    t = max(0.0, min(1.0, (x - e0) / (e1 - e0))) if e1 != e0 else 0.0
    return t * t * (3.0 - 2.0 * t)


def mesh_objects():
    return [ob for ob in bpy.context.scene.objects if ob.type == "MESH"]


def face_object(name):
    ob = bpy.data.objects.get(PREFIX + name)
    if ob is None:
        raise RuntimeError("Falta objeto " + PREFIX + name)
    return ob


def reset_shape_keys(ob):
    if ob.data.shape_keys is not None:
        for kb in list(ob.data.shape_keys.key_blocks)[1:]:
            ob.shape_key_remove(kb)


def prepare_shape_keys(ob):
    """Garantiza un único Basis limpio antes de añadir las shape keys."""
    reset_shape_keys(ob)
    if ob.data.shape_keys is None:
        ob.shape_key_add(name="Basis", from_mix=False)


def add_shape_key(ob, name, transform):
    """Crea una shape key a partir del Basis (geometría original)."""
    if ob.data.shape_keys is None:
        ob.shape_key_add(name="Basis", from_mix=False)
    key = ob.shape_key_add(name=name, from_mix=False)
    basis = ob.data.shape_keys.key_blocks[0]
    for i in range(len(ob.data.vertices)):
        key.data[i].co = transform(Vector(basis.data[i].co))
    key.value = 0.0
    return key


# ------------------------------------------------------------------ rig
def build_eye_rig(tag):
    """Crea morphs de párpado para un lado ('L' o 'R')."""
    c = EYE_CENTER[tag]
    eye = face_object("Eye_" + tag)
    glint_main = face_object("GlintMain_" + tag)
    glint_small = face_object("GlintSmall_" + tag)
    upper_lid = face_object("UpperLid_" + tag)
    fold = face_object("UpperLidFold_" + tag)
    lower_lid = face_object("LowerLid_" + tag)

    for ob in (eye, glint_main, glint_small, upper_lid, fold, lower_lid):
        prepare_shape_keys(ob)

    for name, p in LID_PARAMS.items():
        # globo: aplastar en Z hacia el centro del ojo y retirar atrás
        def eye_fn(v, p=p):
            return scale_z_about(v, c, p["eye_sz"], p["eye_ty"])

        add_shape_key(eye, name, eye_fn)

        # brillos: siguen la transformación del globo y se encogen sobre sí mismos
        for glint in (glint_main, glint_small):
            gc = sum((Vector(v.co) for v in glint.data.vertices), Vector()) / len(
                glint.data.vertices
            )

            def glint_fn(v, p=p, gc=gc):
                moved = scale_z_about(v, c, p["eye_sz"], p["eye_ty"])
                s = p["glint_own"]
                return Vector(
                    (
                        gc.x + (moved.x - gc.x) * s,
                        gc.y + (moved.y - gc.y) * s,
                        gc.z + (moved.z - gc.z) * s,
                    )
                )

            add_shape_key(glint, name, glint_fn)

        # línea de pestaña: rota alrededor del eje X del ojo
        def lash_fn(v, p=p):
            return rot_x_about(v, c, p["lash"])

        add_shape_key(upper_lid, name, lash_fn)

        # pliegue de piel: rota algo menos para quedar por encima de la pestaña
        def fold_fn(v, p=p):
            return rot_x_about(v, c, p["fold"])

        add_shape_key(fold, name, fold_fn)

        # párpado inferior: sube un poco a acompañar
        def lower_fn(v, p=p):
            return Vector((v.x, v.y + p["lower_dy"], v.z + p["lower_dz"]))

        add_shape_key(lower_lid, name, lower_fn)

    # Mirada: solo globo y brillos (los párpados no rotan).
    for name, (ax, az) in GAZE_PARAMS.items():

        def eye_gaze(v, ax=ax, az=az):
            return gaze_about(v, c, ax, az)

        add_shape_key(eye, name, eye_gaze)
        for glint in (glint_main, glint_small):
            add_shape_key(glint, name, eye_gaze)


def build_mouth_rig():
    """Crea los morphs de boca en Mouth, LowerLip y Tongue."""
    mouth = face_object("Mouth")
    lower_lip = face_object("LowerLip")
    tongue = face_object("Tongue")
    for ob in (mouth, lower_lip, tongue):
        prepare_shape_keys(ob)
    for name, p in MOUTH_PARAMS.items():
        add_shape_key(mouth, name, lambda v, p=p: mouth_transform(v, p))
        add_shape_key(lower_lip, name, lambda v, p=p: lip_transform(v, p))
        add_shape_key(tongue, name, lambda v, p=p: tongue_transform(v, p))


def build_brow_rig(tag):
    brow = face_object("Brow_" + tag)
    xs = [abs(v.co.x) for v in brow.data.vertices]
    x_min, x_max = min(xs), max(xs)
    prepare_shape_keys(brow)

    for name, p in BROW_PARAMS.items():

        def fn(v, p=p):
            inner = 1.0 - smoothstep(x_min, x_max, abs(v.x))
            dz = p["base"] + p["inner"] * inner
            return Vector((v.x, v.y + p["dy"] * inner, v.z + dz))

        add_shape_key(brow, name, fn)


def apply_rig():
    """Aplica el rig completo a la escena viva (idempotente)."""
    scene = bpy.context.scene
    if scene.name != SCENE_NAME and bpy.data.scenes.get(SCENE_NAME) is not None:
        bpy.context.window.scene = bpy.data.scenes[SCENE_NAME]
        scene = bpy.data.scenes[SCENE_NAME]
    for tag in ("L", "R"):
        build_eye_rig(tag)
        build_brow_rig(tag)
    build_mouth_rig()
    summary = {}
    for ob in mesh_objects():
        if ob.data.shape_keys:
            names = [k.name for k in ob.data.shape_keys.key_blocks[1:]]
            for n in names:
                summary.setdefault(n, []).append(ob.name)
    for n in sorted(summary):
        print("MORPH", n, "->", len(summary[n]), "mallas")
    return summary


def set_pose(values):
    """Fija el valor de los shape keys por nombre en todas las mallas."""
    for ob in mesh_objects():
        if not ob.data.shape_keys:
            continue
        for kb in ob.data.shape_keys.key_blocks[1:]:
            kb.value = float(values.get(kb.name, 0.0))


# ------------------------------------------------------------------ render
VIEWS = {
    "front": ((0.0, -3.72, 0.78), (0.0, 0.0, 0.735), 68.0),
    "three_quarter": ((2.25, -3.30, 1.02), (0.0, 0.0, 0.735), 68.0),
    "face": ((0.05, -1.85, 0.86), (0.0, -0.05, 0.845), 72.0),
    "face_close": ((0.0, -1.55, 0.85), (0.0, -0.08, 0.80), 82.0),
}


def point_at(cam, target):
    direction = Vector(target) - cam.location
    cam.rotation_euler = direction.to_track_quat("-Z", "Y").to_euler()


def setup_render(scene, res=800):
    scene.render.engine = "BLENDER_EEVEE"
    try:
        scene.eevee.taa_render_samples = 32
    except Exception:
        pass
    scene.render.resolution_x = res
    scene.render.resolution_y = res
    scene.render.resolution_percentage = 100
    scene.render.image_settings.file_format = "PNG"
    scene.render.image_settings.color_mode = "RGBA"
    try:
        scene.view_settings.view_transform = "Standard"
        scene.view_settings.look = "None"
    except Exception:
        pass
    scene.view_settings.exposure = -0.05


def render_pose(pose_name, values, view="face", res=800, out_dir=None):
    scene = bpy.context.scene
    cam = scene.camera
    setup_render(scene, res)
    set_pose(values)
    loc, target, lens = VIEWS[view]
    cam.location = loc
    cam.data.lens = lens
    point_at(cam, target)
    out_dir = out_dir or RENDERS
    os.makedirs(out_dir, exist_ok=True)
    path = os.path.join(out_dir, "pose_%s_%s.png" % (pose_name, view))
    scene.render.filepath = path
    bpy.ops.render.render(write_still=True)
    print("Rendered", path, flush=True)
    return path


# ------------------------------------------------------------------ export
def export_rig_glb(path=None):
    """Exporta solo las mallas de la criatura (sin estudio) con morphs."""
    path = path or RIG_GLB
    scene = bpy.context.scene
    set_pose({})
    creature = []
    for ob in scene.objects:
        if (
            ob.type == "MESH"
            and ob.name.startswith(PREFIX)
            and not any(c.name == "00_STUDIO" for c in ob.users_collection)
        ):
            creature.append(ob)
    bpy.ops.object.select_all(action="DESELECT")
    for ob in creature:
        ob.select_set(True)
    bpy.context.view_layer.objects.active = creature[0]
    # export_apply=False: todas las mallas de la criatura ya tienen los
    # modificadores aplicados y con export_apply=True el exportador omite
    # las shape keys.
    bpy.ops.export_scene.gltf(
        filepath=path,
        export_format="GLB",
        use_selection=True,
        export_apply=False,
        export_morph=True,
        export_morph_normal=True,
        export_animations=False,
        export_cameras=False,
        export_lights=False,
        export_materials="EXPORT",
        export_image_format="AUTO",
        export_yup=True,
    )
    print("GLB RIG:", path, os.path.getsize(path), "bytes", flush=True)
    return path


def save_rig_blend(path=None):
    path = path or RIG_BLEND
    set_pose({})
    bpy.ops.wm.save_as_mainfile(filepath=path)
    print("Saved rig blend:", path, flush=True)
    return path


# ------------------------------------------------------------------ main
def main():
    apply_rig()
    # Renders de verificación de expresiones
    render_pose("rest", {}, "face")
    render_pose("blink", {"blink": 1.0}, "face")
    render_pose("half", {"half": 1.0}, "face")
    render_pose("surprise", {"lid_raise": 1.0, "brow_up": 1.0, "o": 0.9}, "face")
    render_pose("idle", {"smile": 0.25}, "face")
    render_pose("happy", {"open_happy": 0.85, "smile": 0.4, "joy": 0.8}, "face")
    render_pose("curious", {"o": 0.75, "smile": 0.2, "gaze_up": 0.25}, "face")
    render_pose(
        "thinking",
        {"half": 0.55, "wavy": 0.7, "gaze_up": 0.5, "gaze_left": 0.3},
        "face",
    )
    render_pose(
        "confused",
        {
            "half": 0.45,
            "wavy": 0.85,
            "brow_inner_up": 0.7,
            "o": 0.3,
            "gaze_right": 0.35,
        },
        "face",
    )
    render_pose(
        "error", {"frown": 0.8, "sad": 0.7, "tiny": 0.3, "gaze_down": 0.25}, "face"
    )
    print("=== PIP V4 RIG ===")


if __name__ == "__main__":
    main()
