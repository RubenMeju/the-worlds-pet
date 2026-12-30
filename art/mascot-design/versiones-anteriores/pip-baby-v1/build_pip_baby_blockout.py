"""
Pip Baby — BLOCKOUT (v1)
THE WORLD'S PET, etapa 1 (bebe). Solo blockout anatomico: sin rig, sin animacion,
sin materiales/texturas definitivos (colores planos provisionales para leer las piezas).

Uso:
  - En el Blender vivo (MCP): exec(open(RUTA).read())  -> crea la escena Pip_Baby
    si ya existe, la elimina y la reconstruye (re-ejecutable, idempotente).
  - Headless, fichero limpio + renders:
      blender -b --python build_pip_baby_blockout.py -- --clean-render
    Guarda pip_baby_blockout.blend junto a la carpeta renders/blockout_v1/.

Convenciones: Z up, el personaje mira hacia -Y, L (izquierda del personaje) = +X.
Altura corporal sentada (sin antena) ~= 1,12 m en unidades de Blender.
"""

import bpy
import math
import os
import sys
from mathutils import Vector, Matrix

PREFIX = "PipBaby_"
SCENE_NAME = "Pip_Baby"


# ---------------------------------------------------------------- utilidades
def v3(p):
    return Vector((float(p[0]), float(p[1]), float(p[2])))


def gauss(v, center, sigma):
    d = (v - center).length
    return math.exp(-(d * d) / (2.0 * sigma * sigma))


def smooth_objs():
    for ob in bpy.context.selected_objects:
        if ob.type == "MESH":
            ob.data.update()
            for p in ob.data.polygons:
                p.use_smooth = True


def select_only(objs):
    bpy.ops.object.select_all(action="DESELECT")
    for ob in objs:
        ob.select_set(True)
    if objs:
        bpy.context.view_layer.objects.active = objs[0]


def apply_transform(ob):
    select_only([ob])
    bpy.ops.object.transform_apply(location=False, rotation=False, scale=True)


def link_to(ob, coll):
    for c in list(ob.users_collection):
        c.objects.unlink(ob)
    coll.objects.link(ob)


def collection(scene, name):
    coll = bpy.data.collections.get(name)
    if coll is None:
        coll = bpy.data.collections.new(name)
        scene.collection.children.link(coll)
    return coll


def mat_prov(name, rgb, rough=0.95, emission=None, estr=0.0, clearcoat=0.0):
    m = bpy.data.materials.get(name)
    if m is None:
        m = bpy.data.materials.new(name)
    m.use_nodes = True
    bsdf = next(n for n in m.node_tree.nodes if n.type == "BSDF_PRINCIPLED")

    def srgb(c):
        return c / 12.92 if c <= 0.04045 else ((c + 0.055) / 1.055) ** 2.4

    lin = tuple(srgb(float(c)) for c in rgb)
    bsdf.inputs["Base Color"].default_value = (*lin, 1.0)
    bsdf.inputs["Roughness"].default_value = rough
    if "Coat Weight" in bsdf.inputs:
        bsdf.inputs["Coat Weight"].default_value = clearcoat
    if emission is not None:
        if "Emission Color" in bsdf.inputs:
            bsdf.inputs["Emission Color"].default_value = (*emission, 1.0)
        elif "Emission" in bsdf.inputs:
            bsdf.inputs["Emission"].default_value = (*emission, 1.0)
        if "Emission Strength" in bsdf.inputs:
            bsdf.inputs["Emission Strength"].default_value = estr
    return m


# updaters de malla desde primitivas deformadas --------------------------------
def deformed_sphere(name, loc, scale, deform=None, seg=56, rings=40):
    bpy.ops.mesh.primitive_uv_sphere_add(
        segments=seg, ring_count=rings, radius=1.0, location=(0, 0, 0)
    )
    ob = bpy.context.active_object
    ob.name = name
    if deform is not None:
        for vert in ob.data.vertices:
            vert.co = deform(Vector(vert.co))
        ob.data.update()
    ob.location = v3(loc)
    ob.scale = v3(scale)
    apply_transform(ob)
    smooth_objs()
    return ob


def join_and_remesh(objects, name, voxel=0.014):
    print("  remesh %s voxel=%.3f parts=%d" % (name, voxel, len(objects)), flush=True)
    select_only(objects)
    bpy.context.view_layer.objects.active = objects[0]
    bpy.ops.object.join()
    ob = bpy.context.active_object
    ob.name = name
    mod = ob.modifiers.new("VoxelUnion", "REMESH")
    mod.mode = "VOXEL"
    mod.voxel_size = voxel
    mod.adaptivity = 0.02
    mod.use_smooth_shade = True
    bpy.ops.object.modifier_apply(modifier=mod.name)
    smooth_objs()
    return ob


