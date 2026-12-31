#!/usr/bin/env python3
"""Pip Bebé V4 — reconstrucción artística de `ejemplo.png` (The World's Pet).

Se ejecuta en el Blender vivo a través de Blender MCP
(`execute_blender_code` -> exec de este archivo). También es reproducible
desde línea de comandos:
    blender -b --python build_pip_baby_v4.py

Crea una escena nueva independiente ("Pip_V4"), guarda
`pip_baby_v4.blend`, exporta `pip_baby_v4.glb` y renderiza las vistas en
`renders/v4/`. Nunca toca V1/V2/V3.

Convenciones: Z arriba, el personaje mira a -Y, izquierda del personaje
(+X, derecha del espectador). Altura sentada (coronilla) ~1.03; con antena
hasta ~1.47.
"""

import math
import os
import sys

import bpy
import bmesh
from mathutils import Vector, Matrix, Quaternion
from mathutils.bvhtree import BVHTree

HERE = (
    os.path.dirname(os.path.abspath(__file__))
    if "__file__" in globals()
    and os.path.isdir(os.path.dirname(os.path.abspath(__file__)))
    else "/home/mejudev/Escritorio/Proyectos/la-mascota-del-mundo/art/mascot-design/pip-baby-v4"
)
if HERE not in sys.path:
    sys.path.insert(0, HERE)
import pip_v4_shape as S  # noqa: E402

TEX = os.path.join(HERE, "textures")
RENDERS = os.path.join(HERE, "renders", "v4")
PREFIX = "PipV4_"
SCENE_NAME = "Pip_V4"

COLLS = {}
HEAD_BVH = None


# ------------------------------------------------------------------ utils
def srgb_lin(c):
    return c / 12.92 if c <= 0.04045 else ((c + 0.055) / 1.055) ** 2.4


def hex_lin(h):
    h = h.lstrip("#")
    rgb = [int(h[i : i + 2], 16) / 255.0 for i in (0, 2, 4)]
    return tuple(srgb_lin(c) for c in rgb)


def hex_srgb(h):
    h = h.lstrip("#")
    return tuple(int(h[i : i + 2], 16) / 255.0 for i in (0, 2, 4))


def smoothstep(e0, e1, x):
    if e0 == e1:
        return 0.0 if x < e0 else 1.0
    t = max(0.0, min(1.0, (x - e0) / (e1 - e0)))
    return t * t * (3.0 - 2.0 * t)


def collection(name):
    if name in COLLS:
        return COLLS[name]
    c = bpy.data.collections.new(name)
    bpy.context.scene.collection.children.link(c)
    COLLS[name] = c
    return c


def link_obj(ob, coll_name):
    coll = collection(coll_name)
    for c in list(ob.users_collection):
        c.objects.unlink(ob)
    coll.objects.link(ob)
    return ob


def select_only(objs):
    bpy.ops.object.select_all(action="DESELECT")
    for ob in objs:
        ob.select_set(True)
    if objs:
        bpy.context.view_layer.objects.active = objs[0]


def apply_mod(ob, mod):
    select_only([ob])
    bpy.ops.object.modifier_apply(modifier=mod.name)


def shade_smooth(ob):
    ob.data.polygons.foreach_set("use_smooth", [True] * len(ob.data.polygons))
    ob.data.update()


def new_scene():
    """Crea una escena limpia sin tocar archivos en disco."""
    scene = bpy.data.scenes.new(SCENE_NAME)
    bpy.context.window.scene = scene
    for s in list(bpy.data.scenes):
        if s != scene:
            bpy.data.scenes.remove(s)
    # limpiar datos huérfanos del archivo vivo anterior
    for _ in range(3):
        bpy.data.orphans_purge(do_local_ids=True, do_linked_ids=True, do_recursive=True)
    world = bpy.data.worlds.new(PREFIX + "World")
    scene.world = world
    scene.render.engine = "BLENDER_EEVEE"
    scene.render.film_transparent = False
    COLLS.clear()
    return scene


# ------------------------------------------------------------------ materiales
def load_image(name, colorspace="sRGB"):
    img = bpy.data.images.load(os.path.join(TEX, name), check_existing=True)
    img.colorspace_settings.name = colorspace
    try:
        if not img.packed_file:
            img.pack()
    except Exception as exc:
        print("pack warning", name, exc)
    return img


def make_material(
    name,
    color="#FFFFFF",
    roughness=0.75,
    metallic=0.0,
    sheen=0.0,
    sheen_rough=0.5,
    subsurface=0.0,
    sss_radius=(1.0, 0.45, 0.35),
    coat=0.0,
    coat_rough=0.05,
    emission=None,
    estr=0.0,
    image=None,
    normal_image=None,
    normal_strength=0.8,
    alpha=1.0,
    bump_noise=None,
):
    m = bpy.data.materials.get(name)
    if m is not None:
        bpy.data.materials.remove(m)
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    nt = m.node_tree
    bsdf = next(n for n in nt.nodes if n.type == "BSDF_PRINCIPLED")

    def setin(key, val):
        if key in bsdf.inputs:
            bsdf.inputs[key].default_value = val

    if isinstance(color, str):
        color = hex_lin(color)
    setin("Base Color", (*color, 1.0))
    setin("Roughness", roughness)
    setin("Metallic", metallic)
    setin("Alpha", alpha)
    if sheen > 0.0:
        setin("Sheen Weight", sheen)
        setin("Sheen Roughness", sheen_rough)
        if "Sheen Tint" in bsdf.inputs:
            bsdf.inputs["Sheen Tint"].default_value = (0.56, 0.48, 0.78, 1.0)
    if subsurface > 0.0:
        setin("Subsurface Weight", subsurface)
        setin("Subsurface Radius", sss_radius)
        setin("Subsurface Scale", 0.06)
    if coat > 0.0:
        setin("Coat Weight", coat)
        setin("Coat Roughness", coat_rough)
    if emission is not None:
        if isinstance(emission, str):
            emission = hex_lin(emission)
        setin("Emission Color", (*emission, 1.0))
        setin("Emission Strength", estr)

    if image is not None:
        tex = nt.nodes.new("ShaderNodeTexImage")
        tex.image = load_image(image)
        tex.location = (-420, 260)
        nt.links.new(tex.outputs["Color"], bsdf.inputs["Base Color"])
    if normal_image is not None:
        ntex = nt.nodes.new("ShaderNodeTexImage")
        ntex.image = load_image(normal_image, "Non-Color")
        ntex.location = (-620, -160)
        nmap = nt.nodes.new("ShaderNodeNormalMap")
        nmap.inputs["Strength"].default_value = normal_strength
        nmap.location = (-300, -160)
        nt.links.new(ntex.outputs["Color"], nmap.inputs["Color"])
        nt.links.new(nmap.outputs["Normal"], bsdf.inputs["Normal"])
    if bump_noise is not None:
        # micro-relieve de peluche (solo render Blender; no viaja al GLB)
        scale, strength = bump_noise
        noise = nt.nodes.new("ShaderNodeTexNoise")
        noise.inputs["Scale"].default_value = scale
        noise.inputs["Detail"].default_value = 4.0
        noise.inputs["Roughness"].default_value = 0.65
        noise.location = (-640, -420)
        bump = nt.nodes.new("ShaderNodeBump")
        bump.inputs["Strength"].default_value = strength
        bump.inputs["Distance"].default_value = 0.006
        bump.location = (-320, -420)
        nt.links.new(noise.outputs["Fac"], bump.inputs["Height"])
        nt.links.new(bump.outputs["Normal"], bsdf.inputs["Normal"])
    if alpha < 1.0:
        try:
            m.surface_render_method = "BLENDED"
        except Exception:
            pass
        m.use_backface_culling = False
    return m


