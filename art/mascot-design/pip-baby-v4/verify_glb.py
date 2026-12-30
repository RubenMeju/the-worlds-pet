#!/usr/bin/env python3
"""Verifica la validez básica del GLB de Pip V4 (sin dependencias externas)."""

import json
import os
import struct
import sys

path = (
    sys.argv[1]
    if len(sys.argv) > 1
    else os.path.join(os.path.dirname(os.path.abspath(__file__)), "pip_baby_v4.glb")
)
data = open(path, "rb").read()
magic, ver, length = struct.unpack("<4sII", data[:12])
assert magic == b"glTF" and ver == 2 and length == len(data), "cabecera GLB inválida"
off = 12
chunks = []
while off < len(data):
    clen, ctype = struct.unpack("<I4s", data[off : off + 8])
    chunks.append((ctype, data[off + 8 : off + 8 + clen]))
    off += 8 + clen
assert chunks[0][0] == b"JSON" and chunks[1][0] == b"BIN\x00", "chunks GLB inválidos"
j = json.loads(chunks[0][1])
nodes = j.get("nodes", [])
meshes = j.get("meshes", [])
tris = 0
attrs = set()
for m in meshes:
    for pr in m["primitives"]:
        attrs.update(pr["attributes"].keys())
        if "indices" in pr:
            tris += j["accessors"][pr["indices"]]["count"] // 3
names = [n.get("name", "") for n in nodes]
summary = {
    "file": path,
    "bytes": len(data),
    "nodes": len(nodes),
    "meshes": len(meshes),
    "materials": len(j.get("materials", [])),
    "textures": len(j.get("textures", [])),
    "images": [(i.get("name"), i.get("mimeType")) for i in j.get("images", [])],
    "tris": tris,
    "attributes": sorted(attrs),
    "extensionsUsed": j.get("extensionsUsed", []),
    "animations": len(j.get("animations", [])),
    "cameras": len(j.get("cameras", [])),
    "has_lights": "KHR_lights_punctual" in j.get("extensionsUsed", []),
    "has_camera_node": any("camera" in n for n in nodes),
    "has_ghost_cube": any(n in ("Cube", "Cube.001") for n in names),
    "textured_materials": [
        m["name"]
        for m in j.get("materials", [])
        if "baseColorTexture" in m.get("pbrMetallicRoughness", {})
    ],
}
# comprobar que las imágenes JPEG no llevan perfil ICC (Chromium rechaza el de OIIO)
blen = len(chunks[1][1])
bin_data = chunks[1][1]
icc_ok = True
for im in j.get("images", []):
    bv = j["bufferViews"][im["bufferView"]]
    raw = bin_data[bv.get("byteOffset", 0) : bv.get("byteOffset", 0) + bv["byteLength"]]
    if raw[:2] == b"\xff\xd8" and b"ICC_PROFILE" in raw:
        icc_ok = False
summary["images_without_icc"] = icc_ok
summary["valid"] = (
    summary["meshes"] > 0
    and summary["textures"] == 5
    and summary["tris"] > 10000
    and not summary["has_ghost_cube"]
    and not summary["has_camera_node"]
    and not summary["has_lights"]
    and icc_ok
)
print(json.dumps(summary, indent=2, ensure_ascii=False))
sys.exit(0 if summary["valid"] else 1)
