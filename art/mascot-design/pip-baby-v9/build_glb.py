#!/usr/bin/env python3
"""Build canónico del GLB final de Pip V9.

Entrada única: `sources/pip_baby_v5_character.blend` (geometría, rig, morphs,
materiales y los 31 clips corporales; los clips faciales portables se generan
desde `face_clips.py`).

Uso:
    flatpak run org.blender.Blender -b -P art/mascot-design/pip-baby-v9/build_glb.py
    flatpak run org.blender.Blender -b -P art/mascot-design/pip-baby-v9/build_glb.py -- --out /ruta/salida.glb

Sin `--out`, escribe directamente `apps/web/public/pet/pip-baby-v9-rig.glb`.
No guarda cambios en el `.blend`.
"""

import hashlib
import json
import os
import struct
import sys

import bpy
from mathutils import Vector, kdtree

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, "..", "..", ".."))
SRC_BLEND = os.path.join(HERE, "sources", "pip_baby_v9_character.blend")
DEFAULT_OUT = os.path.join(ROOT, "apps", "web", "public", "pet", "pip-baby-v9-rig.glb")
DEFAULT_LOD_OUT = os.path.join(
    ROOT, "apps", "web", "public", "pet", "pip-baby-v9-lod.glb"
)
# Mallas sin shape keys que se simplifican en el LOD móvil (ratio Decimate).
LOD_RATIOS = {
    "PipV9_Body": 0.45,
    "PipV5_Tail": 0.50,
    "PipV4_Scarf": 0.55,
    "PipV4_CrownTufts": 0.60,
    "PipV4_Antenna": 0.60,
    "PipV4_Orb": 0.50,
    "PipV4_CheekTufts": 0.60,
}
# Mallas con shape keys: se decima la base y se transfieren los deltas de cada
# morph por interpolación de los 3 vértices originales más cercanos. Las
# orejas V5 (4.370 tris cada una) se reducen en el LOD móvil; los brillos se
# dejan intactos.
LOD_SHAPE_RATIOS = {
    "PipV4_Ear_L": 0.55,
    "PipV4_Ear_R": 0.55,
    "PipV4_Head": 0.36,
    "PipV4_Eye_L": 0.55,
    "PipV4_Eye_R": 0.55,
    "PipV4_UpperLid_L": 0.60,
    "PipV4_UpperLid_R": 0.60,
    "PipV4_UpperLidFold_L": 0.60,
    "PipV4_UpperLidFold_R": 0.60,
    "PipV4_LowerLid_L": 0.70,
    "PipV4_LowerLid_R": 0.70,
    "PipV4_Brow_L": 0.70,
    "PipV4_Brow_R": 0.70,
    "PipV4_Mouth": 0.65,
    "PipV4_LowerLip": 0.65,
    "PipV4_Tongue": 0.70,
}
PREFIXES = ("PipV9_", "PipV5_", "PipV4_")
STUDIO = {"PipV4_Backdrop", "PipV4_Stage"}

if HERE not in sys.path:
    sys.path.insert(0, HERE)
import face_clips  # noqa: E402


def parse_out(argv):
    args = argv[argv.index("--") + 1 :] if "--" in argv else []
    out = DEFAULT_LOD_OUT if "--lod" in args else DEFAULT_OUT
    if "--out" in args:
        out = os.path.abspath(args[args.index("--out") + 1])
    return out


def decimate_mesh_with_shape_keys(ob, ratio):
    """Decima la malla y reconstruye sus shape keys transfiriendo deltas."""
    me = ob.data
    sk = me.shape_keys
    if sk is None:
        return
    n = len(me.vertices)
    basis_kb = sk.key_blocks[0]
    basis = [basis_kb.data[i].co.copy() for i in range(n)]
    names = [kb.name for kb in sk.key_blocks[1:]]
    deltas = {
        kb.name: [kb.data[i].co - basis_kb.data[i].co for i in range(n)]
        for kb in sk.key_blocks[1:]
    }
    ob.shape_key_clear()
    for i, p in enumerate(basis):
        me.vertices[i].co = p
    me.update()
    for o in bpy.context.view_layer.objects:
        o.select_set(False)
    ob.select_set(True)
    bpy.context.view_layer.objects.active = ob
    mod = ob.modifiers.new(name="LOD_Decimate", type="DECIMATE")
    mod.decimate_type = "COLLAPSE"
    mod.ratio = ratio
    bpy.ops.object.modifier_move_to_index(modifier=mod.name, index=0)
    bpy.ops.object.modifier_apply(modifier=mod.name)
    newcoords = [v.co.copy() for v in me.vertices]
    kd = kdtree.KDTree(len(basis))
    for i, p in enumerate(basis):
        kd.insert(p, i)
    kd.balance()
    neigh = []
    for p in newcoords:
        res = kd.find_n(p, 3)
        ws = [1.0 / (d + 1e-8) for (_, _, d) in res]
        tot = sum(ws)
        neigh.append([(idx, w / tot) for (_, idx, _), w in zip(res, ws)])
    ob.shape_key_add(name="Basis", from_mix=False)
    for name in names:
        kb = ob.shape_key_add(name=name, from_mix=False)
        D = deltas[name]
        for i, p in enumerate(newcoords):
            delta = Vector((0.0, 0.0, 0.0))
            for idx, w in neigh[i]:
                delta += D[idx] * w
            kb.data[i].co = p + delta
        kb.value = 0.0
    me.update()
    print(
        "LOD SHAPE",
        ob.name,
        "ratio",
        ratio,
        "verts",
        n,
        "->",
        len(me.vertices),
        "keys",
        names,
    )