def setup_materials():
    M = {}
    # Peluche lavanda del cuerpo (ligeramente más profundo que la cabeza)
    M["plush_body"] = make_material(
        PREFIX + "Mat_PlushBody",
        "#AA84DB",
        roughness=0.86,
        sheen=0.75,
        sheen_rough=0.55,
        subsurface=0.22,
        sss_radius=(0.9, 0.42, 0.52),
        bump_noise=(190.0, 0.26),
    )
    # Peluche lavanda claro (cabeza con textura pintada, orejas externas, cola)
    M["plush_tail"] = make_material(
        PREFIX + "Mat_PlushTail",
        "#BA96E5",
        roughness=0.86,
        sheen=0.75,
        sheen_rough=0.55,
        subsurface=0.24,
        sss_radius=(0.9, 0.42, 0.52),
        bump_noise=(190.0, 0.26),
    )
    M["head"] = make_material(
        PREFIX + "Mat_Head",
        "#FFFFFF",
        roughness=0.86,
        sheen=0.65,
        sheen_rough=0.55,
        subsurface=0.20,
        sss_radius=(0.95, 0.45, 0.52),
        image="head_albedo.jpg",
        bump_noise=(220.0, 0.20),
    )
    M["ear_out"] = make_material(
        PREFIX + "Mat_EarOuter",
        "#B58EE2",
        roughness=0.86,
        sheen=0.78,
        sheen_rough=0.55,
        subsurface=0.26,
        sss_radius=(0.95, 0.42, 0.50),
        bump_noise=(190.0, 0.24),
    )
    M["ear_in"] = make_material(
        PREFIX + "Mat_EarInner",
        "#FFFFFF",
        roughness=0.72,
        sheen=0.18,
        sheen_rough=0.5,
        subsurface=0.26,
        sss_radius=(1.0, 0.35, 0.30),
        image="inner_ear.jpg",
    )
    M["brow"] = make_material(
        PREFIX + "Mat_Brow",
        "#8C68C0",
        roughness=0.88,
        sheen=0.55,
        subsurface=0.10,
        bump_noise=(260.0, 0.12),
    )
    M["eye"] = make_material(
        PREFIX + "Mat_Eye",
        "#FFFFFF",
        roughness=0.04,
        coat=1.0,
        coat_rough=0.02,
        image="eye_albedo.jpg",
    )
    M["glint"] = make_material(
        PREFIX + "Mat_Glint",
        "#FFFFFF",
        roughness=0.08,
        emission="#FFFFFF",
        estr=1.6,
    )
    M["glint_small"] = make_material(
        PREFIX + "Mat_GlintSmall",
        "#FFFFFF",
        roughness=0.1,
        emission="#FFF4FA",
        estr=1.05,
    )
    M["lid_dark"] = make_material(
        PREFIX + "Mat_LidDark",
        "#180E26",
        roughness=0.42,
        coat=0.25,
        coat_rough=0.2,
        sheen=0.15,
    )
    M["lid_skin"] = make_material(
        PREFIX + "Mat_LidSkin",
        "#BFA0E6",
        roughness=0.85,
        sheen=0.7,
        subsurface=0.22,
        bump_noise=(240.0, 0.12),
    )
    M["lid_lower"] = make_material(
        PREFIX + "Mat_LidLower",
        "#E7C9E2",
        roughness=0.8,
        sheen=0.5,
        subsurface=0.25,
        sss_radius=(1.0, 0.45, 0.4),
    )
    M["nose"] = make_material(
        PREFIX + "Mat_Nose",
        "#E48195",
        roughness=0.32,
        coat=0.25,
        coat_rough=0.15,
        subsurface=0.35,
        sss_radius=(1.0, 0.35, 0.30),
    )
    M["mouth"] = make_material(
        PREFIX + "Mat_Mouth",
        "#4E1623",
        roughness=0.55,
        subsurface=0.10,
        sss_radius=(1.0, 0.25, 0.25),
    )
    M["tongue"] = make_material(
        PREFIX + "Mat_Tongue",
        "#DC6F84",
        roughness=0.30,
        coat=0.20,
        coat_rough=0.2,
        subsurface=0.30,
        sss_radius=(1.0, 0.3, 0.3),
    )
    M["lip"] = make_material(
        PREFIX + "Mat_Lip",
        "#EFCBD8",
        roughness=0.78,
        sheen=0.45,
        subsurface=0.25,
        sss_radius=(1.0, 0.45, 0.4),
    )
    M["scarf"] = make_material(
        PREFIX + "Mat_ScarfKnit",
        "#FFFFFF",
        roughness=0.92,
        sheen=0.55,
        sheen_rough=0.6,
        image="scarf_albedo.jpg",
        normal_image="scarf_normal.jpg",
        normal_strength=1.0,
    )
    M["scarf_teal"] = make_material(
        PREFIX + "Mat_ScarfTealYarn",
        "#2B879D",
        roughness=0.95,
        sheen=0.45,
        sheen_rough=0.6,
        bump_noise=(300.0, 0.14),
    )
    M["orb"] = make_material(
        PREFIX + "Mat_Orb",
        "#FFA23C",
        roughness=0.30,
        coat=0.25,
        coat_rough=0.15,
        emission="#FF6A14",
        estr=1.8,
    )
    M["halo"] = make_material(
        PREFIX + "Mat_OrbHalo",
        "#FFD88A",
        roughness=0.5,
        emission="#FFC66E",
        estr=2.2,
        alpha=0.16,
    )
    M["halo_soft"] = make_material(
        PREFIX + "Mat_OrbHaloSoft",
        "#FFD88A",
        roughness=0.5,
        emission="#FFC66E",
        estr=1.2,
        alpha=0.07,
    )
    M["brow"] = M["brow"]
    return M


# ------------------------------------------------------------------ geometría
def new_mesh_obj(
    name, verts, faces, uvs=None, material=None, coll="02_BODY", smooth=True
):
    mesh = bpy.data.meshes.new(name + "_Mesh")
    mesh.from_pydata(verts, [], faces)
    mesh.validate(verbose=False)
    mesh.update()
    if uvs is not None:
        uv_layer = mesh.uv_layers.new(name="UVMap")
        flat = []
        for pair in uvs:
            flat.extend((float(pair[0]), float(pair[1])))
        uv_layer.data.foreach_set("uv", flat)
    ob = bpy.data.objects.new(name, mesh)
    collection(coll).objects.link(ob)
    if material is not None:
        mesh.materials.append(material)
    if smooth:
        shade_smooth(ob)
    return ob


def parametric_sphere(name, nu, nv, fn, material=None, coll="02_BODY", uv=False):
    """Esfera paramétrica con polos limpios. fn(dx,dy,dz) -> Vector local.
    Si uv=True, mapea u=azimut/2pi (frente en la costura u=0/1) y
    v=latitud normalizada (0 sur, 1 norte)."""
    verts = []
    rows = {}
    for j in range(1, nv):
        lat = -math.pi / 2 + math.pi * j / nv
        cl = math.cos(lat)
        sl = math.sin(lat)
        row = []
        for i in range(nu):
            az = 2 * math.pi * i / nu
            p = fn(math.sin(az) * cl, -math.cos(az) * cl, sl)
            row.append(len(verts))
            verts.append(tuple(p))
        rows[j] = row
    p_south = fn(0.0, 0.0, -1.0)
    p_north = fn(0.0, 0.0, 1.0)
    v_south = len(verts)
    verts.append(tuple(p_south))
    v_north = len(verts)
    verts.append(tuple(p_north))
    faces = []
    uvs = [] if uv else None
    # bandas entre filas
    for j in range(1, nv - 1):
        for i in range(nu):
            i2 = (i + 1) % nu
            a, b = rows[j][i], rows[j][i2]
            c, d = rows[j + 1][i], rows[j + 1][i2]
            # orden para normales hacia fuera
            faces.append((a, d, c, b) if False else (a, b, d, c))
            if uv:
                u0 = i / nu
                u1 = (i + 1) / nu
                v0 = j / nv
                v1 = (j + 1) / nv
                # mismos vértices en el mismo orden que la cara
                for uu, vv in ((u0, v0), (u1, v0), (u1, v1), (u0, v1)):
                    uvs.append((uu, vv))
    # casquetes polares
    for i in range(nu):
        i2 = (i + 1) % nu
        # sur
        faces.append((v_south, rows[1][i], rows[1][i2]))
        if uv:
            u0, u1 = i / nu, (i + 1) / nu
            vv = 1.0 / nv
            for uu, v in ((0.5 * (u0 + u1), 0.0), (u0, vv), (u1, vv)):
                uvs.append((uu, v))
        # norte
        faces.append((v_north, rows[nv - 1][i2], rows[nv - 1][i]))
        if uv:
            u0, u1 = i / nu, (i + 1) / nu
            vv = (nv - 1) / nv
            for uu, v in ((0.5 * (u0 + u1), 1.0), (u1, vv), (u0, vv)):
                uvs.append((uu, v))
    # corregir orientación: comprobar y voltear si hace falta
    ob = new_mesh_obj(name, verts, faces, uvs, material, coll)
    # usar bmesh para recalcular normales hacia fuera
    bm = bmesh.new()
    bm.from_mesh(ob.data)
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    bm.to_mesh(ob.data)
    bm.free()
    ob.data.update()
    shade_smooth(ob)
    return ob


def ellipsoid_verts(center, radii, nu=24, nv=16, rot=None, deform=None):
    """Devuelve lista de vértices de un elipsoide (sin caras)."""
    verts = []
    c = Vector(center)
    for j in range(nv + 1):
        lat = -math.pi / 2 + math.pi * j / nv
        cl = math.cos(lat)
        sl = math.sin(lat)
        for i in range(nu):
            az = 2 * math.pi * i / nu
            d = Vector((math.sin(az) * cl, -math.cos(az) * cl, sl))
            p = Vector((d.x * radii[0], d.y * radii[1], d.z * radii[2]))
            if rot is not None:
                p = rot @ p
            if deform is not None:
                p = deform(p, d)
            verts.append(tuple(c + p))
    return verts


def add_ellipsoid_to_bm(bm, center, radii, nu=24, nv=16, rot=None, deform=None):
    """Añade un elipsoide CERRADO (polos compartidos, agua-tight) a un bmesh."""
    c = Vector(center)

    def v_at(d):
        p = Vector((d.x * radii[0], d.y * radii[1], d.z * radii[2]))
        if rot is not None:
            p = rot @ p
        if deform is not None:
            p = deform(p, d)
        return bm.verts.new(c + p)

    rings = []
    for j in range(1, nv):
        lat = -math.pi / 2 + math.pi * j / nv
        cl, sl = math.cos(lat), math.sin(lat)
        ring = []
        for i in range(nu):
            az = 2 * math.pi * i / nu
            ring.append(v_at(Vector((math.sin(az) * cl, -math.cos(az) * cl, sl))))
        rings.append(ring)
    south = v_at(Vector((0.0, 0.0, -1.0)))
    north = v_at(Vector((0.0, 0.0, 1.0)))
    new_faces = []
    # bandas intermedias
    for j in range(len(rings) - 1):
        r0, r1 = rings[j], rings[j + 1]
        for i in range(nu):
            i2 = (i + 1) % nu
            new_faces.append(bm.faces.new((r0[i], r0[i2], r1[i2], r1[i])))
    # abanicos polares (triángulos, sin vértices duplicados)
    r0 = rings[0]
    for i in range(nu):
        i2 = (i + 1) % nu
        new_faces.append(bm.faces.new((south, r0[i2], r0[i])))
    rl = rings[-1]
    for i in range(nu):
        i2 = (i + 1) % nu
        new_faces.append(bm.faces.new((north, rl[i], rl[i2])))
    return new_faces


