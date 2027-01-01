#!/usr/bin/env python3
"""Evalúa en el GLB (skinning real) la pose de dormir y sus contactos.

Uso: python3 glb_pose_report.py [ruta.glb]
Imprime poses clave (sleep_loop/enter/wake, stand_idle) con contactos por parte,
yaw del cuerpo y altura de la cabeza.
"""

import json
import math
import struct
import sys

import numpy as np


def load_glb(path):
    data = open(path, "rb").read()
    magic, ver, length = struct.unpack_from("<III", data, 0)
    off = 12
    chunks = {}
    while off < length:
        clen, ctype = struct.unpack_from("<II", data, off)
        off += 8
        chunks[ctype] = chunks.get(ctype, b"") + data[off : off + clen]
        off += clen
    return json.loads(chunks[0x4E4F534A]), chunks[0x004E4942]


class Glb:
    def __init__(self, path):
        self.j, self.bin = load_glb(path)
        self.nodes = self.j["nodes"]
        self.parent = {}
        scene = self.j.get("scenes", [{}])[0]
        self._reg(scene.get("nodes", []))
        skin = self.j["skins"][0]
        self.joints = skin["joints"]
        self.ibm = self._acc(skin["inverseBindMatrices"])
        self.jn = [self.nodes[i].get("name", "?") for i in self.joints]
        self.name2idx = {n.get("name", "?"): i for i, n in enumerate(self.nodes)}
        self.anims = {a.get("name"): a for a in self.j["animations"]}
        self._mesh_cache = {}

    def _reg(self, roots):
        def go(i, p):
            self.parent[i] = p
            for c in self.nodes[i].get("children", []):
                go(c, i)

        for r in roots:
            go(r, None)

    def _acc(self, iv, flat=False):
        a = self.j["accessors"][iv]
        bv = self.j["bufferViews"][a["bufferView"]]
        base = bv.get("byteOffset", 0) + a.get("byteOffset", 0)
        ct = a["componentType"]
        fmtc = {5120: "b", 5121: "B", 5122: "h", 5123: "H", 5125: "I", 5126: "f"}[ct]
        ncomp = {"SCALAR": 1, "VEC2": 2, "VEC3": 3, "VEC4": 4, "MAT4": 16}[a["type"]]
        vals = np.frombuffer(
            self.bin, dtype=np.dtype(fmtc), count=a["count"] * ncomp, offset=base
        ).astype(np.float64)
        if a.get("normalized"):
            vals = vals / {5120: 127.0, 5121: 255.0, 5122: 32767.0, 5123: 65535.0}[ct]
        if flat:
            return vals
        m = vals.reshape(a["count"], ncomp)
        if a["type"] == "MAT4":
            m = m.reshape(-1, 4, 4).transpose(0, 2, 1)
        return m

    @staticmethod
    def quat_mat(q):
        x, y, z, w = [float(v) for v in q]
        n = math.sqrt(x * x + y * y + z * z + w * w)
        if n < 1e-12:
            return np.eye(4)
        x, y, z, w = x / n, y / n, z / n, w / n
        return np.array(
            [
                [1 - 2 * (y * y + z * z), 2 * (x * y - z * w), 2 * (x * z + y * w), 0],
                [2 * (x * y + z * w), 1 - 2 * (x * x + z * z), 2 * (y * z - x * w), 0],
                [2 * (x * z - y * w), 2 * (y * z + x * w), 1 - 2 * (x * x + y * y), 0],
                [0, 0, 0, 1],
            ]
        )

    def anim_vals(self, aname, t):
        a = self.anims.get(aname)
        if a is None:
            raise KeyError(aname)
        out = {}
        for ch in a["channels"]:
            tg = ch["target"]
            smp = a["samplers"][ch["sampler"]]
            times = self._acc(smp["input"], flat=True)
            vals = self._acc(smp["output"])
            idx = int(np.searchsorted(times, t, side="right") - 1)
            idx = max(0, min(idx, len(times) - 1))
            if smp.get("interpolation") == "CUBICSPLINE":
                v = vals[idx * 3 + 1]
            elif idx + 1 < len(times) and times[idx] < t:
                t0, t1 = times[idx], times[idx + 1]
                f = (t - t0) / (t1 - t0) if t1 > t0 else 0.0
                v = vals[idx] * (1 - f) + vals[idx + 1] * f
            else:
                v = vals[idx]
            out[(tg["node"], tg["path"])] = v
        return out

    def world_mats(self, anim):
        W = {}

        def comp(i):
            if i in W:
                return W[i]
            n = self.nodes[i]
            t = list(n.get("translation", [0, 0, 0]))
            r = list(n.get("rotation", [0, 0, 0, 1]))
            s = list(n.get("scale", [1, 1, 1]))
            if (i, "translation") in anim:
                t = list(anim[(i, "translation")])
            if (i, "rotation") in anim:
                r = list(anim[(i, "rotation")])
            if (i, "scale") in anim:
                s = list(anim[(i, "scale")])
            M = self.quat_mat(r)
            M[:3, :3] = M[:3, :3] * np.array(s)
            M[:3, 3] = t
            p = self.parent.get(i)
            if p is not None:
                M = comp(p) @ M
            W[i] = M
            return M

        for i in range(len(self.nodes)):
            if i in self.parent:
                comp(i)
        return W

    def prims(self):
        if self._mesh_cache:
            return self._mesh_cache
        mesh_node = {}
        for n in self.nodes:
            if "mesh" in n and n.get("name"):
                mesh_node[n["mesh"]] = n["name"]
        for mi, m in enumerate(self.j["meshes"]):
            for prim in m["primitives"]:
                if "JOINTS_0" not in prim["attributes"]:
                    continue
                self._mesh_cache.setdefault(mesh_node.get(mi, f"mesh{mi}"), []).append(
                    (
                        self._acc(prim["attributes"]["POSITION"]),
                        self._acc(prim["attributes"]["JOINTS_0"]).astype(int),
                        self._acc(prim["attributes"]["WEIGHTS_0"]),
                    )
                )
        return self._mesh_cache

    def evaluate(self, aname, t):
        """Devuelve {mesh_name: (n,3) coords glTF (x, y=arriba, z)} + posiciones de joints."""
        anim = self.anim_vals(aname, t)
        W = self.world_mats(anim)
        JM = [W[ni] @ self.ibm[k] for k, ni in enumerate(self.joints)]
        jp = {
            self.jn[k]: (W[self.joints[k]] @ np.array([0, 0, 0, 1.0]))[:3]
            for k in range(len(self.joints))
        }
        out = {}
        for nm, prims in self.prims().items():
            chunks = []
            for pos, J, Wt in prims:
                Wt = Wt / np.clip(Wt.sum(axis=1, keepdims=True), 1e-8, None)
                h = np.concatenate([pos, np.ones((len(pos), 1))], axis=1)
                sk = np.zeros_like(pos)
                for c in range(4):
                    vm = np.stack([JM[jc] for jc in J[:, c]])
                    sk += np.einsum("bij,bj->bi", vm, h)[:, :3] * Wt[:, c][:, None]
                chunks.append(sk)
            out[nm] = np.concatenate(chunks, axis=0)
        return out, jp


