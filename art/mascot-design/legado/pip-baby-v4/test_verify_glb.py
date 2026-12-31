#!/usr/bin/env python3
"""Tests negativos de Fase 7: muta copias del GLB real y comprueba que
verify_glb.py falla con el código de error esperado. Sin dependencias."""

import copy
import json
import os
import shutil
import struct
import subprocess
import sys
import tempfile

HERE = os.path.dirname(os.path.abspath(__file__))
VERIFY = os.path.join(HERE, "verify_glb.py")
PUBLIC_GLB = os.path.normpath(
    os.path.join(HERE, "..", "..", "..", "apps", "web", "public", "pet", "pip-baby-v4-rig.glb")
)
GLB = PUBLIC_GLB if os.path.exists(PUBLIC_GLB) else os.path.join(HERE, "pip_baby_v4_rig.glb")
NCOMP = {"SCALAR": 1, "VEC2": 2, "VEC3": 3, "VEC4": 4, "MAT4": 16}
FMT = {
    5120: ("b", 1),
    5121: ("B", 1),
    5122: ("h", 2),
    5123: ("H", 2),
    5125: ("I", 4),
    5126: ("f", 4),
}


def load(path):
    data = open(path, "rb").read()
    clen, _ = struct.unpack("<II", data[12:20])
    j = json.loads(data[20 : 20 + clen])
    bo = 20 + clen
    blen, _ = struct.unpack("<II", data[bo : bo + 8])
    b = bytearray(data[bo + 8 : bo + 8 + blen])
    return j, b


def save(path, j, b):
    jb = bytearray(json.dumps(j, separators=(",", ":")).encode("utf-8"))
    while len(jb) % 4:
        jb.append(0x20)
    while len(b) % 4:
        b.append(0)
    total = 12 + 8 + len(jb) + 8 + len(b)
    out = bytearray(struct.pack("<4sII", b"glTF", 2, total))
    out += struct.pack("<I4s", len(jb), b"JSON") + jb
    out += struct.pack("<I4s", len(b), b"BIN\x00") + b
    open(path, "wb").write(out)


def accessor_slots(j, b, idx):
    a = j["accessors"][idx]
    bv = j["bufferViews"][a["bufferView"]]
    n = NCOMP[a["type"]]
    fmt, size = FMT[a["componentType"]]
    stride = bv.get("byteStride", size * n)
    off = bv.get("byteOffset", 0) + a.get("byteOffset", 0)
    return a["count"], n, fmt, stride, off


def scale_accessor_floats(j, b, idx, factor):
    count, n, fmt, stride, off = accessor_slots(j, b, idx)
    for i in range(count):
        vals = list(struct.unpack_from("<" + fmt * n, b, off + i * stride))
        vals = [v * factor for v in vals]
        struct.pack_into("<" + fmt * n, b, off + i * stride, *vals)


def write_accessor_last_quat(j, b, idx, quat):
    count, n, fmt, stride, off = accessor_slots(j, b, idx)
    struct.pack_into("<" + fmt * 4, b, off + (count - 1) * stride, *quat)