def check_watertight(ob, raise_on_fail=True):
    """Comprueba que la malla es cerrada y manifold (sin bordes ni no-manifold)."""
    bm = bmesh.new()
    bm.from_mesh(ob.data)
    boundary = sum(1 for e in bm.edges if e.is_boundary)
    nonman = sum(1 for e in bm.edges if not e.is_manifold)
    bm.free()
    ok = boundary == 0 and nonman == 0
    if not ok and raise_on_fail:
        raise RuntimeError(
            "Malla no cerrada: %s (boundary=%d nonmanifold=%d)" % (ob.name, boundary, nonman)
        )
    return ok


def make_ellipsoid_obj(
    name,
    center,
    radii,
    material=None,
    nu=28,
    nv=18,
    rot=None,
    deform=None,
    coll="02_BODY",
):
    """Objeto elipsoide cerrado y manifold."""
    bm = bmesh.new()
    add_ellipsoid_to_bm(bm, center, radii, nu, nv, rot, deform)
    bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=1e-5)
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    mesh = bpy.data.meshes.new(name + "_Mesh")
    bm.to_mesh(mesh)
    bm.free()
    ob = bpy.data.objects.new(name, mesh)
    collection(coll).objects.link(ob)
    if material:
        mesh.materials.append(material)
    shade_smooth(ob)
    check_watertight(ob)
    return ob


def catmull_rom(points, samples_per=10):
    pts = [Vector(p) for p in points]
    if len(pts) == 2:
        return [pts[0].lerp(pts[1], i / samples_per) for i in range(samples_per + 1)]
    ext = [pts[0] + (pts[0] - pts[1])] + pts + [pts[-1] + (pts[-1] - pts[-2])]
    out = []
    n = len(pts)
    for k in range(n - 1):
        p0, p1, p2, p3 = ext[k], ext[k + 1], ext[k + 2], ext[k + 3]
        for s in range(samples_per):
            t = s / samples_per
            t2, t3 = t * t, t * t * t
            p = 0.5 * (
                (2 * p1)
                + (-p0 + p2) * t
                + (2 * p0 - 5 * p1 + 4 * p2 - p3) * t2
                + (-p0 + 3 * p1 - 3 * p2 + p3) * t3
            )
            out.append(p)
    out.append(pts[-1].copy())
    return out


def interp_scalar(vals, t):
    n = len(vals) - 1
    x = max(0.0, min(1.0, t)) * n
    i = min(int(x), n - 1)
    f = x - i
    f = f * f * (3 - 2 * f)
    return vals[i] * (1 - f) + vals[i + 1] * f


def tube_mesh(
    name,
    points,
    radii,
    radial=14,
    samples_per=10,
    material=None,
    coll="03_SIGNATURE",
    cap_start=True,
    cap_end=True,
    oval=(1.0, 1.0),
    up_hint=(0.0, 0.0, 1.0),
):
    """Tubo orgánico a lo largo de una spline Catmull-Rom con radio variable y
    tapas redondeadas (semiesféricas)."""
    centers = catmull_rom(points, samples_per)
    n = len(centers)
    rads = [interp_scalar(radii, i / (n - 1)) for i in range(n)]
    # tangentes
    tangents = []
    for i in range(n):
        if i == 0:
            t = centers[1] - centers[0]
        elif i == n - 1:
            t = centers[-1] - centers[-2]
        else:
            t = centers[i + 1] - centers[i - 1]
        tangents.append(t.normalized())
    # transporte paralelo de la normal
    up = Vector(up_hint)
    nrm = up - tangents[0] * up.dot(tangents[0])
    if nrm.length < 1e-4:
        alt = Vector((1, 0, 0))
        nrm = alt - tangents[0] * alt.dot(tangents[0])
    nrm.normalize()
    frames = []
    for i in range(n):
        if i > 0:
            axis = tangents[i - 1].cross(tangents[i])
            if axis.length > 1e-6:
                ang = tangents[i - 1].angle(tangents[i])
                q = Quaternion(axis.normalized(), ang)
                nrm = q @ nrm
            nrm = (nrm - tangents[i] * nrm.dot(tangents[i])).normalized()
        binrm = tangents[i].cross(nrm).normalized()
        frames.append((nrm.copy(), binrm))
    rings = []  # (center, tangent, radius, frame)
    # tapa inicial
    if cap_start:
        r0 = rads[0]
        for deg in (65, 40):
            a = math.radians(deg)
            rings.append(
                (
                    centers[0] - tangents[0] * r0 * math.sin(a) * 0.9,
                    rads[0] * math.cos(a),
                    frames[0],
                )
            )
        tip_start = centers[0] - tangents[0] * rads[0] * 0.95
    else:
        tip_start = None
    for i in range(n):
        rings.append((centers[i], rads[i], frames[i]))
    if cap_end:
        r1 = rads[-1]
        for deg in (40, 65):
            a = math.radians(deg)
            rings.append(
                (
                    centers[-1] + tangents[-1] * r1 * math.sin(a) * 0.9,
                    rads[-1] * math.cos(a),
                    frames[-1],
                )
            )
        tip_end = centers[-1] + tangents[-1] * rads[-1] * 0.95
    else:
        tip_end = None

    verts = []
    ring_idx = []
    for c, r, (nr, bn) in rings:
        idx = []
        for j in range(radial):
            ang = 2 * math.pi * j / radial
            p = (
                c
                + nr * (math.cos(ang) * r * oval[0])
                + bn * (math.sin(ang) * r * oval[1])
            )
            idx.append(len(verts))
            verts.append(tuple(p))
        ring_idx.append(idx)
    faces = []
    for k in range(len(ring_idx) - 1):
        a = ring_idx[k]
        b = ring_idx[k + 1]
        for j in range(radial):
            j2 = (j + 1) % radial
            faces.append((a[j], a[j2], b[j2], b[j]))
    if cap_start and tip_start is not None:
        vi = len(verts)
        verts.append(tuple(tip_start))
        a = ring_idx[0]
        for j in range(radial):
            j2 = (j + 1) % radial
            faces.append((vi, a[j2], a[j]))
    if cap_end and tip_end is not None:
        vi = len(verts)
        verts.append(tuple(tip_end))
        b = ring_idx[-1]
        for j in range(radial):
            j2 = (j + 1) % radial
            faces.append((vi, b[j], b[j2]))
    ob = new_mesh_obj(name, verts, faces, None, material, coll)
    bm = bmesh.new()
    bm.from_mesh(ob.data)
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    bm.to_mesh(ob.data)
    bm.free()
    shade_smooth(ob)
    return ob


def join_remesh(
    objs,
    name,
    voxel,
    smooth_iter=6,
    smooth_factor=0.7,
    target_tris=None,
    material=None,
    coll="02_BODY",
):
    select_only(objs)
    bpy.ops.object.join()
    ob = bpy.context.active_object
    ob.name = name
    mod = ob.modifiers.new("VoxelRemesh", "REMESH")
    mod.mode = "VOXEL"
    mod.voxel_size = voxel
    mod.use_smooth_shade = True
    apply_mod(ob, mod)
    sm = ob.modifiers.new("Smooth", "SMOOTH")
    sm.factor = smooth_factor
    sm.iterations = smooth_iter
    apply_mod(ob, sm)
    if target_tris is not None:
        tris = sum(len(p.vertices) - 2 for p in ob.data.polygons)
        if tris > target_tris:
            dec = ob.modifiers.new("Decimate", "DECIMATE")
            dec.ratio = max(0.05, target_tris / tris)
            apply_mod(ob, dec)
    ob.data.materials.clear()
    if material is not None:
        ob.data.materials.append(material)
    shade_smooth(ob)
    link_obj(ob, coll)
    return ob


def dent_grooves(ob, centers, sigma=0.018, depth=0.010, direction=(0.0, 1.0, 0.0)):
    d = Vector(direction).normalized()
    cs = [Vector(c) for c in centers]
    for v in ob.data.vertices:
        g = 0.0
        for c in cs:
            dd = (v.co - c).length
            g = max(g, math.exp(-(dd * dd) / (2 * sigma * sigma)))
        v.co += d * (depth * g)
    ob.data.update()


# ------------------------------------------------------------------ cabeza
def build_head(M):
    global HEAD_BVH
    center = Vector(S.HEAD_CENTER)

    def fn(dx, dy, dz):
        lx, ly, lz = S.head_local(dx, dy, dz)
        return center + Vector((lx, ly, lz))

    head = parametric_sphere(
        PREFIX + "Head", 128, 84, fn, M["head"], "02_BODY", uv=True
    )
    # BVH para colocar rasgos sobre la superficie real
    verts = [head.matrix_world @ v.co for v in head.data.vertices]
    faces = [tuple(p.vertices) for p in head.data.polygons]
    HEAD_BVH = BVHTree.FromPolygons(verts, faces)
    return head