# tubo organico a lo largo de una curva catmull-rom -----------------------------
def catmull_rom(points, samples_per=14):
    pts = [v3(p) for p in points]
    ext = [pts[0] * 2 - pts[1]] + pts + [pts[-1] * 2 - pts[-2]]
    out = []
    for i in range(1, len(ext) - 2):
        p0, p1, p2, p3 = ext[i - 1], ext[i], ext[i + 1], ext[i + 2]
        for s in range(samples_per):
            t = s / samples_per
            t2, t3 = t * t, t * t * t
            out.append(
                0.5
                * (
                    (2 * p1)
                    + (-p0 + p2) * t
                    + (2 * p0 - 5 * p1 + 4 * p2 - p3) * t2
                    + (-p0 + 3 * p1 - 3 * p2 + p3) * t3
                )
            )
    out.append(pts[-1])
    return out


def tube_mesh(
    name, points, radii, radial=20, oval=(1.0, 1.0), samples_per=14, cap_round=True
):
    path = catmull_rom(points, samples_per)

    # interpolar radios sobre la longitud del camino
    def radius_at(frac):
        x = frac * (len(radii) - 1)
        i = min(int(x), len(radii) - 2)
        return radii[i] + (radii[i + 1] - radii[i]) * (x - i)

    verts, faces = [], []
    # frame inicial
    tangent = (path[1] - path[0]).normalized()
    nrm = Vector((0, 1, 0))
    if abs(tangent.dot(nrm)) > 0.9:
        nrm = Vector((1, 0, 0))
    nrm = (nrm - tangent * nrm.dot(tangent)).normalized()
    for idx, c in enumerate(path):
        if idx > 0:
            tangent = (path[min(idx + 1, len(path) - 1)] - path[idx - 1]).normalized()
            nrm = (nrm - tangent * nrm.dot(tangent)).normalized()
        binrm = tangent.cross(nrm)
        r = radius_at(idx / (len(path) - 1))
        for j in range(radial):
            a = 2 * math.pi * j / radial
            off = nrm * (math.cos(a) * r * oval[0]) + binrm * (
                math.sin(a) * r * oval[1]
            )
            verts.append(tuple(c + off))
    ring_count = len(path)
    for i in range(ring_count - 1):
        for j in range(radial):
            a = i * radial + j
            b = i * radial + (j + 1) % radial
            faces.append((a, b, b + radial, a + radial))
    # caps cerrados (conicos redondeados): imprescindibles para un solido limpio
    t0 = (path[1] - path[0]).normalized()
    t1 = (path[-1] - path[-2]).normalized()
    start_c = len(verts)
    verts.append(tuple(path[0] - t0 * radius_at(0.0) * 0.85))
    end_c = len(verts)
    verts.append(tuple(path[-1] + t1 * radius_at(1.0) * 0.85))
    last_ring = (ring_count - 1) * radial
    for j in range(radial):
        faces.append((start_c, (j + 1) % radial, j))
        faces.append((end_c, last_ring + j, last_ring + (j + 1) % radial))
    mesh = bpy.data.meshes.new(name + "Mesh")
    mesh.from_pydata(verts, [], faces)
    mesh.update()
    ob = bpy.data.objects.new(name, mesh)
    bpy.context.scene.collection.objects.link(ob)
    smooth_objs()
    return ob


def basis_from_normal(normal, up_hint=Vector((0, 0, 1))):
    z_ax = normal.normalized()
    x_ax = up_hint.cross(z_ax)
    if x_ax.length < 1e-5:
        x_ax = Vector((1, 0, 0))
    x_ax.normalize()
    y_ax = z_ax.cross(x_ax).normalized()
    m = Matrix((x_ax, y_ax, z_ax)).transposed()
    return m.to_4x4()


# ---------------------------------------------------------------- escena
def reset_scene():
    # si Pip_Baby existe (re-ejecucion), pasar a otra escena y borrarla a ella
    existing = bpy.data.scenes.get(SCENE_NAME)
    if existing is not None:
        others = [s for s in bpy.data.scenes if s.name != SCENE_NAME]
        if others and bpy.context.window is not None:
            bpy.context.window.scene = others[0]
        bpy.data.scenes.remove(existing)
    for ob in list(bpy.data.objects):
        if ob.name.startswith(PREFIX):
            bpy.data.objects.remove(ob, do_unlink=True)
    for coll in list(bpy.data.collections):
        if coll.name.startswith("PipBaby"):
            bpy.data.collections.remove(coll)
    for m in list(bpy.data.materials):
        if m.name.startswith("PROV_"):
            bpy.data.materials.remove(m)
    scene = bpy.data.scenes.new(SCENE_NAME)
    if bpy.context.window is not None:
        bpy.context.window.scene = scene
    scene.unit_settings.system = "METRIC"
    scene.unit_settings.scale_length = 1.0
    return scene


