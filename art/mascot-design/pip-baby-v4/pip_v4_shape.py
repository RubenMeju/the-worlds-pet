"""Forma matemática compartida de la cabeza de Pip V4 (Python puro, sin bpy).

Se usa tanto para deformar la malla paramétrica de la cabeza en Blender como
para pintar la textura del parche facial en el mismo espacio local, de modo
que el patrón crema/rubor cae exactamente donde debe.
"""

import math

# Radios base de la esfera de la cabeza (espacio local, centro en el origen).
HEAD_RX = 0.345
HEAD_RY = 0.255
HEAD_RZ = 0.272
HEAD_CENTER = (0.0, 0.0, 0.752)  # centro en espacio mundo (frente = -Y)

EYE_X = 0.140
EYE_Z_LOCAL = 0.040
EYE_CENTER_LOCAL = (EYE_X, -0.195, EYE_Z_LOCAL)


def clamp(x, a=0.0, b=1.0):
    return a if x < a else b if x > b else x


def smoothstep(e0, e1, x):
    if e0 == e1:
        return 0.0 if x < e0 else 1.0
    t = clamp((x - e0) / (e1 - e0))
    return t * t * (3.0 - 2.0 * t)


def gauss3(x, y, z, cx, cy, cz, sx, sy, sz):
    dx = (x - cx) / sx
    dy = (y - cy) / sy
    dz = (z - cz) / sz
    return math.exp(-(dx * dx + dy * dy + dz * dz))


def head_local(dx, dy, dz):
    """Toma una dirección unitaria (frente = -Y, arriba = +Z) y devuelve el
    punto local deformado de la cabeza."""
    x = dx * HEAD_RX
    y = dy * HEAD_RY
    z = dz * HEAD_RZ

    # 1) Mejillas llenas: ensancha la mitad inferior de la cara (forma mochi).
    cheek_w = math.exp(-(((z + 0.095) / 0.145) ** 2))
    front_w = 0.55 + 0.45 * smoothstep(0.10, -0.16, y)
    x *= 1.0 + 0.16 * cheek_w * front_w

    # 2) Mofletes locales (bulto redondeado a ambos lados).
    ax = abs(x)
    g = gauss3(ax, y, z, 0.225, -0.100, -0.128, 0.110, 0.124, 0.132)
    x += math.copysign(0.055 * g, x if x != 0 else (1 if dx >= 0 else -1))
    y -= 0.021 * g
    # papada suave (jowl) para la silueta de mochi
    gj = gauss3(ax, y, z, 0.180, -0.110, -0.190, 0.095, 0.112, 0.078)
    x += math.copysign(0.028 * gj, x if x != 0 else (1 if dx >= 0 else -1))
    y -= 0.012 * gj

    # 3) Aplanado suave del plano facial.
    if y < 0.0:
        y *= 0.945

    # 4) Hocico: montículo frontal ancho y bajo, y almohadillas de labio.
    front = smoothstep(0.02, -0.10, dy)
    gm = gauss3(x, 0.0, z, 0.0, 0.0, -0.070, 0.122, 1.0, 0.084) * front
    y -= 0.068 * gm
    x *= 1.0 + 0.065 * gm
    gl = gauss3(abs(x), 0.0, z, 0.050, 0.0, -0.092, 0.050, 1.0, 0.036) * front
    y -= 0.024 * gl

    # 5) Cuencas oculares suaves (los globos oculares se incrustan aquí).
    ge = gauss3(x, y, z, EYE_X, -0.22, EYE_Z_LOCAL, 0.088, 0.18, 0.092)
    ge += gauss3(x, y, z, -EYE_X, -0.22, EYE_Z_LOCAL, 0.088, 0.18, 0.092)
    y += 0.028 * min(ge, 1.0)

    # 6) Ceja/arcada superciliar muy leve.
    gb = gauss3(abs(x), y, z, 0.158, -0.235, 0.142, 0.082, 0.10, 0.046)
    y -= 0.009 * gb

    # 7) Mentón suave y redondeado.
    gc = gauss3(x, y, z, 0.0, -0.10, -0.235, 0.118, 0.13, 0.066) * front
    y -= 0.015 * gc

    return (x, y, z)


def face_mask(x, y, z):
    """Máscara [0,1] del parche crema-rosado sobre el punto local deformado."""
    frontf = smoothstep(-0.02, -0.11, y)
    if frontf <= 0.0:
        return 0.0
    r = math.sqrt((x / 0.215) ** 2 + ((z + 0.020) / 0.245) ** 2)
    m = smoothstep(1.06, 0.48, r)
    for sx in (-1.0, 1.0):
        re = math.sqrt(((x - sx * 0.140) / 0.112) ** 2 + ((z - 0.030) / 0.098) ** 2)
        m = max(m, 0.90 * smoothstep(1.04, 0.55, re))
    rm = math.sqrt((x / 0.176) ** 2 + ((z + 0.162) / 0.108) ** 2)
    m = max(m, 0.94 * smoothstep(1.02, 0.52, rm))
    return clamp(m) * frontf
