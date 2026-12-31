#!/usr/bin/env python3
"""Genera las texturas locales de Pip V4 (sin IA ni servicios externos).

Salidas en ./textures/:
  head_albedo.png   1024²  peluche lavanda liso + parche facial crema + rubor
  eye_albedo.png     512²  esclerótica / iris violeta oscuro / pupila
  inner_ear.png      512²  interior de oreja coral -> melocotón
  scarf_albedo.png  1024²  punto grueso rayas teal/crema
  scarf_normal.png  1024²  mapa normal del punto (derivado de altura)
  backdrop.png       512²  fondo degradado pastel atardecer
"""

import math
import os
import sys

import numpy as np
from PIL import Image

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import pip_v4_shape as S  # noqa: E402

TEX = os.path.join(HERE, "textures")
os.makedirs(TEX, exist_ok=True)
rng = np.random.default_rng(7)


def smooth_noise(shape, cells, seed=0):
    r = np.random.default_rng(seed)
    g = r.random((cells, cells))
    img = Image.fromarray((g * 255).astype(np.uint8)).resize(
        (shape[1], shape[0]), Image.BICUBIC
    )
    return np.asarray(img).astype(np.float32) / 255.0


def srgb_hex(h):
    h = h.lstrip("#")
    return np.array(
        [int(h[i : i + 2], 16) / 255.0 for i in (0, 2, 4)], dtype=np.float32
    )


def save_rgb(name, arr):
    arr = np.clip(arr, 0.0, 1.0)
    im = Image.fromarray((arr * 255.0 + 0.5).astype(np.uint8), "RGB")
    im.save(os.path.join(TEX, name))
    # Copia JPEG limpia (sin perfil ICC) para que Blender/GLB la incruste tal cual
    # y todos los navegadores puedan decodificarla (Chromium rechaza el ICC de OIIO).
    if name != "backdrop.png":
        jpg_name = os.path.splitext(name)[0] + ".jpg"
        im.save(os.path.join(TEX, jpg_name), "JPEG", quality=92, subsampling=0, optimize=True)
    print("saved", name, arr.shape)


def sstep(e0, e1, val):
    tt = np.clip((val - e0) / (e1 - e0), 0, 1)
    return tt * tt * (3 - 2 * tt)




def periodic_noise(N, cells, seed=0):
    """Ruido periódico (tileable en horizontal y vertical) en [0,1]."""
    r = np.random.default_rng(seed)
    white = r.random((N, N))
    spec = np.fft.rfft2(white)
    fy = np.fft.fftfreq(N)[:, None]
    fx = np.fft.rfftfreq(N)[None, :]
    filt = np.exp(-0.5 * ((fy / (cells / N)) ** 2 + (fx / (cells / N)) ** 2))
    out = np.fft.irfft2(spec * filt, s=(N, N))
    out -= out.min()
    out /= max(out.max(), 1e-6)
    return out.astype(np.float32)