def build_studio(scene):
    coll = collection(scene, "PipBaby_STUDIO")
    bpy.ops.mesh.primitive_plane_add(size=30, location=(0, 0, -0.002))
    ground = bpy.context.active_object
    ground.name = PREFIX + "Ground"
    link_to(ground, coll)
    ground.data.materials.append(mat_prov("PROV_Ground", (0.23, 0.24, 0.27), 1.0))

    world = (
        bpy.data.worlds.new("PipBabyWorld")
        if not bpy.data.worlds.get("PipBabyWorld")
        else bpy.data.worlds.get("PipBabyWorld")
    )
    scene.world = world
    world.use_nodes = True
    bg = world.node_tree.nodes["Background"]
    bg.inputs[0].default_value = (0.055, 0.06, 0.075, 1.0)
    bg.inputs[1].default_value = 1.0

    def area_light(name, loc, energy, size, color):
        data = bpy.data.lights.new(name, "AREA")
        data.energy = energy
        data.shape = "DISK"
        data.size = size
        data.color = color
        ob = bpy.data.objects.new(name, data)
        coll.objects.link(ob)
        ob.location = v3(loc)
        direction = Vector((0, 0, 0.65)) - ob.location
        ob.rotation_euler = direction.to_track_quat("-Z", "Y").to_euler()
        return ob

    area_light(PREFIX + "KeyLight", (-2.6, -3.2, 3.4), 900, 3.0, (1.0, 0.96, 0.9))
    area_light(PREFIX + "FillLight", (3.0, -2.4, 1.6), 350, 3.5, (0.85, 0.9, 1.0))
    area_light(PREFIX + "RimLight", (1.5, 3.0, 3.2), 800, 2.5, (0.8, 0.88, 1.0))

    cam_data = bpy.data.cameras.new(PREFIX + "Camera")
    cam_data.lens = 55
    cam = bpy.data.objects.new(PREFIX + "Camera", cam_data)
    coll.objects.link(cam)
    scene.camera = cam
    return cam


# ---------------------------------------------------------------- cuerpo (volumen unico)
def build_body(scene):
    coll = collection(scene, "PipBaby_01_BODY")
    parts = []

    def head_deform(v):
        # mejillas anchas y bajas (simetricas), frente en domo, cara suavemente plana
        side = abs(v.x)
        vx, vy, vz = v.x, v.y, v.z
        cheek = gauss(Vector((side, v.y, v.z)), Vector((0.85, -0.30, -0.45)), 0.55)
        vx *= 1.0 + 0.22 * cheek
        dome = gauss(v, Vector((0, -0.15, 0.9)), 0.75)
        vz += 0.05 * dome
        if v.y < -0.45 and abs(v.z) < 0.75:
            vy += 0.10 * (1.0 - abs(v.z) / 0.75) * (-v.y - 0.45)  # aplana la cara
        chin = gauss(v, Vector((0, -0.35, -0.85)), 0.6)
        vz -= 0.04 * chin
        return Vector((vx, vy, vz))

    def torso_deform(v):
        vx, vy, vz = v.x, v.y, v.z
        taper = 1.0 - 0.30 * max(0.0, vz)  # pera: estrecha hacia el pecho
        vx *= taper
        vy *= 1.0 - 0.18 * max(0.0, vz)
        belly = gauss(v, Vector((0, -1, -0.15)), 0.8)
        vy -= 0.13 * belly  # barriga hacia delante (-Y)
        back = gauss(v, Vector((0, 1, 0.25)), 0.85)
        vy += 0.06 * back
        return Vector((vx, vy, vz))

    # cabeza, cuello, torso, cadera, haunches, hocico y menton
    parts.append(
        deformed_sphere(
            PREFIX + "HeadSrc", (0, 0.0, 0.83), (0.335, 0.295, 0.295), head_deform
        )
    )
    parts.append(
        deformed_sphere(PREFIX + "NeckSrc", (0, 0.03, 0.52), (0.205, 0.185, 0.17))
    )
    parts.append(
        deformed_sphere(
            PREFIX + "TorsoSrc", (0, 0.02, 0.30), (0.295, 0.26, 0.335), torso_deform
        )
    )
    parts.append(
        deformed_sphere(PREFIX + "HipSrc", (0, 0.05, 0.16), (0.30, 0.25, 0.20))
    )
    for s in (-1, 1):
        parts.append(
            deformed_sphere(
                PREFIX + "HaunchSrc", (s * 0.205, 0.07, 0.23), (0.165, 0.20, 0.185)
            )
        )
        parts.append(
            deformed_sphere(
                PREFIX + "ShoulderMoundSrc",
                (s * 0.225, -0.06, 0.46),
                (0.115, 0.13, 0.14),
            )
        )
    parts.append(
        deformed_sphere(
            PREFIX + "MuzzleSrc",
            (0, -0.255, 0.695),
            (0.155, 0.105, 0.115),
            lambda v: Vector((v.x * (1 - 0.15 * max(0.0, v.z)), v.y, v.z)),
        )
    )
    parts.append(
        deformed_sphere(PREFIX + "ChinSrc", (0, -0.13, 0.575), (0.205, 0.185, 0.135))
    )

    body = join_and_remesh(parts, PREFIX + "Body", voxel=0.016)
    # asimetria muy leve (que no parezca un molde perfecto): mejilla izq. un punto mas llena
    for vert in body.data.vertices:
        g = gauss(vert.co, Vector((0.24, -0.20, 0.70)), 0.16)
        vert.co += (
            vert.co.normalized() * 0.0 + Vector((0.004, -0.002, 0.0)) * g * 8.0 * 0.01
        )
    body.data.update()
    body.data.materials.append(mat_prov("PROV_BodyLavender", (0.84, 0.74, 0.93), 0.95))
    link_to(body, coll)
    return body