def head_surface_y(x, z, default=-0.25):
    """Intersección del rayo frontal (desde -Y hacia +Y) con la cabeza."""
    if HEAD_BVH is None:
        return default
    hit = HEAD_BVH.ray_cast(Vector((x, -2.0, z)), Vector((0.0, 1.0, 0.0)))
    loc = hit[0]
    if loc is None:
        return default
    return loc.y


# ------------------------------------------------------------------ ojos
def ellipsoid_hit(center, radii, yaw, direction):
    """Punto de la superficie de un elipsoide (con yaw alrededor de Z) en la
    dirección 'direction' desde el centro."""
    c = Vector(center)
    d = Vector(direction).normalized()
    R = Matrix.Rotation(-yaw, 3, "Z")
    dl = R @ d
    denom = math.sqrt(
        (dl.x / radii[0]) ** 2 + (dl.y / radii[1]) ** 2 + (dl.z / radii[2]) ** 2
    )
    t = 1.0 / max(denom, 1e-6)
    local = dl * t
    world = Matrix.Rotation(yaw, 3, "Z") @ local
    return c + world, (Matrix.Rotation(yaw, 3, "Z") @ dl).normalized()


def build_eye(side, tag, M):
    """side=+1 ojo izquierdo del personaje (+X, derecha del espectador)."""
    c = Vector((side * 0.140, -0.152, 0.792))
    radii = (0.095, 0.091, 0.105)
    yaw = math.radians(-8.0 * side)  # leve convergencia hacia la nariz

    def fn(dx, dy, dz):
        p = Vector((dx * radii[0], dy * radii[1], dz * radii[2]))
        p = Matrix.Rotation(yaw, 3, "Z") @ p
        return c + p

    eye = parametric_sphere(PREFIX + "Eye_" + tag, 72, 54, fn, M["eye"], "02_FACE", uv=True)
    eye["eye_center"] = list(c)
    eye["eye_radii"] = list(radii)

    # ---- párpado superior oscuro: arco carnoso pegado al globo ocular
    pts = []
    n = 20
    for k in range(n + 1):
        t = k / n
        psi = math.radians(-112.0 + 224.0 * t)
        sx_ = radii[0] * 1.028
        sz_ = radii[2] * 1.028 * 0.95
        x = side * sx_ * math.sin(psi)
        z = sz_ * math.cos(psi)
        rem = 1.0 - (x / sx_) ** 2 - (z / sz_) ** 2
        y = -radii[1] * 1.028 * math.sqrt(max(0.006, rem)) + 0.001
        pts.append((c.x + x, c.y + y, c.z + z))
    lid_radii = [0.0060 + 0.0175 * math.sin(math.pi * (k / n)) ** 0.55 for k in range(n + 1)]
    tube_mesh(
        PREFIX + "UpperLid_" + tag,
        pts,
        lid_radii,
        radial=12,
        samples_per=3,
        material=M["lid_dark"],
        coll="02_FACE",
        cap_start=True,
        cap_end=True,
        oval=(1.0, 0.85),
    )

    # ---- pliegue de piel lila por encima (semi-integrado en la frente)
    pts2 = []
    for k in range(n + 1):
        t = k / n
        psi = math.radians(-104.0 + 208.0 * t)
        sx_ = radii[0] * 1.14
        sz_ = radii[2] * 1.14 * 0.98
        x = side * sx_ * math.sin(psi)
        z = sz_ * math.cos(psi) + 0.004
        rem = 1.0 - (x / sx_) ** 2 - (z / sz_) ** 2
        y = -radii[1] * 1.00 * math.sqrt(max(0.02, rem)) + 0.006
        pts2.append((c.x + x, c.y + y, c.z + z))
    lid2_radii = [0.0055 + 0.020 * math.sin(math.pi * (k / n)) ** 0.65 for k in range(n + 1)]
    tube_mesh(
        PREFIX + "UpperLidFold_" + tag,
        pts2,
        lid2_radii,
        radial=12,
        samples_per=3,
        material=M["lid_skin"],
        coll="02_FACE",
        cap_start=True,
        cap_end=True,
        oval=(1.0, 0.72),
    )

    # ---- párpado inferior muy sutil, pegado al borde del ojo
    pts3 = []
    m = 14
    for k in range(m + 1):
        t = k / m
        psi = math.radians(210.0 - 60.0 * t)
        sx_ = radii[0] * 1.012
        sz_ = radii[2] * 1.012
        x = side * sx_ * math.sin(psi)
        z = sz_ * math.cos(psi)
        rem = 1.0 - (x / sx_) ** 2 - (z / sz_) ** 2
        y = -radii[1] * 1.012 * math.sqrt(max(0.02, rem)) + 0.003
        pts3.append((c.x + x, c.y + y, c.z + z))
    lid3_radii = [0.003 + 0.0055 * math.sin(math.pi * (k / m)) ** 0.6 for k in range(m + 1)]
    tube_mesh(
        PREFIX + "LowerLid_" + tag,
        pts3,
        lid3_radii,
        radial=10,
        samples_per=3,
        material=M["lid_lower"],
        coll="02_FACE",
        cap_start=True,
        cap_end=True,
    )

    # ---- brillos 3D (doble reflejo del personaje)
    glint_specs = [
        (Vector((-0.34, -1.0, 0.40)), (0.0145, 0.0040, 0.020), M["glint"], PREFIX + "GlintMain_" + tag),
        (Vector((0.30, -1.0, -0.35)), (0.0055, 0.0022, 0.0075), M["glint_small"], PREFIX + "GlintSmall_" + tag),
    ]
    for d, scale, mat, gname in glint_specs:
        dl = Matrix.Rotation(-yaw, 3, "Z") @ d
        denom = math.sqrt(
            (dl.x / radii[0]) ** 2 + (dl.y / radii[1]) ** 2 + (dl.z / radii[2]) ** 2
        )
        lp = dl / denom * 1.006
        wp = c + Matrix.Rotation(yaw, 3, "Z") @ lp
        normal = (
            Matrix.Rotation(yaw, 3, "Z")
            @ Vector((dl.x / radii[0] ** 2, dl.y / radii[1] ** 2, dl.z / radii[2] ** 2))
        ).normalized()
        q = Vector((0.0, -1.0, 0.0)).rotation_difference(normal)
        make_ellipsoid_obj(gname, wp, scale, mat, nu=16, nv=10, rot=q.to_matrix(), coll="02_FACE")
    return eye


def build_brow(side, tag, M):
    sx = side
    pts = []
    base = [
        (sx * 0.078, 0.910),
        (sx * 0.116, 0.934),
        (sx * 0.160, 0.938),
        (sx * 0.198, 0.918),
    ]
    for x, z in base:
        y = head_surface_y(x, z) - 0.003
        pts.append((x, y, z))
    radii = [0.0075, 0.0185, 0.016, 0.007]
    tube_mesh(
        PREFIX + "Brow_" + tag,
        pts,
        radii,
        radial=10,
        samples_per=6,
        material=M["brow"],
        coll="02_FACE",
        cap_start=True,
        cap_end=True,
        oval=(1.0, 0.8),
    )


def build_face(M):
    build_eye(1, "L", M)
    build_eye(-1, "R", M)
    build_brow(1, "L", M)
    build_brow(-1, "R", M)

    # ---- nariz (botón rosa redondeado-triangular)
    nz = 0.740
    ny = head_surface_y(0.0, nz)
    ncenter = Vector((0.0, ny - 0.010, nz))
    nradii = (0.044, 0.032, 0.032)

    def nose_deform(p, d):
        k = 0.60 + 0.40 * smoothstep(-0.034, 0.017, p.z)
        x = p.x * k * (1.0 - 0.12 * smoothstep(0.004, 0.03, p.z) * (1.0 - abs(p.x) / 0.044))
        z = p.z
        y = p.y * (0.85 if p.y > 0 else 1.0)
        z -= 0.004 * math.exp(-((p.x / 0.010) ** 2)) * smoothstep(0.005, 0.03, p.z)
        return Vector((x, y, z))

    make_ellipsoid_obj(
        PREFIX + "Nose", ncenter, nradii, M["nose"], nu=32, nv=20, deform=nose_deform, coll="02_FACE"
    )

    # ---- boca abierta en "D" dulce (cavidad cóncava + labio + lengua)
    mz = 0.674
    mw = 0.154
    nu, nv = 44, 14
    verts = []
    faces = []
    for iv in range(nv + 1):
        v = iv / nv
        for iu in range(nu + 1):
            u = -1.0 + 2.0 * iu / nu
            # extremos redondeados
            xs = math.sin(u * math.pi / 2)
            x = mw * 0.5 * xs
            uabs = abs(u)
            # borde superior: sonrisa suave, comisuras ligeramente elevadas
            z_top = mz + 0.010 - 0.004 * math.exp(-((u / 0.50) ** 2))
            # borde inferior redondeado en "D"
            z_bot = mz + 0.010 - 0.088 * (max(0.0, 1.0 - uabs * uabs) ** 0.58)
            z = z_bot * (1 - v) + z_top * v
            ysurf = head_surface_y(x, z)
            inside = math.sin(math.pi * min(1.0, max(0.0, 0.5 + 0.5 * (1 - uabs)))) ** 0.5
            inside *= math.sin(math.pi * v) ** 0.45
            y = ysurf + 0.007 - 0.016 * inside
            verts.append((x, y, z))
    for iv in range(nv):
        for iu in range(nu):
            a = iv * (nu + 1) + iu
            b = a + 1
            c = a + nu + 2
            d2 = a + nu + 1
            faces.append((a, d2, c, b))
    mouth = new_mesh_obj(PREFIX + "Mouth", verts, faces, None, M["mouth"], "02_FACE")
    bm = bmesh.new()
    bm.from_mesh(mouth.data)
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    bm.to_mesh(mouth.data)
    bm.free()
    if mouth.data.polygons[0].normal.y > 0:
        mouth.data.flip_normals()
    shade_smooth(mouth)

    # labio inferior suave
    lip_pts = []
    for k in range(17):
        u = -0.96 + 1.92 * k / 16
        x = mw * 0.5 * math.sin(u * math.pi / 2)
        uabs = abs(u)
        z = mz + 0.010 - 0.088 * (max(0.0, 1.0 - uabs * uabs) ** 0.58) - 0.005
        ysurf = head_surface_y(x, z)
        lip_pts.append((x, ysurf - 0.005, z))
    lip_radii = [0.0025 + 0.0080 * math.sin(math.pi * k / 16) ** 0.6 for k in range(17)]
    tube_mesh(
        PREFIX + "LowerLip",
        lip_pts,
        lip_radii,
        radial=10,
        samples_per=2,
        material=M["lip"],
        coll="02_FACE",
        cap_start=True,
        cap_end=True,
        oval=(1.0, 0.70),
    )

    # lengua (más ancha, plana y recogida dentro de la boca)
    tz = mz - 0.030
    ty = head_surface_y(0.0, tz)
    make_ellipsoid_obj(
        PREFIX + "Tongue",
        (0.0, ty + 0.004, tz),
        (0.034, 0.013, 0.018),
        M["tongue"],
        nu=24,
        nv=14,
        deform=lambda p, d: Vector((p.x, p.y, p.z * (0.80 if p.z > 0 else 1.0))),
        coll="02_FACE",
    )