def test_cases():
    def missing_morph(j, b):
        for m in j["meshes"]:
            tn = m.get("extras", {}).get("targetNames")
            if tn and "viseme_a" in tn:
                tn.remove("viseme_a")
        return "MORPHS_SET"

    def missing_bone(j, b):
        for n in j["nodes"]:
            if n.get("name") == "arm_L_twist":
                n["name"] = "arm_L_bad"
        return "JOINT_NAMES"

    def missing_animation(j, b):
        j["animations"] = [a for a in j["animations"] if a["name"] != "walk_loop"]
        return "ANIMS_SET"

    def wrong_duration(j, b):
        a = next(a for a in j["animations"] if a["name"] == "walk_loop")
        s = a["samplers"][0]
        scale_accessor_floats(j, b, s["input"], 2.0)
        return "ANIM_DURATION"

    def open_loop(j, b):
        a = next(a for a in j["animations"] if a["name"] == "idle_breath")
        ch = next(c for c in a["channels"] if c["target"]["path"] == "rotation")
        out = a["samplers"][ch["sampler"]]["output"]
        write_accessor_last_quat(j, b, out, (0.92388, 0.382683, 0.0, 0.0))
        return "ANIM_LOOP_ROT"

    def unnormalized_weights(j, b):
        for m in j["meshes"]:
            for pr in m["primitives"]:
                at = pr["attributes"]
                if "WEIGHTS_0" in at:
                    scale_accessor_floats(j, b, at["WEIGHTS_0"], 0.5)
                    return "WEIGHTS_INVALID"
        raise RuntimeError("sin malla con pesos")

    def bad_viseme_range(j, b):
        a = next(a for a in j["animations"] if a["name"] == "viseme_a")
        ch = a["channels"][0]
        out = a["samplers"][ch["sampler"]]["output"]
        count, n, fmt, stride, off = accessor_slots(j, b, out)
        struct.pack_into("<f", b, off, 2.0)
        return "ANIM_WEIGHTS_RANGE"

    def bad_buffer_view(j, b):
        j["bufferViews"][0]["byteOffset"] = len(b) + 1024
        return "BUFFERVIEW_BOUNDS"

    def missing_image(j, b):
        j["images"] = j["images"][:-1]
        return "IMAGES_SET"

    def control_node(j, b):
        j["nodes"].append({"name": "PipV4_ControlRig"})
        return "FORBIDDEN_NODE"

    def icc_image(j, b):
        im = j["images"][0]
        bv = j["bufferViews"][im["bufferView"]]
        off = bv.get("byteOffset", 0) + 32
        b[off : off + 11] = b"ICC_PROFILE"
        return "IMAGE_ICC"

    def missing_joint_track(j, b):
        a = next(a for a in j["animations"] if a["name"] == "walk_loop")
        target = next(i for i, n in enumerate(j["nodes"]) if n.get("name") == "leg_L_1")
        a["channels"] = [c for c in a["channels"] if c["target"]["node"] != target]
        return "ANIM_JOINTS"

    def duplicate_morph(j, b):
        for m in j["meshes"]:
            tn = m.get("extras", {}).get("targetNames")
            if tn:
                tn.append(tn[0])
                return "MORPH_DUP"
        raise RuntimeError("sin morphs")

    return [
        ("morph_requerido_ausente", missing_morph),
        ("hueso_twist_renombrado", missing_bone),
        ("animacion_ausente", missing_animation),
        ("duracion_incorrecta", wrong_duration),
        ("bucle_abierto", open_loop),
        ("pesos_sin_normalizar", unnormalized_weights),
        ("visema_fuera_de_rango", bad_viseme_range),
        ("bufferView_fuera_de_limites", bad_buffer_view),
        ("imagen_ausente", missing_image),
        ("nodo_control_rig_colado", control_node),
        ("perfil_icc_en_imagen", icc_image),
        ("canal_de_hueso_ausente", missing_joint_track),
        ("morph_duplicado", duplicate_morph),
    ]


def run_verify(path):
    p = subprocess.run([sys.executable, VERIFY, path], capture_output=True, text=True)
    try:
        data = json.loads(p.stdout)
    except Exception:
        data = {
            "valid": False,
            "errors": ["NO_JSON: " + (p.stdout[:200] + p.stderr[:200])],
        }
    return p.returncode, data


def main():
    failures = []
    # 1) el GLB real debe pasar
    rc, data = run_verify(GLB)
    if rc != 0 or not data.get("valid"):
        failures.append(f"GLB real inválido: rc={rc} errors={data.get('errors')}")
    else:
        print(
            f"OK  glb_real_valido ({data.get('bytes')} B, {data.get('tris')} tris, {data.get('animations')} anims)"
        )
    tmp = tempfile.mkdtemp(prefix="f7_verify_")
    try:
        for name, mutate in test_cases():
            j0, b0 = load(GLB)
            j, b = copy.deepcopy(j0), bytearray(b0)
            try:
                expected = mutate(j, b)
            except Exception as exc:
                failures.append(f"{name}: mutación falló: {exc}")
                continue
            path = os.path.join(tmp, name + ".glb")
            save(path, j, b)
            rc, data = run_verify(path)
            errors = data.get("errors", [])
            codes = [e.split(":", 1)[0] for e in errors]
            if rc == 0 or expected not in codes:
                failures.append(
                    f"{name}: esperado fallo {expected}, rc={rc} codes={codes[:6]}"
                )
            else:
                print(f"OK  {name}: falla con {expected} ({len(errors)} errores)")
    finally:
        shutil.rmtree(tmp, ignore_errors=True)
    if failures:
        print("\nFALLOS:")
        for f in failures:
            print(" -", f)
        sys.exit(1)
    print(f"\nTEST_VERIFY_GLB OK: {len(test_cases())} casos negativos + GLB real")


if __name__ == "__main__":
    main()