# ---------------------------------------------------------------- cara (provisional)
def raycast_from(origin, direction, body):
    dg = bpy.context.evaluated_depsgraph_get()
    res = bpy.context.scene.ray_cast(
        dg, v3(origin), v3(direction).normalized(), distance=3.0
    )
    hit, loc, nrm = res[0], res[1], res[2]
    if hit:
        return Vector(loc), Vector(nrm)
    return None, None


def face_point(center, direction, body):
    loc, nrm = raycast_from(
        center + Vector(direction).normalized() * 0.08, direction, body
    )
    if loc is None:
        loc = Vector(center) + Vector(direction).normalized() * 0.30
        nrm = Vector(direction).normalized()
    return loc, nrm


def build_face(scene, body):
    coll = collection(scene, "PipBaby_02_FACE")
    mat_eye = mat_prov("PROV_EyeDark", (0.10, 0.07, 0.20), 0.22, clearcoat=1.0)
    mat_iris = mat_prov("PROV_Iris", (0.23, 0.15, 0.42), 0.25, clearcoat=1.0)
    mat_pupil = mat_prov("PROV_Pupil", (0.03, 0.02, 0.06), 0.2, clearcoat=1.0)
    mat_hi = mat_prov("PROV_Highlight", (1, 1, 1), 0.4, emission=(1, 1, 1), estr=2.0)
    mat_lash = mat_prov("PROV_Lash", (0.16, 0.10, 0.22), 0.6)
    head_c = Vector((0, 0.0, 0.83))
    eyes = {}
    for side, tag in ((1, "L"), (-1, "R")):  # L del personaje = +X
        direction = Vector((side * 0.46, -1.0, 0.10))
        loc, nrm = face_point(head_c, direction, body)
        basis = basis_from_normal(nrm)
        # ojo: esfera oval vertical embebida (base mas hundida: no debe asomar en perfil)
        base = loc - nrm * 0.045
        ob = deformed_sphere(PREFIX + "Eye_" + tag, tuple(base), (0.080, 0.096, 0.052))
        ob.rotation_euler = basis.to_quaternion().to_euler()
        ob.data.materials.append(mat_eye)
        link_to(ob, coll)
        eyes[tag] = (ob, loc, nrm, basis)
        # iris + pupila (capas planas sobre el globo)
        for nm, mat, sc, off in (
            ("Iris", mat_iris, (0.054, 0.068, 0.018), 0.044),
            ("Pupil", mat_pupil, (0.032, 0.044, 0.010), 0.058),
        ):
            piece = deformed_sphere(
                PREFIX + nm + "_" + tag, tuple(base + nrm * off), sc
            )
            piece.rotation_euler = basis.to_quaternion().to_euler()
            piece.data.materials.append(mat)
            link_to(piece, coll)
        # doble brillo provisorio
        for i, (dx, dy, rr) in enumerate(
            ((-0.024, 0.034, 0.016), (0.020, -0.030, 0.010))
        ):
            local = Vector((dx, dy, 0.064))
            pos = base + basis @ local
            hi = deformed_sphere(
                PREFIX + "Highlight%d_%s" % (i, tag),
                tuple(pos),
                (rr, rr * 1.25, rr * 0.5),
            )
            hi.rotation_euler = basis.to_quaternion().to_euler()
            hi.data.materials.append(mat_hi)
            link_to(hi, coll)
        # linea de pestana superior: tubo en arco sobre el borde del ojo
        pts = []
        for k in range(9):
            a = math.radians(14 + k * 19)
            local = Vector((math.cos(a) * 0.079, math.sin(a) * 0.094 + 0.003, 0.056))
            pts.append(tuple(base + basis @ local))
        lash = tube_mesh(
            PREFIX + "Lash_" + tag,
            pts,
            [0.0028, 0.0050, 0.0058, 0.0058, 0.0058, 0.0058, 0.0058, 0.0050, 0.0028],
            radial=10,
            samples_per=4,
        )
        lash.data.materials.append(mat_lash)
        link_to(lash, coll)

    # nariz minima
    loc, nrm = face_point(head_c, Vector((0, -1, -0.28)), body)
    nose = deformed_sphere(
        PREFIX + "Nose", tuple(loc + nrm * 0.004), (0.038, 0.024, 0.022)
    )
    nose.rotation_euler = basis_from_normal(nrm).to_quaternion().to_euler()
    nose.data.materials.append(mat_prov("PROV_Nose", (0.55, 0.33, 0.39), 0.55))
    link_to(nose, coll)

    # boca abierta de sonrisa (provisional)
    loc, nrm = face_point(head_c, Vector((0, -1, -0.62)), body)
    basis = basis_from_normal(nrm)
    mouth = deformed_sphere(
        PREFIX + "MouthOpen", tuple(loc - nrm * 0.004), (0.079, 0.052, 0.020)
    )
    mouth.rotation_euler = basis.to_quaternion().to_euler()
    mouth.data.materials.append(mat_prov("PROV_MouthDark", (0.40, 0.10, 0.16), 0.5))
    link_to(mouth, coll)
    tongue_pos = loc + basis @ Vector((0, -0.027, 0.013))
    tongue = deformed_sphere(
        PREFIX + "Tongue", tuple(tongue_pos), (0.043, 0.026, 0.014)
    )
    tongue.rotation_euler = basis.to_quaternion().to_euler()
    tongue.data.materials.append(mat_prov("PROV_Tongue", (0.90, 0.52, 0.62), 0.45))
    link_to(tongue, coll)
    return eyes