def apply_lod():
    """Reduce las mallas estáticas para el GLB móvil (conserva rig, morphs y clips)."""
    scene = bpy.context.scene
    before = sum(
        len(p.vertices) - 2
        for o in scene.objects
        if o.type == "MESH" and o.parent and o.parent.name == "PipV5_Rig"
        for p in o.data.polygons
    )
    for name, ratio in LOD_RATIOS.items():
        ob = bpy.data.objects.get(name)
        if ob is None or ob.type != "MESH" or ob.data.shape_keys:
            continue
        for o in bpy.context.view_layer.objects:
            o.select_set(False)
        ob.select_set(True)
        bpy.context.view_layer.objects.active = ob
        if hasattr(ob.data, "use_mirror_x"):
            ob.data.use_mirror_x = False
        mod = ob.modifiers.new(name="LOD_Decimate", type="DECIMATE")
        mod.decimate_type = "COLLAPSE"
        mod.ratio = ratio
        bpy.ops.object.modifier_move_to_index(modifier=mod.name, index=0)
        bpy.ops.object.modifier_apply(modifier=mod.name)
        print(
            "LOD",
            name,
            "ratio",
            ratio,
            "tris",
            sum(len(p.vertices) - 2 for p in ob.data.polygons),
        )
    for name, ratio in LOD_SHAPE_RATIOS.items():
        ob = bpy.data.objects.get(name)
        if ob is None or ob.type != "MESH" or not ob.data.shape_keys:
            continue
        decimate_mesh_with_shape_keys(ob, ratio)
    after = sum(
        len(p.vertices) - 2
        for o in scene.objects
        if o.type == "MESH" and o.parent and o.parent.name == "PipV5_Rig"
        for p in o.data.polygons
    )
    print("LOD TOTAL tris", before, "->", after)


def parse_blend(argv):
    args = argv[argv.index("--") + 1 :] if "--" in argv else []
    if "--in" in args:
        return os.path.abspath(args[args.index("--in") + 1])
    return SRC_BLEND


COMPONENT_FMT = {5126: ("f", 4), 5123: ("H", 2), 5121: ("B", 1), 5125: ("I", 4)}
NCOMP = {"SCALAR": 1, "VEC2": 2, "VEC3": 3, "VEC4": 4, "MAT4": 16}


def decode_accessor(j, data, boff, idx):
    a = j["accessors"][idx]
    bv = j["bufferViews"][a["bufferView"]]
    fmt, size = COMPONENT_FMT[a["componentType"]]
    nc = NCOMP[a["type"]]
    off = boff + bv.get("byteOffset", 0) + a.get("byteOffset", 0)
    return [
        struct.unpack_from("<" + fmt * nc, data, off + i * size * nc)
        for i in range(a["count"])
    ]


