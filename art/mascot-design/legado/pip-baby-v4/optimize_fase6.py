#!/usr/bin/env python3
"""Fase 6 — recompresión de texturas JPEG embebidas en el GLB (sin cambiar
nombres, número de imágenes ni materiales). Uso: optimize_fase6.py file.glb
Se ejecuta desde el Python del host (requiere Pillow) tras export_glb()."""
import io
import json
import struct
import sys

try:
    from PIL import Image
except Exception as exc:  # pragma: no cover
    print("optimize_fase6: Pillow no disponible:", exc)
    sys.exit(0)

# nombre -> (max_size, calidad JPEG)
RULES = {
    "scarf_normal": (512, 78),
    "scarf_albedo": (1024, 84),
    "head_albedo": (1024, 86),
    "eye_albedo": (512, 88),
    "inner_ear": (512, 88),
}


def optimize(path):
    data = open(path, "rb").read()
    magic, version, _ = struct.unpack("<4sII", data[:12])
    if magic != b"glTF" or version != 2:
        raise SystemExit("GLB inválido")
    off = 12
    chunks = []
    while off < len(data):
        clen, ctype = struct.unpack("<I4s", data[off : off + 8])
        chunks.append([ctype, bytearray(data[off + 8 : off + 8 + clen])])
        off += 8 + clen
    j = json.loads(bytes(chunks[0][1]))
    bin_data = chunks[1][1]
    before_total = len(data)
    old_views = []
    for bv in j["bufferViews"]:
        o = bv.get("byteOffset", 0)
        old_views.append((o, bv.get("byteLength", 0)))
    replacements = {}
    for im in j.get("images", []):
        if im.get("mimeType") != "image/jpeg":
            continue
        bv_idx = im.get("bufferView")
        if bv_idx is None:
            continue
        name = im.get("name", "")
        max_size, quality = RULES.get(name, (None, 86))
        o, l = old_views[bv_idx]
        raw = bytes(bin_data[o : o + l])
        img = Image.open(io.BytesIO(raw)).convert("RGB")
        ow, oh = img.size
        if max_size and max(img.size) > max_size:
            scale = max_size / max(img.size)
            img = img.resize((max(1, round(ow * scale)), max(1, round(oh * scale))), Image.LANCZOS)
        out = io.BytesIO()
        img.save(out, format="JPEG", quality=quality, optimize=True, progressive=False)
        new_raw = out.getvalue()
        replacements[bv_idx] = new_raw
        print(f"  img {name:14} {ow}x{oh} {len(raw)//1024}KB -> {img.size[0]}x{img.size[1]} {len(new_raw)//1024}KB")
    new_bin = bytearray()
    for idx, bv in enumerate(j["bufferViews"]):
        while len(new_bin) % 4:
            new_bin.append(0)
        o, l = old_views[idx]
        raw = replacements.get(idx, bytes(bin_data[o : o + l]))
        bv["byteOffset"] = len(new_bin)
        bv["byteLength"] = len(raw)
        new_bin.extend(raw)
    j["buffers"][0]["byteLength"] = len(new_bin)
    jbytes = bytearray(json.dumps(j, separators=(",", ":")).encode("utf-8"))
    while len(jbytes) % 4:
        jbytes.append(0x20)
    while len(new_bin) % 4:
        new_bin.append(0)
    total = 12 + 8 + len(jbytes) + 8 + len(new_bin)
    out_glb = bytearray()
    out_glb += struct.pack("<4sII", b"glTF", 2, total)
    out_glb += struct.pack("<I4s", len(jbytes), b"JSON") + jbytes
    out_glb += struct.pack("<I4s", len(new_bin), b"BIN\x00") + new_bin
    open(path, "wb").write(out_glb)
    print(f"F6 TEXTURES: {before_total} -> {len(out_glb)} bytes ({before_total - len(out_glb)} saved)")


if __name__ == "__main__":
    optimize(sys.argv[1])