# ---------------------------------------------------------------- orejas
def build_ear_mesh(name, side, length, width, thick, droop, origin, inset=False):
    nu, nv = 18, 9
    verts_top, verts_bot = [], []
    for i in range(nu + 1):
        u = i / nu
        # perfil triangular: ancho maximo hacia la base-tercio, punta afinada y redondeada
        ss = min(1.0, max(0.0, (u - 0.55) / 0.45))
        ss = ss * ss * (3 - 2 * ss)
        wprof = (math.sin(math.pi * (0.12 + 0.55 * u)) ** 0.8) * (1.0 - 0.58 * ss)
        zc = -droop * (u**1.7) + 0.012 * math.sin(u * math.pi)
        yb = 0.055 * (u**2)  # arco hacia atras
        xo = side * (u * length)
        tt = thick * (1 - 0.35 * u)
        for j in range(nv + 1):
            vv = -1 + 2 * j / nv
            z = zc + vv * width * 0.5 * wprof
            y = yb + vv * vv * 0.010  # leve copa
            verts_top.append((xo, y - tt * 0.5 * (1 - vv * vv * 0.4), z))
            verts_bot.append((xo, y + tt * 0.5 * (1 - vv * vv * 0.4), z))
    verts = verts_top + verts_bot
    off = len(verts_top)
    faces = []
    for i in range(nu):
        for j in range(nv):
            a = i * (nv + 1) + j
            b = a + nv + 1
            faces.append((a, b, b + 1, a + 1))  # cara front (-Y)
            faces.append((a + off, a + 1 + off, b + 1 + off, b + off))  # cara back
    # rim completo (perimetro entero: malla cerrada y manifold)
    ring_top = (
        [i * (nv + 1) for i in range(nu + 1)]
        + [(nu * (nv + 1) + j) for j in range(1, nv + 1)]
        + [(i * (nv + 1) + nv) for i in range(nu - 1, -1, -1)]
        + [j for j in range(nv - 1, 0, -1)]
    )
    ring_bot = [r + off for r in ring_top]
    for k in range(len(ring_top)):
        kn = (k + 1) % len(ring_top)
        faces.append((ring_top[k], ring_bot[k], ring_bot[kn], ring_top[kn]))
    mesh = bpy.data.meshes.new(name + "Mesh")
    mesh.from_pydata(verts, [], faces)
    mesh.update()
    ob = bpy.data.objects.new(name, mesh)
    bpy.context.scene.collection.objects.link(ob)
    ob.location = v3(origin)
    # normales correctas para ambos lados
    import bmesh

    bm = bmesh.new()
    bm.from_mesh(mesh)
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    bm.to_mesh(mesh)
    bm.free()
    sub = ob.modifiers.new("Soften", "SUBSURF")
    sub.levels = 1
    sub.render_levels = 2
    bpy.context.view_layer.objects.active = ob
    select_only([ob])
    bpy.ops.object.modifier_apply(modifier=sub.name)
    smooth_objs()
    return ob


def build_ears(scene):
    coll = collection(scene, "PipBaby_03_SIGNATURE")
    mat_body = mat_prov("PROV_BodyLavender", (0.84, 0.74, 0.93), 0.95)
    mat_inner = mat_prov("PROV_InnerEar", (0.95, 0.72, 0.74), 0.85)
    for side, tag in ((1, "L"), (-1, "R")):
        ear = build_ear_mesh(
            PREFIX + "Ear_" + tag,
            side,
            0.47,
            0.30,
            0.055,
            0.27,
            (side * 0.220, 0.015, 1.02),
        )
        ear.data.materials.append(mat_body)
        link_to(ear, coll)
        inner = build_ear_mesh(
            PREFIX + "InnerEar_" + tag,
            side,
            0.30,
            0.16,
            0.010,
            0.13,
            (side * 0.290, -0.020, 1.00),
        )
        inner.data.materials.append(mat_inner)
        link_to(inner, coll)
    return coll