# ------------------------------------------------------------------ cabeza
def make_head():
    N = 1024
    # 1) Evaluar la forma real (pip_v4_shape) en una rejilla 320x320
    C = 320
    rows = np.zeros((C, C, 3), dtype=np.float32)
    mask_c = np.zeros((C, C), dtype=np.float32)
    for iy in range(C):
        v_img = (iy + 0.5) / C
        lat = (0.5 - v_img) * math.pi
        cl, sl = math.cos(lat), math.sin(lat)
        for ix in range(C):
            az = ((ix + 0.5) / C) * 2.0 * math.pi
            dx = math.sin(az) * cl
            dy = -math.cos(az) * cl
            dz = sl
            lx, ly, lz = S.head_local(dx, dy, dz)
            rows[iy, ix] = (lx, ly, lz)
            mask_c[iy, ix] = S.face_mask(lx, ly, lz)

    def upsample(arr):
        # pad horizontal periódico para que la costura u=0/1 sea continua
        pad = 8
        if arr.ndim == 2:
            padded = np.concatenate([arr[:, -pad:], arr, arr[:, :pad]], axis=1)
            big = int(round(N * (arr.shape[1] + 2 * pad) / arr.shape[1]))
            im = Image.fromarray((np.clip(padded, 0, 1) * 255).astype(np.uint8)).resize(
                (big, N), Image.BICUBIC
            )
            a = np.asarray(im).astype(np.float32) / 255.0
            off = int(round(big * pad / (arr.shape[1] + 2 * pad)))
            return a[:, off : off + N]
        out = []
        for c in range(arr.shape[2]):
            a = (arr[..., c] + 3.0) / 6.0
            padded = np.concatenate([a[:, -pad:], a, a[:, :pad]], axis=1)
            big = int(round(N * (a.shape[1] + 2 * pad) / a.shape[1]))
            im = Image.fromarray((np.clip(padded, 0, 1) * 255).astype(np.uint8)).resize(
                (big, N), Image.BICUBIC
            )
            b = np.asarray(im).astype(np.float32) / 255.0
            off = int(round(big * pad / (a.shape[1] + 2 * pad)))
            out.append(b[:, off : off + N] * 6.0 - 3.0)
        return np.stack(out, axis=-1)

    x = upsample(rows[..., 0])
    y = upsample(rows[..., 1])
    z = upsample(rows[..., 2])
    m = np.clip(upsample(mask_c), 0, 1)

    # 2) Colores base (sRGB)
    lav = srgb_hex("#B58FE1")
    lav_dark = srgb_hex("#9F79D3")
    lav_light = srgb_hex("#CBB0F2")
    cream = srgb_hex("#F8DEDA")
    cream_warm = srgb_hex("#F1C8CB")
    blush = srgb_hex("#EC90A8")
    nose_halo = srgb_hex("#F2B6C1")

    # Variación muy sutil (peluche liso, no moteado)
    n1 = periodic_noise(N, 12, 11)
    n2 = periodic_noise(N, 46, 12)
    n3 = periodic_noise(N, 150, 13)
    fine = periodic_noise(N, 260, 14) - 0.5
    detail = 0.26 * (n2 - 0.5) + 0.14 * (n3 - 0.5) + 0.22 * fine

    base = np.broadcast_to(lav[None, None, :], (N, N, 3)).copy()
    base += (lav_light - lav)[None, None, :] * np.clip(n1 - 0.5, 0, 1)[..., None] * 0.5
    base += (lav_dark - lav)[None, None, :] * np.clip(0.5 - n1, 0, 1)[..., None] * 0.4
    base += detail[..., None] * 0.22

    facecol = np.broadcast_to(cream[None, None, :], (N, N, 3)).copy()
    facecol += (cream_warm - cream)[None, None, :] * np.clip(
        0.5 + 1.1 * (n1 - 0.5), 0, 1
    )[..., None]
    facecol += detail[..., None] * 0.16

    col = base * (1.0 - m[..., None]) + facecol * m[..., None]

    # 3) Rubor difuso en mejillas
    t = np.clip((y + 0.02) / (-0.11 + 0.02), 0, 1)
    frontf = t * t * (3 - 2 * t)
    for sx in (-1.0, 1.0):
        rb = np.sqrt(((x - sx * 0.158) / 0.090) ** 2 + ((z + 0.080) / 0.056) ** 2)
        bw = np.clip(1.0 - rb, 0, 1)
        bw = bw * bw * (3 - 2 * bw) * frontf
        col = (
            col * (1 - 0.58 * bw[..., None])
            + blush[None, None, :] * 0.58 * bw[..., None]
        )

    # 4) Halo rosado del hocico
    rn = np.sqrt((x / 0.085) ** 2 + ((z + 0.125) / 0.052) ** 2)
    nw = np.clip(1.0 - rn, 0, 1) ** 1.5 * frontf * 0.32
    col = col * (1 - nw[..., None]) + nose_halo[None, None, :] * nw[..., None]

    # 5) Sombrear ligeramente la nuca
    back = np.clip(y / 0.245, 0, 1)[..., None]
    col = col * (1.0 - 0.12 * back)

    save_rgb("head_albedo.png", col)