def min_y(pts):
    return float(pts[:, 1].min())


def crown_split(g, mesh):
    """Divide vértices de una malla por joint dominante (para partes de pata)."""
    res = {}
    for pos, J, Wt in g.prims()[mesh]:
        dom = J[np.arange(len(pos)), np.argmax(Wt, axis=1)]
        for j, nm in enumerate(g.jn):
            if (
                nm
                in (
                    "hand_L",
                    "finger_L",
                    "finger_L_in",
                    "finger_L_out",
                    "hand_R",
                    "finger_R",
                    "finger_R_in",
                    "finger_R_out",
                    "foot_L",
                    "toe_L",
                    "toe_L_in",
                    "toe_L_out",
                    "foot_R",
                    "toe_R",
                    "toe_R_in",
                    "toe_R_out",
                    "hips",
                    "spine_01",
                    "spine_02",
                    "chest",
                )
                or True
            ):
                pass
    return res


def report(g, aname, t):
    meshes, jp = g.evaluate(aname, t)

    # regiones (por convención de mallas)
    def paw_min(mesh):
        return min_y(meshes[mesh])

    body = meshes["PipV5_Torso"]
    hips = jp["hips"]
    chest = jp["chest"]
    head = jp["head"]
    v = chest - hips
    yaw = math.degrees(
        math.atan2(v[0], -v[2])
    )  # glTF: x, z(adelante=-z) -> yaw respecto a -Z
    hp = meshes["PipV4_Head"]
    # cabeza-patas: distancia mínima (submuestreo)
    paw = np.concatenate(
        [meshes["PipV5_FrontLeg_L"], meshes["PipV5_FrontLeg_R"]], axis=0
    )
    hs = hp[::7]
    dmin = 9.0
    for p in hs[::3]:
        d = np.sqrt(((paw - p) ** 2).sum(axis=1)).min()
        dmin = min(dmin, float(d))
    print(
        f"{aname}@{t:.2f}: torso={min_y(body):.4f} frontL={paw_min('PipV5_FrontLeg_L'):.4f} frontR={paw_min('PipV5_FrontLeg_R'):.4f} "
        f"hindL={paw_min('PipV5_HindLeg_L'):.4f} hindR={paw_min('PipV5_HindLeg_R'):.4f} head={min_y(hp):.4f} "
        f"earL={min_y(meshes['PipV4_Ear_L']):.4f} earR={min_y(meshes['PipV4_Ear_R']):.4f} tail={min_y(meshes['PipV5_Tail']):.4f} "
        f"| yaw={yaw:.1f}° chest-hips=({v[0]:.2f},{v[1]:.2f},{v[2]:.2f}) head_y={head[1]:.3f} d_head_paw={dmin:.3f}"
    )
    allmin = min(min_y(m) for m in meshes.values())
    print(
        f"    min_all={allmin:.4f} head_top={float(hp[:, 1].max()):.2f} orb=({meshes['PipV4_Orb'][:, 0].mean():.2f},{meshes['PipV4_Orb'][:, 1].mean():.2f})"
    )


def main():
    path = (
        sys.argv[1] if len(sys.argv) > 1 else "apps/web/public/pet/pip-baby-v8-rig.glb"
    )
    g = Glb(path)
    report(g, "stand_idle", 0.0)
    for t in (0.0, 1.3, 2.6, 3.9, 5.2):
        report(g, "sleep_loop", t)
    report(g, "sleep_enter", 1.4)
    report(g, "sleep_enter", 2.8)
    report(g, "wake_stretch", 1.37)
    report(g, "wake_stretch", 2.7)


if __name__ == "__main__":
    main()