# ---------------------------------------------------------------- antena + orbe, cola
def build_antenna(scene):
    coll = collection(scene, "PipBaby_03_SIGNATURE")
    pts = [
        (0.0, -0.01, 1.04),
        (0.005, -0.025, 1.29),
        (0.09, -0.04, 1.46),
        (0.23, -0.04, 1.50),
        (0.335, -0.03, 1.42),
        (0.355, -0.02, 1.29),
        (0.315, -0.015, 1.20),
        (0.285, -0.015, 1.205),
    ]
    radii = [0.040, 0.034, 0.027, 0.023, 0.020, 0.018, 0.016, 0.015]
    tube = tube_mesh(PREFIX + "Antenna", pts, radii, radial=18, samples_per=12)
    mound = deformed_sphere(
        PREFIX + "AntennaBaseSrc", (0.0, 0.01, 1.06), (0.055, 0.055, 0.045)
    )
    tip_ball = deformed_sphere(
        PREFIX + "AntennaTipSrc", (0.285, -0.015, 1.205), (0.022, 0.022, 0.022)
    )
    ant = join_and_remesh([tube, mound, tip_ball], PREFIX + "Antenna", voxel=0.009)
    ant.data.materials.append(mat_prov("PROV_BodyLavender", (0.84, 0.74, 0.93), 0.95))
    link_to(ant, coll)
    orb = deformed_sphere(
        PREFIX + "Orb", (0.305, -0.02, 1.265), (0.082, 0.082, 0.082), seg=48, rings=36
    )
    orb.data.materials.append(
        mat_prov(
            "PROV_OrbGold",
            (1.0, 0.78, 0.32),
            0.35,
            emission=(1.0, 0.72, 0.25),
            estr=1.6,
            clearcoat=0.6,
        )
    )
    link_to(orb, coll)
    # puntito de luz local en escena (solo para revision; no forma parte del personaje)
    data = bpy.data.lights.new(PREFIX + "OrbLight", "POINT")
    data.energy = 2.2
    data.color = (1.0, 0.75, 0.35)
    data.shadow_soft_size = 0.09
    lo = bpy.data.objects.new(PREFIX + "OrbLight", data)
    lo.location = (0.305, -0.05, 1.265)
    coll.objects.link(lo)
    return ant


def build_tail(scene):
    coll = collection(scene, "PipBaby_03_SIGNATURE")
    pts = [
        (-0.04, 0.24, 0.24),
        (-0.26, 0.31, 0.18),
        (-0.46, 0.27, 0.12),
        (-0.565, 0.13, 0.12),
        (-0.585, -0.02, 0.17),
        (-0.565, -0.06, 0.25),
    ]
    tail = tube_mesh(
        PREFIX + "Tail",
        pts,
        [0.095, 0.088, 0.074, 0.060, 0.048, 0.040],
        radial=22,
        oval=(1.15, 0.9),
        samples_per=14,
    )
    tip = deformed_sphere(
        PREFIX + "TailTipSrc", (-0.565, -0.06, 0.265), (0.045, 0.045, 0.055)
    )
    joined = join_and_remesh([tail, tip], PREFIX + "Tail", voxel=0.011)
    joined.data.materials.append(
        mat_prov("PROV_BodyLavender", (0.84, 0.74, 0.93), 0.95)
    )
    link_to(joined, coll)
    return joined


# ---------------------------------------------------------------- extremidades
def toe_bumps(center, y_front, z, r, tag):
    out = []
    for dx in (-0.045, 0.0, 0.045):
        out.append(
            deformed_sphere(
                PREFIX + tag, (center[0] + dx, y_front, z), (r, r * 1.25, r * 0.9)
            )
        )
    return out


def build_limbs(scene):
    coll = collection(scene, "PipBaby_01_BODY")
    mat = mat_prov("PROV_BodyLavender", (0.84, 0.74, 0.93), 0.95)
    for side, tag in ((1, "L"), (-1, "R")):
        # pata delantera: tubo hombro->muneca + pata ovalada con bultos de dedos
        pts = [
            (side * 0.245, -0.075, 0.50),
            (side * 0.285, -0.145, 0.32),
            (side * 0.265, -0.185, 0.17),
            (side * 0.245, -0.205, 0.10),
        ]
        leg = tube_mesh(
            PREFIX + "FrontLegSrc_" + tag, pts, [0.066, 0.058, 0.052, 0.048], radial=20
        )
        paw = deformed_sphere(
            PREFIX + "FrontPawSrc_" + tag,
            (side * 0.24, -0.255, 0.085),
            (0.078, 0.110, 0.058),
            lambda v: Vector((v.x, v.y - 0.10 * max(0.0, -v.y) ** 2, v.z)),
        )
        parts = [leg, paw] + toe_bumps(
            (side * 0.24, -0.36, 0.075), -0.345, 0.075, 0.040, "FrontToeSrc_" + tag
        )
        fore = join_and_remesh(parts, PREFIX + "FrontLeg_" + tag, voxel=0.010)
        fore.data.materials.append(mat)
        link_to(fore, coll)
        # pie trasero plantigrado con dedos
        foot = deformed_sphere(
            PREFIX + "HindFootSrc_" + tag,
            (side * 0.310, -0.175, 0.085),
            (0.108, 0.175, 0.082),
            lambda v: Vector(
                (v.x * (1 - 0.18 * max(0.0, -v.y)), v.y, v.z - 0.10 * max(0.0, -v.z))
            ),
        )
        parts = [foot] + toe_bumps(
            (side * 0.310, -0.340, 0.070), -0.330, 0.068, 0.047, "HindToeSrc_" + tag
        )
        hind = join_and_remesh(parts, PREFIX + "HindFoot_" + tag, voxel=0.011)
        hind.data.materials.append(mat)
        link_to(hind, coll)