# ------------------------------------------------------------------ orejas
def build_ear(side, tag, M):
    """Oreja ancha tipo vela/pétalo, sólida, con cuenca cóncava y panel interior."""
    sx = side
    base = Vector((sx * 0.245, -0.012, 0.872))
    L = 0.515
    W = 0.214
    e_long = Vector((sx * 0.78, -0.060, -0.630)).normalized()
    n_front = Vector((sx * 0.14, -0.97, 0.17)).normalized()
    e_up = n_front.cross(e_long).normalized() * sx
    # asegurar que e_up apunta hacia arriba (z>0)
    if e_up.z < 0:
        e_up = -e_up

    nt, ns = 28, 16
    cup_depth = 0.086
    roll = 0.040

    def centerline(t):
        curve = -0.036 * math.sin(math.pi * t) + 0.060 * smoothstep(0.52, 1.0, t)
        return base + e_long * (t * L) + n_front * curve

    def halfwidth(t):
        return W * max(0.0, math.sin(math.pi * (t**0.80))) ** 0.54

    def thick(t, s):
        return (0.052 + 0.058 * (abs(s) ** 4)) * (
            0.72 + 0.28 * math.sin(math.pi * min(1.0, 0.08 + t * 0.92))
        )

    def front_y(t, s):
        cup = cup_depth * math.sin(math.pi * (0.06 + 0.88 * t)) ** 0.75
        return -cup * (1.0 - s * s) + roll * (s**4)

    verts = []
    v_idx = {}

    def addv(t, s, back):
        c = centerline(t)
        w = halfwidth(t)
        yf = front_y(t, s)
        yy = yf - (thick(t, s) if back else 0.0)
        p = c + e_up * (s * w) + n_front * yy
        idx = len(verts)
        verts.append(tuple(p))
        v_idx[(t, s, back)] = idx
        return idx

    ts = [i / nt for i in range(nt + 1)]
    ss = [-1.0 + 2.0 * j / ns for j in range(ns + 1)]
    # hojas frontal y trasera
    for back in (False, True):
        for t in ts:
            for s in ss:
                addv(t, s, back)
    faces = []
    face_mat = []  # 0 exterior lila, 1 interior rosa
    face_uv = []
    for back in (False, True):
        for it in range(nt):
            for js in range(ns):
                t0, t1 = ts[it], ts[it + 1]
                s0, s1 = ss[js], ss[js + 1]
                a = v_idx[(t0, s0, back)]
                b = v_idx[(t1, s0, back)]
                c = v_idx[(t1, s1, back)]
                d = v_idx[(t0, s1, back)]
                faces.append((a, b, c, d))
                if (
                    (not back)
                    and 0.11 <= (t0 + t1) * 0.5 <= 0.88
                    and abs((s0 + s1) * 0.5) <= 0.84
                ):
                    face_mat.append(1)

                    # UV para textura radial del interior
                    def uv_of(tt, sss):
                        return (0.5 + 0.62 * sss, 0.5 + 0.72 * (tt - 0.49))

                    face_uv.append(
                        [uv_of(t0, s0), uv_of(t1, s0), uv_of(t1, s1), uv_of(t0, s1)]
                    )
                else:
                    face_mat.append(0)
                    face_uv.append([(0.0, 0.0)] * 4)
    # bordes laterales (s=±1) uniendo las dos hojas
    for it in range(nt):
        t0, t1 = ts[it], ts[it + 1]
        for s_edge, flip in ((-1.0, False), (1.0, True)):
            a = v_idx[(t0, s_edge, False)]
            b = v_idx[(t1, s_edge, False)]
            c = v_idx[(t1, s_edge, True)]
            d = v_idx[(t0, s_edge, True)]
            faces.append((a, b, c, d) if not flip else (a, d, c, b))
            face_mat.append(0)
            face_uv.append([(0.0, 0.0)] * 4)
    # extremos (base y punta) uniendo hojas
    for t_edge, flip in ((0.0, False), (1.0, True)):
        for js in range(ns):
            s0, s1 = ss[js], ss[js + 1]
            a = v_idx[(t_edge, s0, False)]
            b = v_idx[(t_edge, s1, False)]
            c = v_idx[(t_edge, s1, True)]
            d = v_idx[(t_edge, s0, True)]
            faces.append((a, b, c, d) if not flip else (a, d, c, b))
            face_mat.append(0)
            face_uv.append([(0.0, 0.0)] * 4)
    flat_uv = [p for quad in face_uv for p in quad]
    mesh = bpy.data.meshes.new(PREFIX + "EarSrc_" + tag + "_Mesh")
    mesh.from_pydata(verts, [], faces)
    mesh.validate(verbose=False)
    mesh.update()
    uv_layer = mesh.uv_layers.new(name="UVMap")
    flat = []
    for pair in flat_uv:
        flat.extend((pair[0], pair[1]))
    uv_layer.data.foreach_set("uv", flat)
    mesh.materials.append(M["ear_out"])
    mesh.materials.append(M["ear_in"])
    for p, mi in zip(mesh.polygons, face_mat):
        p.material_index = mi
    ob = bpy.data.objects.new(PREFIX + "EarSrc_" + tag, mesh)
    collection("03_SIGNATURE").objects.link(ob)
    # fusionar vértices duplicados de punta/base (donde w=0)
    bm = bmesh.new()
    bm.from_mesh(ob.data)
    bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=1e-5)
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    bm.to_mesh(ob.data)
    bm.free()
    shade_smooth(ob)
    # suavizado y volumen orgánico
    sub = ob.modifiers.new("Subsurf", "SUBSURF")
    sub.levels = 1
    sub.render_levels = 1
    apply_mod(ob, sub)
    ob.name = PREFIX + "Ear_" + tag
    return ob


# ------------------------------------------------------------------ antena, orbe, tuft
def build_antenna(M):
    pts = [
        (0.000, 0.030, 0.985),
        (0.000, 0.032, 1.050),
        (0.008, 0.032, 1.135),
        (0.036, 0.028, 1.235),
        (0.086, 0.022, 1.305),
        (0.150, 0.016, 1.335),
        (0.212, 0.010, 1.308),
        (0.250, 0.006, 1.262),
        (0.261, 0.004, 1.222),
    ]
    radii = [0.062, 0.060, 0.056, 0.052, 0.048, 0.045, 0.042, 0.039, 0.036]
    tube_mesh(
        PREFIX + "Antenna",
        pts,
        radii,
        radial=20,
        samples_per=10,
        material=M["ear_out"],
        coll="03_SIGNATURE",
        cap_start=True,
        cap_end=True,
    )
    orb_c = Vector((0.266, 0.002, 1.176))
    orb_r = 0.078
    make_ellipsoid_obj(
        PREFIX + "Orb", orb_c, (orb_r, orb_r, orb_r), M["orb"], nu=40, nv=26, coll="03_SIGNATURE"
    )
    # mechón de pelusa suave en la base de la antena (remolino bajo)
    tufts = [
        [(0.00, 0.03, 0.995), (-0.025, 0.005, 1.022), (-0.070, -0.025, 1.028)],
        [(0.00, 0.03, 0.995), (0.030, 0.008, 1.024), (0.078, -0.012, 1.024)],
        [(0.00, 0.035, 0.995), (-0.030, 0.045, 1.018), (-0.078, 0.060, 1.020)],
        [(0.00, 0.040, 0.992), (0.025, 0.060, 1.016), (0.062, 0.088, 1.018)],
    ]
    for i, tp in enumerate(tufts):
        tube_mesh(
            PREFIX + "CrownTuft%d" % i,
            tp,
            [0.026, 0.019, 0.006],
            radial=10,
            samples_per=6,
            material=M["plush_tail"],
            coll="03_SIGNATURE",
            cap_start=True,
            cap_end=True,
        )


