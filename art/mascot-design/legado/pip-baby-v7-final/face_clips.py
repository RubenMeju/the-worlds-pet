#!/usr/bin/env python3
"""Clips faciales portables (`face_*` y `viseme_*`) para el GLB de Pip V5.

Extraído literalmente de `art/mascot-design/legado/pip-baby-v4/build_pip_v4_character.py`
(bloque "Fase 3 — librería portable de clips faciales") para que el build final
de V5 sea autocontenido y no dependa de la carpeta de legado V4.

Los presets son el espejo en Python de `GESTURES`/`REACTIONS` de
`apps/web/src/pet3d/expressions.ts`; si se cambia un preset allí, actualizar
`F3_FACIAL_PRESETS` y regenerar el GLB con `build_glb.py`.
"""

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
        "droop": 0.72,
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