# ---------------------------------------------------------------- bufanda
def scarf_band_materials(mesh, mat_a, mat_b, axis="angle"):
    mesh.materials.append(mat_a)
    mesh.materials.append(mat_b)
    for p in mesh.polygons:
        c = p.center
        if axis == "angle":
            band = int((math.atan2(c.y, c.x) + math.pi) / 0.42) % 2
        else:
            band = int((c.z + 0.6) / 0.11) % 2
        p.material_index = band


def build_scarf(scene):
    coll = collection(scene, "PipBaby_04_SCARF")
    mat_teal = mat_prov("PROV_ScarfTeal", (0.27, 0.70, 0.68), 1.0)
    mat_cream = mat_prov("PROV_ScarfCream", (0.92, 0.97, 0.93), 1.0)
    for idx, (rad, zz, tilt) in enumerate(
        ((0.252, 0.545, 0.16), (0.232, 0.578, -0.04))
    ):
        bpy.ops.mesh.primitive_torus_add(
            major_radius=rad,
            minor_radius=0.064 if idx == 0 else 0.056,
            major_segments=72,
            minor_segments=24,
            location=(0, 0.005, zz),
            rotation=(tilt, 0, 0.12 * idx),
        )
        ring = bpy.context.active_object
        ring.name = PREFIX + "ScarfRing%d" % idx
        ring.scale = (1.10, 0.94, 1.0)
        apply_transform(ring)
        for vert in ring.data.vertices:
            ang = math.atan2(vert.co.y, vert.co.x)
            vert.co.x += 0.006 * math.sin(ang * 7 + idx)
            vert.co.z += (
                0.008 * math.sin(ang * 5 + 1.3 * idx) * (1 if vert.co.y < 0 else 0.4)
            )
        ring.data.update()
        scarf_band_materials(ring.data, mat_teal, mat_cream, "angle")
        smooth_objs()
        link_to(ring, coll)

    # extremo colgante: cinta parametrica siguiendo el pecho
    path = [
        (0.135, -0.275, 0.545),
        (0.165, -0.292, 0.44),
        (0.175, -0.290, 0.345),
        (0.165, -0.270, 0.26),
        (0.15, -0.240, 0.20),
    ]
    width = 0.115
    nu, nv = 24, 6
    centers = catmull_rom(path, 8)
    verts = []
    for i, c in enumerate(centers):
        f = i / (len(centers) - 1)
        twist = 0.10 * math.sin(f * 2.2)
        for j in range(nv + 1):
            vv = -1 + 2 * j / nv
            x = c.x + vv * width * 0.5 * math.cos(twist)
            z = c.z + vv * width * 0.5 * math.sin(twist) * 0.35
            y = c.y - 0.010 * (1 - vv * vv) + 0.006 * math.sin(vv * 5 + f * 9)
            verts.append((x, y, z))
    faces = []
    for i in range(len(centers) - 1):
        for j in range(nv):
            a = i * (nv + 1) + j
            faces.append((a, a + nv + 1, a + nv + 2, a + 1))
    mesh = bpy.data.meshes.new(PREFIX + "ScarfEndMesh")
    mesh.from_pydata(verts, [], faces)
    mesh.update()
    end = bpy.data.objects.new(PREFIX + "ScarfEnd", mesh)
    scene.collection.objects.link(end)
    sol = end.modifiers.new("Grosor", "SOLIDIFY")
    sol.thickness = 0.026
    sol.offset = 0.0
    select_only([end])
    bpy.context.view_layer.objects.active = end
    bpy.ops.object.modifier_apply(modifier=sol.name)
    sub = end.modifiers.new("Suave", "SUBSURF")
    sub.levels = 1
    select_only([end])
    bpy.ops.object.modifier_apply(modifier=sub.name)
    scarf_band_materials(end.data, mat_teal, mat_cream, "z")
    smooth_objs()
    link_to(end, coll)

    # flecos cortos
    last = centers[-1]
    fringe_pts_list = []
    for k in range(5):
        fx = last.x - 0.05 + k * 0.025
        fringe_pts_list.append(
            tube_mesh(
                PREFIX + "FringeSrc%d" % k,
                [
                    (fx, last.y, last.z + 0.01),
                    (fx + 0.004, last.y - 0.004, last.z - 0.055),
                ],
                [0.009, 0.006],
                radial=8,
                samples_per=3,
            )
        )
    # flecos: union simple sin remesh (radios ~ voxel: el remesh los destruiria)
    select_only(fringe_pts_list)
    bpy.context.view_layer.objects.active = fringe_pts_list[0]
    bpy.ops.object.join()
    fringe = bpy.context.active_object
    fringe.name = PREFIX + "ScarfFringe"
    smooth_objs()
    fringe.data.materials.append(mat_teal)
    link_to(fringe, coll)