# ------------------------------------------------------------------ ojo
def make_eye():
    N = 512
    v, u = np.mgrid[0:N, 0:N].astype(np.float32)
    u = (u + 0.5) / N
    v = (v + 0.5) / N
    lat = (0.5 - v) * math.pi
    az = u * 2.0 * math.pi
    d = np.stack(
        [np.sin(az) * np.cos(lat), -np.cos(az) * np.cos(lat), np.sin(lat)], axis=-1
    )
    front = np.array([0.0, -1.0, 0.0], dtype=np.float32)
    ang = np.degrees(np.arccos(np.clip((d * front).sum(-1), -1, 1)))
    ir = np.arctan2(d[..., 0], -d[..., 1])

    sclera = srgb_hex("#F5F0F8")
    sclera_sh = srgb_hex("#C9C0DD")
    pupil = srgb_hex("#060411")
    pupil_edge = srgb_hex("#140D31")
    iris_mid = srgb_hex("#33258A")
    iris_light = srgb_hex("#5C49BD")
    iris_deep = srgb_hex("#241A63")
    limbal = srgb_hex("#120C2E")

    backsh = sstep(58.0, 110.0, ang)
    col = (
        sclera[None, None, :] * (1 - backsh[..., None])
        + sclera_sh[None, None, :] * backsh[..., None]
    )

    # iris 29..45 grados
    t_iris = np.clip((ang - 30.0) / (49.0 - 30.0), 0, 1)
    fibers = (
        np.sin(ir * 26.0 + np.sin(ir * 7.0) * 1.5) * 0.5
        + np.sin(ir * 53.0 + 1.3) * 0.25
        + 0.5
    )
    inner = iris_deep[None, None, :] * (1 - 0.35 * t_iris[..., None]) + iris_mid[
        None, None, :
    ] * (0.35 * t_iris[..., None])
    lightw = np.clip((t_iris - 0.45) / 0.45, 0, 1) * (0.35 + 0.45 * fibers)
    inner = (
        inner * (1 - lightw[..., None]) + iris_light[None, None, :] * lightw[..., None]
    )
    inner = inner * (0.84 + 0.28 * fibers[..., None])
    limbw = sstep(0.80, 0.98, t_iris)
    inner = (
        inner * (1 - 0.9 * limbw[..., None])
        + limbal[None, None, :] * 0.9 * limbw[..., None]
    )

    iris_m = (ang >= 30.0) & (ang <= 49.0)
    col = np.where(iris_m[..., None], inner, col)
    rim = (ang > 49.0) & (ang < 51.0)
    col = np.where(rim[..., None], col * 0.45, col)

    # pupila 0..29 grados (muy oscura, casi negra con borde violeta)
    tp = np.clip(ang / 30.0, 0, 1)
    pcol = (
        pupil[None, None, :] * (1 - 0.75 * tp[..., None] ** 3)
        + pupil_edge[None, None, :] * 0.75 * tp[..., None] ** 3
    )
    col = np.where((ang < 30.0)[..., None], pcol, col)

    top = np.clip(d[..., 2], 0, 1)
    col = col * (1 - 0.15 * top[..., None] * sstep(40.0, 62.0, ang)[..., None])
    save_rgb("eye_albedo.png", np.clip(col, 0, 1))


# ------------------------------------------------------------------ oreja
def make_inner_ear():
    N = 512
    v, u = np.mgrid[0:N, 0:N].astype(np.float32)
    u = (u + 0.5) / N
    v = (v + 0.5) / N
    cx, cy = 0.50, 0.50
    r = np.sqrt(((u - cx) / 0.50) ** 2 + ((v - cy) / 0.50) ** 2)
    r = np.clip(r, 0, 1.2)
    deep = srgb_hex("#D8566F")
    mid = srgb_hex("#EC8389")
    rim = srgb_hex("#FBC2AE")
    pale = srgb_hex("#FCD6C8")

    col = np.zeros((N, N, 3), dtype=np.float32)
    t1 = sstep(0.0, 0.60, r)
    t2 = sstep(0.52, 0.98, r)
    col[:] = deep
    col = col * (1 - t1[..., None]) + mid[None, None, :] * t1[..., None]
    col = col * (1 - t2[..., None]) + rim[None, None, :] * t2[..., None]
    lightz = np.clip(1.0 - np.abs((u - 0.40) * 1.5 + (v - 0.25) * 0.8), 0, 1) * sstep(
        0.58, 1.0, r
    )
    col = (
        col * (1 - 0.45 * lightz[..., None])
        + pale[None, None, :] * 0.45 * lightz[..., None]
    )
    ang = np.arctan2(v - cy, u - cx)
    folds = np.sin(ang * 9.0) * 0.5 + 0.5
    n = smooth_noise((N, N), 32, 5)
    col = col * (0.96 + 0.04 * folds[..., None] * sstep(0.15, 0.8, r)[..., None])
    col = col * (0.98 + 0.04 * (n[..., None] - 0.5))
    base_sh = sstep(0.72, 1.0, v) * (1 - sstep(0.05, 0.35, np.abs(u - 0.5)))
    col = col * (1 - 0.12 * base_sh[..., None])
    save_rgb("inner_ear.png", col)