def prune_rest_channels(j, data, boff):
    """Quita canales de transformación que son el rest pose en los 31 clips.

    Solo se elimina un canal si: está presente en todos los clips corporales,
    es constante en todos ellos, comparte el mismo valor y coincide con el valor
    por defecto del nodo. Por tanto, no cambia ninguna pose ni los crossfades.
    """
    body = [
        a
        for a in j.get("animations", [])
        if not a.get("name", "").startswith(("face_", "viseme_"))
    ]
    grouped = {}
    for anim in body:
        for c in anim.get("channels", []):
            target = c["target"]
            path = target["path"]
            if path not in ("translation", "rotation", "scale"):
                continue
            key = (target["node"], path)
            acc = anim["samplers"][c["sampler"]]["output"]
            grouped.setdefault(key, []).append((anim, c, acc))
    remove = set()
    defaults = {
        "translation": (0.0, 0.0, 0.0),
        "rotation": (0.0, 0.0, 0.0, 1.0),
        "scale": (1.0, 1.0, 1.0),
    }

    def close(a, b, tol=1e-6):
        return len(a) == len(b) and all(abs(x - y) <= tol for x, y in zip(a, b))

    for key, entries in grouped.items():
        if len(entries) != len(body):
            continue
        constant = None
        valid = True
        for anim, c, acc in entries:
            vals = decode_accessor(j, data, boff, acc)
            if not vals:
                valid = False
                break
            first = vals[0]
            if any(not close(v, first) for v in vals):
                valid = False
                break
            if constant is None:
                constant = first
            elif not close(constant, first):
                valid = False
                break
        if not valid:
            continue
        node = j["nodes"][key[0]]
        default = tuple(node.get(key[1], defaults[key[1]]))
        if close(constant, default):
            remove.add(key)
    for anim in body:
        anim["channels"] = [
            c
            for c in anim.get("channels", [])
            if (c["target"]["node"], c["target"]["path"]) not in remove
        ]
        used = sorted({c["sampler"] for c in anim["channels"]})
        remap = {old: i for i, old in enumerate(used)}
        anim["samplers"] = [anim["samplers"][old] for old in used]
        for c in anim["channels"]:
            c["sampler"] = remap[c["sampler"]]
    print("PRUNE REST CHANNELS", len(remove))


def drop_unused_accessors(j):
    used = set()
    for mesh in j.get("meshes", []):
        for prim in mesh.get("primitives", []):
            used.update(prim.get("attributes", {}).values())
            if "indices" in prim:
                used.add(prim["indices"])
            for target in prim.get("targets", []):
                used.update(target.values())
    for skin in j.get("skins", []):
        if "inverseBindMatrices" in skin:
            used.add(skin["inverseBindMatrices"])
    for anim in j.get("animations", []):
        for sampler in anim.get("samplers", []):
            used.add(sampler["input"])
            used.add(sampler["output"])
    ordered = sorted(used)
    remap = {old: i for i, old in enumerate(ordered)}
    j["accessors"] = [j["accessors"][old] for old in ordered]
    for mesh in j.get("meshes", []):
        for prim in mesh.get("primitives", []):
            prim["attributes"] = {
                k: remap[v] for k, v in prim.get("attributes", {}).items()
            }
            if "indices" in prim:
                prim["indices"] = remap[prim["indices"]]
            for target in prim.get("targets", []):
                for attr in list(target):
                    target[attr] = remap[target[attr]]
    for skin in j.get("skins", []):
        if "inverseBindMatrices" in skin:
            skin["inverseBindMatrices"] = remap[skin["inverseBindMatrices"]]
    for anim in j.get("animations", []):
        for sampler in anim.get("samplers", []):
            sampler["input"] = remap[sampler["input"]]
            sampler["output"] = remap[sampler["output"]]


def dedupe_accessors(j):
    canon = {}
    remap = {}
    accessors = []
    for i, acc in enumerate(j.get("accessors", [])):
        sig = json.dumps(acc, sort_keys=True, separators=(",", ":"))
        if sig in canon:
            remap[i] = canon[sig]
            continue
        canon[sig] = len(accessors)
        remap[i] = len(accessors)
        accessors.append(acc)
    j["accessors"] = accessors
    for mesh in j.get("meshes", []):
        for prim in mesh.get("primitives", []):
            prim["attributes"] = {
                k: remap[v] for k, v in prim.get("attributes", {}).items()
            }
            if "indices" in prim:
                prim["indices"] = remap[prim["indices"]]
            for target in prim.get("targets", []):
                for attr in list(target):
                    target[attr] = remap[target[attr]]
    for skin in j.get("skins", []):
        if "inverseBindMatrices" in skin:
            skin["inverseBindMatrices"] = remap[skin["inverseBindMatrices"]]
    for anim in j.get("animations", []):
        for sampler in anim.get("samplers", []):
            sampler["input"] = remap[sampler["input"]]
            sampler["output"] = remap[sampler["output"]]


def dedupe_samplers(j):
    for anim in j.get("animations", []):
        canon = {}
        remap = {}
        samplers = []
        for i, sampler in enumerate(anim.get("samplers", [])):
            sig = json.dumps(sampler, sort_keys=True, separators=(",", ":"))
            if sig in canon:
                remap[i] = canon[sig]
                continue
            canon[sig] = len(samplers)
            remap[i] = len(samplers)
            samplers.append(sampler)
        anim["samplers"] = samplers
        for c in anim.get("channels", []):
            c["sampler"] = remap[c["sampler"]]