# ---------------------------------------------------------------- build + medidas
def build_all():
    print("STEP reset/studio", flush=True)
    scene = reset_scene()
    cam = build_studio(scene)
    print("STEP body", flush=True)
    body = build_body(scene)
    print("STEP face", flush=True)
    build_face(scene, body)
    print("STEP ears", flush=True)
    build_ears(scene)
    print("STEP antenna", flush=True)
    build_antenna(scene)
    print("STEP tail", flush=True)
    build_tail(scene)
    print("STEP limbs", flush=True)
    build_limbs(scene)
    print("STEP scarf", flush=True)
    build_scarf(scene)
    print("STEP done", flush=True)
    bpy.context.view_layer.update()
    print("=== PIP BABY BLOCKOUT ===")
    for ob in scene.objects:
        if ob.type == "MESH" and ob.name.startswith(PREFIX) and "Ground" not in ob.name:
            bb = ob.dimensions
            print(
                "%-28s dims %.3f x %.3f x %.3f  loc %s"
                % (ob.name, bb.x, bb.y, bb.z, tuple(round(v, 3) for v in ob.location))
            )
    # medidas clave
    head = bpy.data.objects[PREFIX + "Body"]
    print("Body bbox dims:", tuple(round(v, 3) for v in head.dimensions))
    print("Scene:", scene.name, "objects:", len(scene.objects))
    return scene, cam


def look_at(ob, target):
    direction = Vector(target) - ob.location
    ob.rotation_euler = direction.to_track_quat("-Z", "Y").to_euler()


def set_view(cam, kind):
    target = (0, 0, 0.66)
    if kind == "front":
        cam.location = (0, -2.95, 0.74)
    elif kind == "side":
        cam.location = (2.95, 0, 0.74)
    elif kind == "three_quarter":
        cam.location = (1.95, -2.20, 1.20)
    look_at(cam, target)


def render_views(scene, cam, outdir, silhouette=False):
    os.makedirs(outdir, exist_ok=True)
    scene.render.resolution_x = 1000
    scene.render.resolution_y = 1000
    scene.render.film_transparent = False
    try:
        scene.render.engine = "BLENDER_EEVEE_NEXT"
    except TypeError:
        engines = [
            i.identifier for i in scene.render.bl_rna.properties["engine"].enum_items
        ]
        print("Engines disponibles:", engines)
        for cand in ("BLENDER_EEVEE", "CYCLES"):
            if cand in engines:
                scene.render.engine = cand
                break
    scene.eevee.taa_render_samples = 32
    views = ["front"] if silhouette else ["front", "side", "three_quarter"]
    saved_mats = {}
    if silhouette:
        black = mat_prov("PROV_SilhouetteBlack", (0.01, 0.01, 0.01), 1.0)
        for ob in scene.objects:
            if (
                ob.type == "MESH"
                and ob.name.startswith(PREFIX)
                and "Ground" not in ob.name
            ):
                saved_mats[ob.name] = list(ob.data.materials)
                ob.data.materials.clear()
                ob.data.materials.append(black)
        w = scene.world
        w.node_tree.nodes["Background"].inputs[0].default_value = (1, 1, 1, 1)
    for v in views:
        set_view(cam, v)
        suffix = "_silhouette" if silhouette and v == "front" else ""
        scene.render.filepath = os.path.join(
            outdir, "pip_baby_blockout_%s%s.png" % (v, suffix)
        )
        bpy.ops.render.render(write_still=True)
        print("Render:", scene.render.filepath)
    if silhouette:
        for name, mats in saved_mats.items():
            ob = bpy.data.objects[name]
            ob.data.materials.clear()
            for m in mats:
                ob.data.materials.append(m)
        scene.world.node_tree.nodes["Background"].inputs[0].default_value = (
            0.055,
            0.06,
            0.075,
            1.0,
        )


def main():
    here = (
        os.path.dirname(os.path.abspath(__file__))
        if "__file__" in globals()
        else os.getcwd()
    )
    clean = "--clean-render" in sys.argv
    scene, cam = build_all()
    set_view(cam, "three_quarter")
    if clean:
        for s in list(bpy.data.scenes):
            if s.name != SCENE_NAME:
                bpy.data.scenes.remove(s)
        if bpy.context.window is not None:
            bpy.context.window.scene = scene
        blend_path = os.path.join(here, "pip_baby_blockout.blend")
        bpy.ops.wm.save_as_mainfile(filepath=blend_path)
        print("Saved:", blend_path)
        render_views(scene, cam, os.path.join(here, "renders", "blockout_v3"))
        render_views(
            scene, cam, os.path.join(here, "renders", "blockout_v3"), silhouette=True
        )
        bpy.ops.wm.save_as_mainfile(filepath=blend_path)
        print("Saved (post-renders):", blend_path)


main()