# ------------------------------------------------------------------ bufanda
def make_scarf():
    N = 1024
    v, u = np.mgrid[0:N, 0:N].astype(np.float32)
    u = (u + 0.5) / N
    v = (v + 0.5) / N
    teal_mask = ((v * 4.0).astype(np.int32) % 2) == 0
    teal = srgb_hex("#1F879F")
    teal_d = srgb_hex("#14617A")
    cream = srgb_hex("#EFE5C6")
    cream_d = srgb_hex("#CEBF9B")

    Nc, Nr = 14.0, 26.0
    cu = u * Nc
    cv = v * Nr
    uc = cu % 1.0 - 0.5
    vc = cv % 1.0
    vv = (vc + 0.5 * np.abs(uc) * 2.0) % 1.0
    rib = np.cos(uc * math.pi * 2.0) * 0.5 + 0.5
    loop = np.sin(vv * math.pi)
    shift = (np.floor(cu) % 2) * 0.5
    stitch = np.sin(((cv + shift) % 1.0) * math.pi)
    height = 0.52 * rib + 0.30 * loop + 0.22 * stitch
    fuzz = smooth_noise((N, N), 180, 21) - 0.5
    height = np.clip(height + 0.06 * fuzz, 0, 1.4)

    col_teal = teal[None, None, :] * (0.58 + 0.56 * height[..., None])
    col_teal = (
        col_teal * (1 - 0.22 * np.clip(fuzz, 0, 1)[..., None])
        + teal_d[None, None, :] * 0.22 * np.clip(fuzz, 0, 1)[..., None]
    )
    col_cream = cream[None, None, :] * (0.64 + 0.48 * height[..., None])
    col_cream = (
        col_cream * (1 - 0.20 * np.clip(fuzz, 0, 1)[..., None])
        + cream_d[None, None, :] * 0.20 * np.clip(fuzz, 0, 1)[..., None]
    )
    col = np.where(teal_mask[..., None], col_teal, col_cream)
    col = col * (0.86 + 0.20 * height[..., None])
    save_rgb("scarf_albedo.png", col)

    dhdu = (np.roll(height, -1, axis=1) - np.roll(height, 1, axis=1)) * 0.5
    dhdv = (np.roll(height, -1, axis=0) - np.roll(height, 1, axis=0)) * 0.5
    strength = 14.0
    nx = -dhdu * strength
    ny = -dhdv * strength
    nz = np.ones_like(nx)
    ln = np.sqrt(nx * nx + ny * ny + nz * nz)
    normal = np.stack(
        [nx / ln * 0.5 + 0.5, ny / ln * 0.5 + 0.5, nz / ln * 0.5 + 0.5], axis=-1
    )
    save_rgb("scarf_normal.png", normal)


# ------------------------------------------------------------------ fondo
def make_backdrop():
    W = H = 512
    yy = np.linspace(0.0, 1.0, H)[:, None, None]  # (H,1,1)
    stops = [
        (0.0, (0.33, 0.48, 0.86)),
        (0.40, (0.58, 0.57, 0.92)),
        (0.68, (0.88, 0.73, 0.86)),
        (0.86, (0.96, 0.82, 0.78)),
        (1.0, (0.93, 0.82, 0.88)),
    ]
    arr = np.zeros((H, W, 3), dtype=np.float32)
    arr[:] = stops[0][1]
    for i in range(len(stops) - 1):
        p0, c0 = stops[i]
        p1, c1 = stops[i + 1]
        c0 = np.array(c0, dtype=np.float32)
        c1 = np.array(c1, dtype=np.float32)
        t = np.clip((yy - p0) / (p1 - p0), 0, 1)
        t = t * t * (3 - 2 * t)
        seg = yy >= p0
        blended = c0[None, None, :] * (1 - t) + c1[None, None, :] * t
        arr = np.where(seg, blended, arr)
    # gradiente vertical puro (uniforme en horizontal para el ciclorama)
    arr = arr * 0.90
    save_rgb("backdrop.png", arr)


if __name__ == "__main__":
    make_head()
    make_eye()
    make_inner_ear()
    make_scarf()
    make_backdrop()
    print("Texturas V4 listas en", TEX)