def compact_glb(path):
    """Compacta el GLB sin cambiar poses: poda rest pose + deduplicación."""
    data = open(path, "rb").read()
    magic, version, _ = struct.unpack("<4sII", data[:12])
    if magic != b"glTF" or version != 2:
        raise RuntimeError("GLB inválido")
    jlen = struct.unpack_from("<I", data, 12)[0]
    j = json.loads(data[20 : 20 + jlen])
    binoff = 20 + jlen + 8
    bin_in = data[binoff:]

    prune_rest_channels(j, data, binoff)
    drop_unused_accessors(j)

    old_views = j.get("bufferViews", [])
    raw = [
        bin_in[
            bv.get("byteOffset", 0) : bv.get("byteOffset", 0) + bv.get("byteLength", 0)
        ]
        for bv in old_views
    ]
    used = set()

    def collect(obj):
        if isinstance(obj, dict):
            for k, v in obj.items():
                if k == "bufferView" and isinstance(v, int):
                    used.add(v)
                else:
                    collect(v)
        elif isinstance(obj, list):
            for v in obj:
                collect(v)

    collect({k: v for k, v in j.items() if k != "bufferViews"})
    canon = {}
    remap = {}
    new_views = []
    bin_out = bytearray()
    for i in sorted(used):
        bv = old_views[i]
        key = (raw[i], bv.get("target"), bv.get("byteStride"))
        if key in canon:
            remap[i] = canon[key]
            continue
        while len(bin_out) % 4:
            bin_out.append(0)
        nv = {"buffer": 0, "byteOffset": len(bin_out), "byteLength": len(raw[i])}
        if bv.get("target") is not None:
            nv["target"] = bv["target"]
        if bv.get("byteStride") is not None:
            nv["byteStride"] = bv["byteStride"]
        canon[key] = len(new_views)
        remap[i] = len(new_views)
        new_views.append(nv)
        bin_out.extend(raw[i])

    def apply_remap(obj):
        if isinstance(obj, dict):
            for k, v in list(obj.items()):
                if k == "bufferView" and isinstance(v, int):
                    obj[k] = remap[v]
                else:
                    apply_remap(v)
        elif isinstance(obj, list):
            for v in obj:
                apply_remap(v)

    apply_remap({k: v for k, v in j.items() if k != "bufferViews"})
    j["bufferViews"] = new_views
    dedupe_accessors(j)
    dedupe_samplers(j)

    while len(bin_out) % 4:
        bin_out.append(0)
    j["buffers"] = [{"byteLength": len(bin_out)}]
    jbytes = bytearray(json.dumps(j, separators=(",", ":")).encode("utf-8"))
    while len(jbytes) % 4:
        jbytes.append(0x20)
    total = 12 + 8 + len(jbytes) + 8 + len(bin_out)
    out = bytearray()
    out += struct.pack("<4sII", b"glTF", 2, total)
    out += struct.pack("<I4s", len(jbytes), b"JSON") + jbytes
    out += struct.pack("<I4s", len(bin_out), b"BIN\x00") + bin_out
    open(path, "wb").write(out)
    print(
        "COMPACT GLB",
        len(old_views),
        "->",
        len(new_views),
        "views",
        len(data),
        "->",
        len(out),
        "bytes",
    )


def sha256(path):
    h = hashlib.sha256()
    with open(path, "rb") as fh:
        for chunk in iter(lambda: fh.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def main():
    out_path = parse_out(sys.argv)
    src_blend = parse_blend(sys.argv)
    bpy.ops.wm.open_mainfile(filepath=src_blend)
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
        if track.strips:
            strip = track.strips[0]
            if strip.action:
                # El importador deja frame_range como 125.999992 en algunos
                # clips; el exporter trunca a 125 y pierde el último frame.
                f_start = int(round(strip.action.frame_range[0]))
                f_end = int(round(strip.action.frame_range[1]))
                strip.frame_start = float(f_start)
                strip.frame_end = float(f_end)
                strip.action_frame_start = float(f_start)
                strip.action_frame_end = float(f_end)

    # Reset de morphs: el .blend canónico debe estar en cara neutra.
    export_meshes = []
    for ob in scene.objects:
        if ob.type == "MESH" and ob.name not in STUDIO and ob.name.startswith(PREFIXES):
            export_meshes.append(ob)
            if ob.data.shape_keys:
                for kb in ob.data.shape_keys.key_blocks[1:]:
                    kb.value = 0.0
    if len(export_meshes) != 25:
        raise RuntimeError(
            f"Se esperaban 25 mallas de personaje y hay {len(export_meshes)}"
        )
    if "--lod" in sys.argv:
        apply_lod()

    # Selección explícita: 25 mallas + rig. Nada de estudio ni ControlRig.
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
    compact_glb(out_path)
    print("FINAL GLB", out_path, os.path.getsize(out_path), sha256(out_path))


if __name__ == "__main__":
    main()