# ------------------------------------------------------------------ cuerpo y extremidades
def build_body(M):
    coll = "02_BODY"
    objs = []

    # Torso en pera: más ancho en caderas, más estrecho en hombros,
    # barriga suave al frente y grupa redondeada atrás.
    def torso_deform(p, d):
        kx = 1.0 + 0.19 * smoothstep(0.14, -0.15, p.z)
        kx *= 1.0 - 0.06 * smoothstep(0.06, 0.25, p.z)
        ky = 1.0 + 0.14 * smoothstep(0.14, -0.15, p.z)
        ky *= 1.0 - 0.05 * smoothstep(0.06, 0.25, p.z)
        x = p.x * kx
        y = p.y * ky
        if p.y < 0:
            # barriga y pecho suavemente hacia delante
            y -= 0.026 * math.exp(-(((p.z + 0.04) / 0.15) ** 2))
            y -= 0.014 * math.exp(-(((p.z - 0.10) / 0.09) ** 2))
        else:
            # grupa/espalda ligeramente hacia atrás para recibir la cola
            y += 0.012 * math.exp(-(((p.z + 0.02) / 0.14) ** 2))
        return Vector((x, y, p.z))

    torso = make_ellipsoid_obj(
        PREFIX + "TorsoSrc",
        (0.0, 0.014, 0.315),
        (0.178, 0.165, 0.255),
        None,
        nu=44,
        nv=30,
        deform=torso_deform,
        coll=coll,
    )
    objs.append(torso)

    # Relleno de grupa: une espalda baja, caderas y raíz de cola.
    rump = make_ellipsoid_obj(
        PREFIX + "RumpSrc",
        (0.0, 0.100, 0.205),
        (0.158, 0.108, 0.120),
        None,
        nu=32,
        nv=22,
        coll=coll,
    )
    objs.append(rump)

    # Base del cuello bajo la bufanda (oculta): continuidad hombros-cabeza.
    neck = make_ellipsoid_obj(
        PREFIX + "NeckBaseSrc",
        (0.0, 0.004, 0.495),
        (0.130, 0.122, 0.100),
        None,
        nu=28,
        nv=18,
        coll=coll,
    )
    objs.append(neck)

    for side, tag in ((1, "L"), (-1, "R")):
        sx = side
        # muslo/cadera
        haunch = make_ellipsoid_obj(
            PREFIX + "HaunchSrc_" + tag,
            (sx * 0.195, 0.030, 0.185),
            (0.130, 0.172, 0.178),
            None,
            nu=32,
            nv=22,
            rot=Matrix.Rotation(math.radians(sx * -8), 3, "Y"),
            coll=coll,
        )
        objs.append(haunch)
        # pie trasero hacia delante, ligeramente abierto
        yaw = math.radians(sx * -11)
        foot_c = Vector((sx * 0.220, -0.105, 0.070))
        foot = make_ellipsoid_obj(
            PREFIX + "HindFootSrc_" + tag,
            foot_c,
            (0.116, 0.185, 0.074),
            None,
            nu=32,
            nv=20,
            rot=Matrix.Rotation(yaw, 3, "Z"),
            deform=lambda p, d: Vector(
                (
                    p.x * (1.0 - 0.12 * smoothstep(0.0, -0.15, p.y)),
                    p.y,
                    p.z * (0.9 if p.z < 0 else 1.0),
                )
            ),
            coll=coll,
        )
        objs.append(foot)
        # deditos traseros (3 bultos)
        for k, off in enumerate((-0.064, 0.0, 0.064)):
            local = Vector((off, -0.170, -0.006))
            local.rotate(Matrix.Rotation(yaw, 3, "Z"))
            tpos = foot_c + local
            toe = make_ellipsoid_obj(
                PREFIX + "HindToeSrc_%s%d" % (tag, k),
                (tpos.x, tpos.y, 0.058),
                (0.043, 0.054, 0.048),
                None,
                nu=20,
                nv=14,
                coll=coll,
            )
            objs.append(toe)

    body = join_remesh(
        objs,
        PREFIX + "Body",
        voxel=0.0105,
        smooth_iter=8,
        smooth_factor=0.78,
        target_tris=18000,
        material=M["plush_body"],
        coll=coll,
    )
    # Verificación obligatoria: el torso debe existir en toda la columna central
    me = body.data
    bands = {
        "lower(0.12-0.22)": (0.12, 0.22),
        "mid(0.24-0.34)": (0.24, 0.34),
        "upper(0.36-0.46)": (0.36, 0.46),
        "top(0.47-0.55)": (0.47, 0.55),
    }
    print("=== BODY WATER+TORS0 CHECK ===", flush=True)
    for label, (zlo, zhi) in bands.items():
        cnt = sum(
            1
            for v in me.vertices
            if abs(v.co.x) < 0.09 and abs(v.co.y) < 0.25 and zlo <= v.co.z <= zhi
        )
        print("  torso band %-18s verts=%d" % (label, cnt), flush=True)
        if cnt < 30:
            raise RuntimeError("Falta el torso en la banda " + label)
    check_watertight(body)
    print("  Body cerrado y con torso en todas las bandas", flush=True)

    # surcos suaves entre deditos de los pies traseros
    for sx in (1, -1):
        yaw = math.radians(sx * -11)
        foot_c = Vector((sx * 0.220, -0.105, 0.070))
        for off in (-0.032, 0.032):
            local = Vector((off, -0.236, -0.010))
            local.rotate(Matrix.Rotation(yaw, 3, "Z"))
            gp = foot_c + local
            dent_grooves(body, [gp], sigma=0.020, depth=0.012, direction=(0.0, 1.0, 0.15))
    return body


def build_front_leg(side, tag, M):
    sx = side
    parts = []
    # brazo/columna gruesa
    pts = [
        (sx * 0.100, -0.050, 0.505),
        (sx * 0.115, -0.110, 0.375),
        (sx * 0.118, -0.168, 0.235),
        (sx * 0.115, -0.198, 0.110),
    ]
    arm = tube_mesh(
        PREFIX + "ArmSrc_" + tag,
        pts,
        [0.080, 0.078, 0.072, 0.070],
        radial=20,
        samples_per=10,
        material=None,
        coll="02_BODY",
        cap_start=True,
        cap_end=True,
    )
    parts.append(arm)
    # mano redonda
    paw_c = Vector((sx * 0.115, -0.228, 0.073))
    paw = make_ellipsoid_obj(
        PREFIX + "PawSrc_" + tag,
        paw_c,
        (0.098, 0.124, 0.074),
        None,
        nu=28,
        nv=18,
        coll="02_BODY",
    )
    parts.append(paw)
    for k, off in enumerate((-0.058, 0.0, 0.058)):
        toe = make_ellipsoid_obj(
            PREFIX + "FrontToeSrc_%s%d" % (tag, k),
            (sx * 0.115 + off, -0.312, 0.060),
            (0.046, 0.058, 0.050),
            None,
            nu=20,
            nv=14,
            coll="02_BODY",
        )
        parts.append(toe)
    leg = join_remesh(
        parts,
        PREFIX + "FrontLeg_" + tag,
        voxel=0.0085,
        smooth_iter=7,
        smooth_factor=0.75,
        target_tris=4200,
        material=M["plush_body"],
        coll="02_BODY",
    )
    for off in (-0.030, 0.030):
        dent_grooves(
            leg,
            [(sx * 0.115 + off, -0.332, 0.052)],
            sigma=0.019,
            depth=0.013,
            direction=(0.0, 1.0, 0.1),
        )
    return leg


def build_tail(M):
    pts = [
        (-0.035, 0.105, 0.195),
        (-0.105, 0.155, 0.175),
        (-0.205, 0.178, 0.200),
        (-0.315, 0.155, 0.265),
        (-0.395, 0.120, 0.350),
        (-0.432, 0.095, 0.428),
        (-0.430, 0.085, 0.485),
    ]
    radii = [0.060, 0.080, 0.100, 0.112, 0.098, 0.064, 0.032]
    tail = tube_mesh(
        PREFIX + "Tail",
        pts,
        radii,
        radial=20,
        samples_per=12,
        material=M["plush_tail"],
        coll="03_SIGNATURE",
        cap_start=True,
        cap_end=True,
        oval=(1.0, 0.88),
    )
    return tail


