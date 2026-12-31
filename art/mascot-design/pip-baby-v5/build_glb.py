#!/usr/bin/env python3
"""Build canónico del GLB final de Pip V5.

Entrada única: `sources/pip_baby_v5_character.blend` (geometría, rig, morphs,
materiales y los 31 clips corporales; los clips faciales portables se generan
desde `face_clips.py`).

Uso:
    flatpak run org.blender.Blender -b -P art/mascot-design/pip-baby-v5/build_glb.py
    flatpak run org.blender.Blender -b -P art/mascot-design/pip-baby-v5/build_glb.py -- --out /ruta/salida.glb

Sin `--out`, escribe directamente `apps/web/public/pet/pip-baby-v5-rig.glb`.
No guarda cambios en el `.blend`.
"""

import hashlib
import os
import sys

import bpy

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, "..", "..", ".."))
SRC_BLEND = os.path.join(HERE, "sources", "pip_baby_v5_character.blend")
DEFAULT_OUT = os.path.join(ROOT, "apps", "web", "public", "pet", "pip-baby-v5-rig.glb")
PREFIXES = ("PipV5_", "PipV4_")
STUDIO = {"PipV4_Backdrop", "PipV4_Stage"}

if HERE not in sys.path:
    sys.path.insert(0, HERE)
import face_clips  # noqa: E402


def parse_out(argv):
    args = argv[argv.index("--") + 1 :] if "--" in argv else []
    out = DEFAULT_OUT
    if "--out" in args:
        out = os.path.abspath(args[args.index("--out") + 1])
    return out


def sha256(path):
    h = hashlib.sha256()
    with open(path, "rb") as fh:
        for chunk in iter(lambda: fh.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def main():
    out_path = parse_out(sys.argv)
    bpy.ops.wm.open_mainfile(filepath=SRC_BLEND)
    scene = bpy.context.scene
    scene.render.fps = 30
    scene.render.fps_base = 1.0
    scene.frame_set(0)

    rig = bpy.data.objects.get("PipV5_Rig")
    if rig is None or rig.type != "ARMATURE":
        raise RuntimeError("PipV5_Rig no encontrado en el .blend canónico")

    # Limpiar pose / acción activa y validar las 31 pistas NLA.
    ad = rig.animation_data
    ad.action = None
    for pb in rig.pose.bones:
        pb.location = (0, 0, 0)
        pb.rotation_quaternion = (1, 0, 0, 0)
        pb.rotation_euler = (0, 0, 0)
        pb.scale = (1, 1, 1)
    tracks = [t for t in ad.nla_tracks if t.strips and t.strips[0].action]
    if len(tracks) != 31:
        raise RuntimeError(f"Se esperaban 31 pistas NLA corporales y hay {len(tracks)}")
    for track in ad.nla_tracks:
        track.mute = True

    # Reset de morphs: el .blend canónico debe estar en cara neutra.
    export_meshes = []
    for ob in scene.objects:
        if ob.type == "MESH" and ob.name not in STUDIO and ob.name.startswith(PREFIXES):
            export_meshes.append(ob)
            if ob.data.shape_keys:
                for kb in ob.data.shape_keys.key_blocks[1:]:
                    kb.value = 0.0
    if len(export_meshes) != 37:
        raise RuntimeError(f"Se esperaban 37 mallas de personaje y hay {len(export_meshes)}")

    # Selección explícita: 37 mallas + rig. Nada de estudio ni ControlRig.
    for ob in bpy.context.view_layer.objects:
        ob.select_set(False)
    for ob in export_meshes:
        ob.select_set(True)
    rig.select_set(True)
    bpy.context.view_layer.objects.active = rig

    os.makedirs(os.path.dirname(out_path), exist_ok=True)
    opts = dict(
        filepath=out_path,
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
    print("BODY GLB EXPORTED", out_path, os.path.getsize(out_path))

    # Clips faciales portables (16 face_* + 7 viseme_*), autocontenidos.
    face_clips.add_portable_facial_clips(out_path)
    print("FINAL GLB", out_path, os.path.getsize(out_path), sha256(out_path))


if __name__ == "__main__":
    main()