# ------------------------------------------------------------------ bufanda
def build_scarf_loop(
    name,
    center,
    rx,
    ry,
    r0,
    M,
    phase=0.0,
    tilt=(0.0, 0.0),
    repeat_v=3.0,
    repeat_u=1.5,
    nu=96,
    nv=18,
):
    verts = []
    faces = []
    uvs_per_loop = []
    for i in range(nu):
        th = 2 * math.pi * i / nu
        wob = 0.013 * math.sin(3 * th + phase) + 0.008 * math.sin(5 * th + 1.3 * phase)
        C = Vector(
            (
                center[0] + rx * math.cos(th),
                center[1] + ry * math.sin(th),
                center[2] + tilt[0] * math.cos(th) + tilt[1] * math.sin(th) + wob,
            )
        )
        rad = Vector((math.cos(th) / rx, math.sin(th) / ry, 0.0)).normalized()
        up = Vector((0.0, 0.0, 1.0))
        R = r0 * (
            1.0
            + 0.085 * math.sin(5 * th + phase * 1.9)
            + 0.04 * math.sin(2 * th + phase)
        )
        for j in range(nv):
            ph = 2 * math.pi * j / nv
            # sección ligeramente irregular y con pliegues
            rr = R * (1.0 + 0.05 * math.sin(3 * ph + th * 3.0 + phase))
            P = C + rad * (rr * 1.02 * math.cos(ph)) + up * (rr * 0.80 * math.sin(ph))
            P += rad * (0.006 * math.sin(ph * 2 + th * 5 + phase))
            verts.append(tuple(P))

    def vid(i, j):
        return (i % nu) * nv + (j % nv)

    for i in range(nu):
        for j in range(nv):
            faces.append((vid(i, j), vid(i, j + 1), vid(i + 1, j + 1), vid(i + 1, j)))
            # uv por esquina (continuo a través de la costura)
            uv_a = (repeat_u * (j / nv), repeat_v * (i / nu))
            uv_b = (repeat_u * ((j + 1) / nv), repeat_v * (i / nu))
            uv_c = (repeat_u * ((j + 1) / nv), repeat_v * ((i + 1) / nu))
            uv_d = (repeat_u * (j / nv), repeat_v * ((i + 1) / nu))
            uvs_per_loop.extend([uv_a, uv_b, uv_c, uv_d])
    ob = new_mesh_obj(name, verts, faces, uvs_per_loop, M["scarf"], "04_SCARF")
    bm = bmesh.new()
    bm.from_mesh(ob.data)
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    bm.to_mesh(ob.data)
    bm.free()
    shade_smooth(ob)
    return ob


def build_scarf_end(M):
    path = [
        (0.115, -0.190, 0.496),
        (0.142, -0.222, 0.442),
        (0.166, -0.242, 0.372),
        (0.182, -0.242, 0.300),
        (0.185, -0.228, 0.242),
        (0.184, -0.218, 0.198),
    ]
    centers = catmull_rom(path, samples_per=6)
    nu = len(centers) - 1
    nv = 8
    verts = []
    faces = []
    uvs = []
    for i in range(nu + 1):
        t = i / nu
        C = centers[i]
        if i == 0:
            T = centers[1] - centers[0]
        elif i == nu:
            T = centers[-1] - centers[-2]
        else:
            T = centers[i + 1] - centers[i - 1]
        T.normalize()
        W = T.cross(Vector((0.0, -1.0, 0.0)))
        if W.length < 1e-4:
            W = Vector((1.0, 0.0, 0.0))
        W.normalize()
        Nfront = W.cross(T).normalized()
        if Nfront.y > 0:
            Nfront = -Nfront
        half = 0.075 + 0.005 * math.sin(t * 4.0)  # ligero ensanchamiento
        fold = 0.012 * math.sin(t * 9.0 + 0.4) + 0.008 * math.sin(t * 15.0)
        for j in range(nv + 1):
            s = -1.0 + 2.0 * j / nv
            # borde ondulado suave tipo tela
            edge_wave = 0.004 * math.sin(t * 11.0 + s * 2.0)
            P = C + W * (s * half) + Nfront * (fold * (1.0 - 0.4 * s * s) + edge_wave)
            verts.append(tuple(P))
    for i in range(nu):
        for j in range(nv):
            a = i * (nv + 1) + j
            b = a + 1
            c = a + (nv + 1) + 1
            d = a + (nv + 1)
            faces.append((a, d, c, b))
    for i in range(nu):
        for j in range(nv):
            # uv por esquina: U ancho (0.62), V largo (1.30)
            U0 = 0.62 * (j / nv)
            U1 = 0.62 * ((j + 1) / nv)
            V0 = 1.30 * (i / nu)
            V1 = 1.30 * ((i + 1) / nu)
            # orden de la cara (a, d, c, b) -> (j,i), (j,i+1), (j+1,i+1), (j+1,i)
            uvs.extend([(U0, V0), (U0, V1), (U1, V1), (U1, V0)])
    ribbon = new_mesh_obj(
        PREFIX + "ScarfEndSrc", verts, faces, uvs, M["scarf"], "04_SCARF"
    )
    sol = ribbon.modifiers.new("Solidify", "SOLIDIFY")
    sol.thickness = 0.026
    sol.offset = 0.0
    apply_mod(ribbon, sol)
    sub = ribbon.modifiers.new("Subsurf", "SUBSURF")
    sub.levels = 1
    apply_mod(ribbon, sub)
    shade_smooth(ribbon)
    ribbon.name = PREFIX + "ScarfEnd"

    # flecos teal en el extremo inferior
    last_c = centers[-1]
    T_end = (centers[-1] - centers[-2]).normalized()
    W_end = T_end.cross(Vector((0.0, -1.0, 0.0))).normalized()
    fringes = []
    for k in range(5):
        s = -0.78 + 1.56 * k / 4
        p0 = last_c + W_end * (s * 0.075) - T_end * 0.004
        p1 = p0 + T_end * 0.032 + Vector((0.005 * math.sin(k * 2.1), -0.005, 0.0))
        p2 = p0 + T_end * 0.064 + Vector((0.010 * math.sin(k * 1.7 + 0.5), 0.003, 0.0))
        fr = tube_mesh(
            PREFIX + "ScarfFringe%d" % k,
            [tuple(p0), tuple(p1), tuple(p2)],
            [0.0140, 0.012, 0.0075],
            radial=8,
            samples_per=5,
            material=M["scarf_teal"],
            coll="04_SCARF",
            cap_start=True,
            cap_end=True,
        )
        fringes.append(fr)
    select_only(fringes)
    bpy.ops.object.join()
    fr = bpy.context.active_object
    fr.name = PREFIX + "ScarfFringe"
    shade_smooth(fr)


def build_scarf(M):
    # dos vueltas gruesas alrededor del cuello
    build_scarf_loop(
        PREFIX + "ScarfLoopLow",
        (0.0, 0.010, 0.496),
        rx=0.205,
        ry=0.168,
        r0=0.090,
        M=M,
        phase=0.4,
        tilt=(-0.014, 0.010),
        repeat_v=3.0,
        repeat_u=1.5,
    )
    build_scarf_loop(
        PREFIX + "ScarfLoopUp",
        (0.0, 0.006, 0.548),
        rx=0.195,
        ry=0.158,
        r0=0.080,
        M=M,
        phase=2.1,
        tilt=(0.016, -0.010),
        repeat_v=2.75,
        repeat_u=1.5,
    )
    build_scarf_end(M)


# ------------------------------------------------------------------ estudio / cámara / luces
def point_at(ob, target):
    direction = Vector(target) - ob.location
    ob.rotation_euler = direction.to_track_quat("-Z", "Y").to_euler()


def make_area_light(name, loc, target, energy, color, size):
    data = bpy.data.lights.new(name, "AREA")
    data.energy = energy
    data.color = color
    data.shape = "DISK"
    data.size = size
    ob = bpy.data.objects.new(name, data)
    collection("00_STUDIO").objects.link(ob)
    ob.location = loc
    point_at(ob, target)
    return ob


def build_studio(scene, M):
    # mundo pastel azul-lavanda
    world = scene.world
    world.use_nodes = True
    bg = next(n for n in world.node_tree.nodes if n.type == "BACKGROUND")
    bg.inputs["Color"].default_value = (*hex_lin("#93A9E6"), 1.0)
    bg.inputs["Strength"].default_value = 0.55

    # fondo degradado (plano emisivo detrás)
    img = None
    backdrop_path = os.path.join(TEX, "backdrop.png")
    if os.path.exists(backdrop_path):
        img = load_image("backdrop.png")
    mat_bg = bpy.data.materials.new(PREFIX + "Mat_Backdrop")
    mat_bg.use_nodes = True
    nt = mat_bg.node_tree
    for n in list(nt.nodes):
        if n.type != "OUTPUT_MATERIAL":
            nt.nodes.remove(n)
    out = next(n for n in nt.nodes if n.type == "OUTPUT_MATERIAL")
    em = nt.nodes.new("ShaderNodeEmission")
    em.inputs["Strength"].default_value = 0.95
    if img is not None:
        tx = nt.nodes.new("ShaderNodeTexImage")
        tx.image = img
        nt.links.new(tx.outputs["Color"], em.inputs["Color"])
    else:
        em.inputs["Color"].default_value = (*hex_lin("#A9B9EE"), 1.0)
    nt.links.new(em.outputs["Emission"], out.inputs["Surface"])
    # ciclorama "infinity cove": pared curva que se funde con el suelo (sin horizonte duro)
    segs = 96
    profile = [
        (6.5, 3.40, 1.00),
        (6.5, 1.40, 0.74),
        (6.4, 0.78, 0.56),
        (6.0, 0.30, 0.42),
        (5.0, 0.05, 0.32),
        (3.8, -0.045, 0.23),
        (2.4, -0.05, 0.17),
        (1.6, -0.05, 0.15),
    ]
    cverts = []
    cfaces = []
    cuvs = []
    nprof = len(profile)
    for i in range(segs):
        ang = 2 * math.pi * i / segs
        ca, sa = math.cos(ang), math.sin(ang)
        for (rr, zz, vv) in profile:
            cverts.append((rr * ca, rr * sa, zz))
    for i in range(segs):
        i2 = (i + 1) % segs
        for k in range(nprof - 1):
            a = i * nprof + k
            b = i * nprof + k + 1
            c = i2 * nprof + k + 1
            d = i2 * nprof + k
            cfaces.append((a, d, c, b))
            u0, u1 = i / segs, (i + 1) / segs
            v0, v1 = profile[k][2], profile[k + 1][2]
            cuvs.extend([(u0, v0), (u1, v0), (u1, v1), (u0, v1)])
    cmesh = bpy.data.meshes.new(PREFIX + "BackdropCoveMesh")
    cmesh.from_pydata(cverts, [], cfaces)
    cmesh.update()
    cuv = cmesh.uv_layers.new(name="UVMap")
    flat_uv = [v for pair in cuvs for v in pair]
    cuv.data.foreach_set("uv", flat_uv)
    bgob = bpy.data.objects.new(PREFIX + "Backdrop", cmesh)
    collection("00_STUDIO").objects.link(bgob)
    cmesh.materials.append(mat_bg)
    shade_smooth(bgob)

    # suelo / plataforma
    mat_floor = make_material(PREFIX + "Mat_Floor", "#D0BBE4", roughness=0.72)
    bpy.ops.mesh.primitive_cylinder_add(
        vertices=96, radius=2.05, depth=0.08, location=(0.0, 0.0, -0.04)
    )
    stage = bpy.context.active_object
    stage.name = PREFIX + "Stage"
    try:
        import inspect

        if (
            "vertices"
            in inspect.signature(
                bpy.ops.mesh.primitive_cylinder_add.get_rna_type()
            ).parameters
        ):
            pass
    except Exception:
        pass
    bev = stage.modifiers.new("Bevel", "BEVEL")
    bev.width = 0.035
    bev.segments = 4
    apply_mod(stage, bev)
    shade_smooth(stage)
    stage.data.materials.append(mat_floor)
    link_obj(stage, "00_STUDIO")
    # luces
    make_area_light(
        PREFIX + "KeyWarm",
        (-2.2, -2.8, 3.3),
        (0.0, 0.0, 0.75),
        190.0,
        (1.0, 0.84, 0.72),
        2.4,
    )
    make_area_light(
        PREFIX + "FillCool",
        (2.7, -2.2, 1.9),
        (0.0, 0.0, 0.72),
        52.0,
        (0.66, 0.78, 1.0),
        2.8,
    )
    make_area_light(
        PREFIX + "RimWarm",
        (1.9, 2.5, 2.9),
        (0.0, 0.0, 0.9),
        235.0,
        (1.0, 0.74, 0.48),
        1.8,
    )
    make_area_light(
        PREFIX + "RimCool",
        (-2.2, 2.2, 2.3),
        (0.0, 0.0, 0.8),
        78.0,
        (0.62, 0.72, 1.0),
        2.0,
    )
    # luz puntual cálida del orbe
    odata = bpy.data.lights.new(PREFIX + "OrbLight", "POINT")
    odata.energy = 14.0
    odata.color = (1.0, 0.45, 0.16)
    odata.shadow_soft_size = 0.12
    oob = bpy.data.objects.new(PREFIX + "OrbLight", odata)
    collection("00_STUDIO").objects.link(oob)
    oob.location = (0.266, 0.002, 1.176)

    cam_data = bpy.data.cameras.new(PREFIX + "Camera")
    cam_data.lens = 68.0
    cam_data.sensor_width = 36.0
    cam = bpy.data.objects.new(PREFIX + "Camera", cam_data)
    collection("00_STUDIO").objects.link(cam)
    scene.camera = cam
    return cam


VIEWS = {
    "front": ((0.0, -3.72, 0.78), (0.0, 0.0, 0.735), 68.0),
    "back": ((0.0, 3.95, 0.80), (0.0, 0.02, 0.735), 68.0),
    "side": ((3.95, -0.05, 0.78), (0.0, 0.02, 0.735), 68.0),
    "three_quarter": ((2.25, -3.30, 1.02), (0.0, 0.0, 0.735), 68.0),
    "face": ((0.05, -1.85, 0.86), (0.0, -0.05, 0.845), 72.0),
    "presentation": ((1.25, -3.75, 0.98), (0.0, 0.0, 0.74), 68.0),
}


def set_view(scene, cam, kind):
    loc, target, lens = VIEWS[kind]
    cam.location = loc
    cam.data.lens = lens
    point_at(cam, target)


def setup_render(scene):
    scene.render.engine = "BLENDER_EEVEE"
    try:
        scene.eevee.taa_render_samples = 48
    except Exception:
        pass
    try:
        scene.eevee.use_raytracing = True
    except Exception:
        pass
    scene.render.resolution_x = 1000
    scene.render.resolution_y = 1000
    scene.render.resolution_percentage = 100
    scene.render.image_settings.file_format = "PNG"
    scene.render.image_settings.color_mode = "RGBA"
    try:
        scene.view_settings.view_transform = "Standard"
        scene.view_settings.look = "None"
    except Exception as exc:
        print("VT err", exc)
    scene.view_settings.exposure = -0.05
    scene.render.film_transparent = False
    # bloom suave del orbe vía grupo de composición (Blender 5.3)
    try:
        old = bpy.data.node_groups.get("V4_Comp")
        if old is not None:
            bpy.data.node_groups.remove(old)
        ng = bpy.data.node_groups.new("V4_Comp", "CompositorNodeTree")
        ng.interface.new_socket(name="Image", in_out="OUTPUT", socket_type="NodeSocketColor")
        rl = ng.nodes.new("CompositorNodeRLayers")
        rl.scene = scene
        gl = ng.nodes.new("CompositorNodeGlare")
        gl.inputs["Type"].default_value = "Bloom"
        gl.inputs["Quality"].default_value = "High"
        gl.inputs["Threshold"].default_value = 0.95
        gl.inputs["Smoothness"].default_value = 0.30
        gl.inputs["Strength"].default_value = 0.95
        gl.inputs["Size"].default_value = 0.78
        out = ng.nodes.new("NodeGroupOutput")
        ng.links.new(rl.outputs["Image"], gl.inputs["Image"])
        ng.links.new(gl.outputs["Image"], out.inputs[0])
        scene.compositing_node_group = ng
        scene.render.use_compositing = True
    except Exception as exc:
        print("Bloom setup failed:", repr(exc))


def render_views(
    scene,
    cam,
    views=("front", "back", "side", "three_quarter", "face", "presentation"),
    res=1000,
):
    os.makedirs(RENDERS, exist_ok=True)
    setup_render(scene)
    scene.render.resolution_x = res
    scene.render.resolution_y = res
    for kind in views:
        set_view(scene, cam, kind)
        scene.render.filepath = os.path.join(RENDERS, "pip_v4_%s.png" % kind)
        bpy.ops.render.render(write_still=True)
        print("Rendered", scene.render.filepath, flush=True)


# ------------------------------------------------------------------ export GLB
def export_glb(scene, path):
    creature = []
    for ob in scene.objects:
        if ob.type == "MESH" and ob.name.startswith(PREFIX):
            if any(c.name == "00_STUDIO" for c in ob.users_collection):
                continue
            creature.append(ob)
    select_only(creature)
    bpy.ops.export_scene.gltf(
        filepath=path,
        export_format="GLB",
        use_selection=True,
        export_apply=True,
        export_materials="EXPORT",
        export_animations=False,
        export_cameras=False,
        export_lights=False,
        export_image_format="AUTO",
        export_yup=True,
    )
    print("GLB:", path, os.path.getsize(path), "bytes", flush=True)


# ------------------------------------------------------------------ main
def build_all():
    scene = new_scene()
    M = setup_materials()
    print("STEP head", flush=True)
    build_head(M)
    print("STEP face", flush=True)
    build_face(M)
    print("STEP ears", flush=True)
    build_ear(1, "L", M)
    build_ear(-1, "R", M)
    print("STEP antenna", flush=True)
    build_antenna(M)
    print("STEP body", flush=True)
    build_body(M)
    build_front_leg(1, "L", M)
    build_front_leg(-1, "R", M)
    build_tail(M)
    print("STEP scarf", flush=True)
    build_scarf(M)
    print("STEP studio", flush=True)
    cam = build_studio(scene, M)
    set_view(scene, cam, "front")
    bpy.context.view_layer.update()
    print("=== PIP V4 BUILT ===")
    total_tris = 0
    for ob in scene.objects:
        if (
            ob.type == "MESH"
            and ob.name.startswith(PREFIX)
            and not any(c.name == "00_STUDIO" for c in ob.users_collection)
        ):
            tris = sum(len(p.vertices) - 2 for p in ob.data.polygons)
            total_tris += tris
            print(
                "  %-26s tris=%5d mat=%s"
                % (ob.name, tris, [m.name for m in ob.data.materials if m])
            )
    print("TOTAL TRIS:", total_tris)
    return scene, cam


def main():
    os.makedirs(RENDERS, exist_ok=True)
    scene, cam = build_all()
    blend_path = os.path.join(HERE, "pip_baby_v4.blend")
    # guardar primero para no perder el trabajo
    bpy.ops.wm.save_as_mainfile(filepath=blend_path)
    print("Saved blend:", blend_path)
    render_views(scene, cam)
    export_glb(scene, os.path.join(HERE, "pip_baby_v4.glb"))
    set_view(scene, cam, "front")
    bpy.ops.wm.save_as_mainfile(filepath=blend_path)
    print("DONE V4")


if __name__ == "__main__":
    main()
