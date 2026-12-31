"""
Pip Baby — V3: primera pasada de reconstruccion medida sobre ejemplo.png
THE WORLD'S PET, etapa 1 (bebe). Proporciones y colores provienen del analisis
metrico programatico de la referencia (ver REFERENCE_ANALYSIS.md): cabeza 47 %
de la altura sentada, orejas caidas con envergadura 2,2x cabeza, parche facial
palido #F2D9E0 con ojos casi negros separados al 49 % del ancho, boca medialuna
oscura sin nariz ni lengua, mejillas rosas, antena con rizo ancho (0,7x cabeza)
y orbe miel #F0C993, bufanda teal, cuerpo esbelto con pecho palido.
Sin rig ni animacion. Exporta GLB para web (copias decimadas).

Uso:
  - Headless, fichero limpio + GLB + renders:
      blender -b --python build_pip_baby_v3.py -- --clean-render
    Guarda pip_baby_v3.blend, pip_baby_v3.glb y renders/v3/.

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


def mat_prov(
    name,
    rgb,
    rough=0.95,
    emission=None,
    estr=0.0,
    clearcoat=0.0,
    sheen=0.0,
    subsurface=0.0,
    wool=False,
):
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
    # V2: peluche con sheen + subsuperficie (look cinematografico suave, sin texturas)
    if sheen > 0.0:
        if "Sheen Weight" in bsdf.inputs:
            bsdf.inputs["Sheen Weight"].default_value = sheen
        if "Sheen Color" in bsdf.inputs:
            bsdf.inputs["Sheen Color"].default_value = (0.92, 0.85, 1.0, 1.0)
        if "Sheen Roughness" in bsdf.inputs:
            bsdf.inputs["Sheen Roughness"].default_value = 0.55
    if subsurface > 0.0:
        if "Subsurface Weight" in bsdf.inputs:
            bsdf.inputs["Subsurface Weight"].default_value = subsurface
        if "Subsurface Radius" in bsdf.inputs:
            bsdf.inputs["Subsurface Radius"].default_value = (0.9, 0.45, 0.55)
        if "Subsurface Color" in bsdf.inputs:
            bsdf.inputs["Subsurface Color"].default_value = (0.95, 0.72, 0.82, 1.0)
    if wool and not any(n.name == "WoolNoise" for n in m.node_tree.nodes):
        nt = m.node_tree.nodes.new("ShaderNodeTexNoise")
        nt.name = "WoolNoise"
        nt.inputs["Scale"].default_value = 55.0
        nt.inputs["Detail"].default_value = 4.0
        bump = m.node_tree.nodes.new("ShaderNodeBump")
        bump.inputs["Strength"].default_value = 0.18
        bump.inputs["Distance"].default_value = 0.008
        m.node_tree.links.new(nt.outputs["Fac"], bump.inputs["Height"])
        m.node_tree.links.new(bump.outputs["Normal"], bsdf.inputs["Normal"])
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
        if m.name.startswith("PipMat_"):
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
    ground.data.materials.append(mat_prov("PipMat_Ground", (0.23, 0.24, 0.27), 1.0))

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
        # V3 (medido en ejemplo.png): cabeza redonda mas alta que ancha,
        # mejillas suaves, domo alto, cara frontal plana para el parche palido
        side = abs(v.x)
        vx, vy, vz = v.x, v.y, v.z
        cheek = gauss(Vector((side, v.y, v.z)), Vector((0.80, -0.30, -0.45)), 0.55)
        vx *= 1.0 + 0.15 * cheek
        dome = gauss(v, Vector((0, -0.10, 0.9)), 0.75)
        vz += 0.06 * dome
        if v.y < -0.45 and abs(v.z) < 0.75:
            vy += 0.07 * (1.0 - abs(v.z) / 0.75) * (-v.y - 0.45)  # aplana la cara
        chin = gauss(v, Vector((0, -0.35, -0.85)), 0.6)
        vz -= 0.04 * chin
        return Vector((vx, vy, vz))

    def torso_deform(v):
        vx, vy, vz = v.x, v.y, v.z
        taper = 1.0 - 0.26 * max(0.0, vz)  # pera suave: estrecha hacia el pecho
        vx *= taper
        vy *= 1.0 - 0.16 * max(0.0, vz)
        belly = gauss(v, Vector((0, -1, -0.15)), 0.8)
        vy -= 0.11 * belly  # barriga hacia delante (-Y)
        back = gauss(v, Vector((0, 1, 0.25)), 0.85)
        vy += 0.05 * back
        return Vector((vx, vy, vz))

    # V3 (medido): cabeza = 47 % de la altura sentada; ancho ~0,41 del total
    parts.append(
        deformed_sphere(
            PREFIX + "HeadSrc", (0, 0.0, 0.86), (0.245, 0.225, 0.280), head_deform
        )
    )
    parts.append(
        deformed_sphere(PREFIX + "NeckSrc", (0, 0.03, 0.56), (0.150, 0.140, 0.130))
    )
    parts.append(
        deformed_sphere(
            PREFIX + "TorsoSrc", (0, 0.02, 0.28), (0.200, 0.175, 0.260), torso_deform
        )
    )
    parts.append(
        deformed_sphere(PREFIX + "HipSrc", (0, 0.05, 0.14), (0.200, 0.170, 0.140))
    )
    for s in (-1, 1):
        parts.append(
            deformed_sphere(
                PREFIX + "HaunchSrc", (s * 0.130, 0.05, 0.20), (0.115, 0.145, 0.135)
            )
        )
        parts.append(
            deformed_sphere(
                PREFIX + "ShoulderMoundSrc",
                (s * 0.145, -0.04, 0.40),
                (0.078, 0.090, 0.095),
            )
        )
    # V3: hocico sutil (la referencia no tiene puente ni hocico marcado;
    # el volumen facial lo pone el parche palido, no la geometria)
    parts.append(
        deformed_sphere(
            PREFIX + "MuzzleSrc",
            (0, -0.190, 0.720),
            (0.110, 0.080, 0.085),
            lambda v: Vector((v.x * (1 - 0.15 * max(0.0, v.z)), v.y, v.z)),
        )
    )
    parts.append(
        deformed_sphere(PREFIX + "ChinSrc", (0, -0.09, 0.640), (0.140, 0.130, 0.100))
    )

    body = join_and_remesh(parts, PREFIX + "Body", voxel=0.016)
    # asimetria muy leve (que no parezca un molde perfecto): mejilla izq. un punto mas llena
    for vert in body.data.vertices:
        g = gauss(vert.co, Vector((0.24, -0.20, 0.70)), 0.16)
        vert.co += (
            vert.co.normalized() * 0.0 + Vector((0.004, -0.002, 0.0)) * g * 8.0 * 0.01
        )
    body.data.update()
    body.data.materials.append(
        # V3: lavanda medida en la referencia (#A585BC..#CBA8E4) -> media apagada
        mat_prov(
            "PipMat_BodyLavender", (0.73, 0.63, 0.83), 0.92, sheen=0.55, subsurface=0.35
        )
    )
    link_to(body, coll)
    # V3: pecho palido rosado (medido #EBC9CD) asomando bajo la bufanda
    chest = deformed_sphere(
        PREFIX + "ChestPatch",
        (0, -0.155, 0.36),
        (0.125, 0.100, 0.125),
        lambda v: Vector((v.x, v.y + 0.16 * max(0.0, -v.y) ** 2, v.z)),
    )
    chest.data.materials.append(
        mat_prov(
            "PipMat_ChestPale", (0.92, 0.79, 0.80), 0.92, sheen=0.5, subsurface=0.3
        )
    )
    link_to(chest, coll)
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


def build_eye_lid(tag, base, basis, mat, coll):
    """Parpado superior anatomico: casquete de esfera recortado por un plano,
    con grosor (solidify), asentado sobre el globo. Sin linea de pestana falsa."""
    import bmesh

    bpy.ops.mesh.primitive_uv_sphere_add(
        segments=48, ring_count=32, radius=1.0, location=(0, 0, 0)
    )
    ob = bpy.context.active_object
    ob.name = PREFIX + "Lid_" + tag
    bm = bmesh.new()
    bm.from_mesh(ob.data)
    kill = [v for v in bm.verts if v.co.y < 0.52]  # solo el casquete superior
    bmesh.ops.delete(bm, geom=kill, context="VERTS")
    bm.to_mesh(ob.data)
    bm.free()
    ob.scale = (0.078, 0.094, 0.050)
    apply_transform(ob)
    sol = ob.modifiers.new("LidSolid", "SOLIDIFY")
    sol.thickness = 0.008
    sol.offset = 0.0
    select_only([ob])
    bpy.context.view_layer.objects.active = ob
    bpy.ops.object.modifier_apply(modifier=sol.name)
    ob.location = tuple(base + basis @ Vector((0, 0.008, 0.003)))
    ob.rotation_euler = basis.to_quaternion().to_euler()
    ob.data.materials.append(mat)
    smooth_objs()
    link_to(ob, coll)
    return ob


def build_face(scene, body):
    coll = collection(scene, "PipBaby_02_FACE")
    # V3: colores medidos en ejemplo.png (ojos casi negro-violeta #241733)
    mat_eye = mat_prov("PipMat_EyeDark", (0.14, 0.09, 0.20), 0.22, clearcoat=1.0)
    mat_iris = mat_prov("PipMat_Iris", (0.24, 0.18, 0.34), 0.25, clearcoat=1.0)
    mat_pupil = mat_prov("PipMat_Pupil", (0.08, 0.05, 0.13), 0.2, clearcoat=1.0)
    mat_hi = mat_prov("PipMat_Highlight", (1, 1, 1), 0.4, emission=(1, 1, 1), estr=2.2)
    mat_lid = mat_prov(
        "PipMat_BodyLavender", (0.73, 0.63, 0.83), 0.92, sheen=0.55, subsurface=0.35
    )
    head_c = Vector((0, 0.0, 0.86))

    eyes = {}
    for side, tag in ((1, "L"), (-1, "R")):  # L del personaje = +X
        # V3 (medido): centros al 49 % del ancho de cabeza, al 46 % de su altura.
        # El anclaje por raycast va ANTES de crear el parche para fijarse en la cabeza.
        direction = Vector((side * 0.56, -1.0, 0.20))
        loc, nrm = face_point(head_c, direction, body)
        basis = basis_from_normal(nrm)
        # ojo oscuro grande: asoma ~13 mm sobre el parche palido
        base = loc + nrm * 0.012
        ob = deformed_sphere(PREFIX + "Eye_" + tag, tuple(base), (0.072, 0.082, 0.048))
        ob.rotation_euler = basis.to_quaternion().to_euler()
        ob.data.materials.append(mat_eye)
        link_to(ob, coll)
        eyes[tag] = (ob, loc, nrm, basis)
        # iris + pupila: casi fundidos (la referencia no distingue borde)
        for nm, mat, sc, off in (
            ("Iris", mat_iris, (0.048, 0.060, 0.014), 0.038),
            ("Pupil", mat_pupil, (0.033, 0.046, 0.010), 0.049),
        ):
            piece = deformed_sphere(
                PREFIX + nm + "_" + tag, tuple(base + nrm * off), sc
            )
            piece.rotation_euler = basis.to_quaternion().to_euler()
            piece.data.materials.append(mat)
            link_to(piece, coll)
        # doble brillo
        for i, (dx, dy, rr) in enumerate(
            ((-0.021, 0.031, 0.010), (0.016, -0.027, 0.0065))
        ):
            local = Vector((dx, dy, 0.056))
            pos = base + basis @ local
            hi = deformed_sphere(
                PREFIX + "Highlight%d_%s" % (i, tag),
                tuple(pos),
                (rr, rr * 1.25, rr * 0.5),
            )
            hi.rotation_euler = basis.to_quaternion().to_euler()
            hi.data.materials.append(mat_hi)
            link_to(hi, coll)
        # parpado superior sutil (solo el casquete alto)
        build_eye_lid(tag, base, basis, mat_lid, coll)

    # --- parche facial palido (#F2D9E0 medido): lente que abraza ojos y hocico.
    # Se crea DESPUES de anclar los ojos para no interferir en el raycast. ---
    ploc, pnrm = face_point(head_c, Vector((0, -1.0, -0.04)), body)
    pbasis = basis_from_normal(pnrm)
    patch = deformed_sphere(
        PREFIX + "FacePatch",
        tuple(ploc - pnrm * 0.028),
        (0.175, 0.160, 0.075),
        lambda v: Vector(
            (v.x, v.y, v.z * (1 - 0.35 * abs(v.x)))
        ),  # mas plano en los lados
    )
    patch.rotation_euler = pbasis.to_quaternion().to_euler()
    patch.data.materials.append(
        mat_prov(
            "PipMat_FacePatch", (0.95, 0.85, 0.88), 0.93, sheen=0.5, subsurface=0.3
        )
    )
    link_to(patch, coll)
    patch_front = 0.047  # cuanto sobresale el frente del parche

    # --- mejillas rosadas (#E5A0A8): discos suaves sobre el parche ---
    for side, tag in ((1, "L"), (-1, "R")):
        bloc, bnrm = face_point(head_c, Vector((side * 0.60, -1.0, -0.22)), body)
        blush = deformed_sphere(
            PREFIX + "Blush_" + tag,
            tuple(bloc + bnrm * 0.038),
            (0.060, 0.045, 0.024),
        )
        blush.rotation_euler = basis_from_normal(bnrm).to_quaternion().to_euler()
        blush.data.materials.append(
            mat_prov("PipMat_Blush", (0.90, 0.63, 0.66), 0.95, sheen=0.4)
        )
        link_to(blush, coll)

    # --- boca: medialuna ancha y oscura sobre el parche (sin lengua ni comisuras;
    # la referencia muestra solo la crescent oscura #241733). Anclaje explicito
    # 5,2 cm por debajo del centro del parche (72 % de la cabeza, medido). ---
    loc_m = ploc + pbasis @ Vector((0, -0.052, 0.0))
    basis = pbasis
    mouth = deformed_sphere(
        PREFIX + "MouthOpen",
        tuple(loc_m + pnrm * (patch_front - 0.013) + basis @ Vector((0, 0.014, 0.0))),
        (0.078, 0.033, 0.013),
    )
    mouth.rotation_euler = basis.to_quaternion().to_euler()
    mouth.data.materials.append(mat_prov("PipMat_MouthDark", (0.14, 0.09, 0.20), 0.5))
    link_to(mouth, coll)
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
    mat_body = mat_prov(
        "PipMat_BodyLavender", (0.73, 0.63, 0.83), 0.92, sheen=0.55, subsurface=0.35
    )
    # V3: rosa mate medido (#CD909A..#E6B0B4)
    mat_inner = mat_prov("PipMat_InnerEar", (0.86, 0.65, 0.68), 0.88, sheen=0.4)
    for side, tag in ((1, "L"), (-1, "R")):
        # V3 (medido): envergadura total ~2,2x cabeza, colgando hasta el menton
        ear = build_ear_mesh(
            PREFIX + "Ear_" + tag,
            side,
            0.335,
            0.340,
            0.042,
            0.39,
            (side * 0.185, 0.008, 1.005),
        )
        ear.data.materials.append(mat_body)
        link_to(ear, coll)
        inner = build_ear_mesh(
            PREFIX + "InnerEar_" + tag,
            side,
            0.250,
            0.270,
            0.010,
            0.26,
            (side * 0.222, -0.015, 0.985),
        )
        inner.data.materials.append(mat_inner)
        link_to(inner, coll)
    return coll


# ---------------------------------------------------------------- antena + orbe, cola
def build_antenna(scene):
    coll = collection(scene, "PipBaby_03_SIGNATURE")
    # V3 (medido): rizo ancho (~0,7x cabeza) cuya cima queda a ~0,3 del total
    # por encima de la coronilla; el orbe cuelga dentro del bucle
    pts = [
        (0.0, -0.01, 1.12),
        (0.004, -0.028, 1.32),
        (0.08, -0.04, 1.44),
        (0.19, -0.045, 1.485),
        (0.30, -0.038, 1.44),
        (0.36, -0.025, 1.35),
        (0.30, -0.015, 1.25),
        (0.225, -0.01, 1.22),
        (0.175, -0.008, 1.27),
    ]
    radii = [0.032, 0.027, 0.022, 0.019, 0.016, 0.014, 0.013, 0.012, 0.011]
    tube = tube_mesh(PREFIX + "Antenna", pts, radii, radial=18, samples_per=12)
    mound = deformed_sphere(
        PREFIX + "AntennaBaseSrc", (0.0, 0.005, 1.13), (0.042, 0.042, 0.034)
    )
    tip_ball = deformed_sphere(
        PREFIX + "AntennaTipSrc", (0.175, -0.008, 1.27), (0.017, 0.017, 0.017)
    )
    ant = join_and_remesh([tube, mound, tip_ball], PREFIX + "Antenna", voxel=0.008)
    ant.data.materials.append(mat_prov("PipMat_BodyLavender", (0.73, 0.63, 0.83), 0.92))
    link_to(ant, coll)
    orb = deformed_sphere(
        PREFIX + "Orb", (0.225, -0.015, 1.27), (0.082, 0.082, 0.082), seg=48, rings=36
    )
    orb.data.materials.append(
        # V3: oro miel (base saturada para que no lave a blanco bajo la luz clave)
        mat_prov(
            "PipMat_OrbGold",
            (0.98, 0.62, 0.18),
            0.35,
            emission=(1.0, 0.75, 0.35),
            estr=0.9,
            clearcoat=0.3,
        )
    )
    link_to(orb, coll)
    # puntito de luz local en escena (solo para revision; no forma parte del personaje)
    data = bpy.data.lights.new(PREFIX + "OrbLight", "POINT")
    data.energy = 0.7
    data.color = (1.0, 0.80, 0.45)
    data.shadow_soft_size = 0.06
    lo = bpy.data.objects.new(PREFIX + "OrbLight", data)
    lo.location = (0.225, -0.05, 1.27)
    coll.objects.link(lo)
    return ant


def build_tail(scene):
    coll = collection(scene, "PipBaby_03_SIGNATURE")
    pts = [
        (-0.025, 0.17, 0.17),
        (-0.185, 0.23, 0.13),
        (-0.335, 0.195, 0.10),
        (-0.42, 0.095, 0.10),
        (-0.435, -0.015, 0.16),
        (-0.41, -0.05, 0.235),
    ]
    tail = tube_mesh(
        PREFIX + "Tail",
        pts,
        [0.068, 0.062, 0.052, 0.043, 0.036, 0.031],
        radial=22,
        oval=(1.15, 0.9),
        samples_per=14,
    )
    tip = deformed_sphere(
        PREFIX + "TailTipSrc", (-0.41, -0.05, 0.25), (0.035, 0.035, 0.045)
    )
    joined = join_and_remesh([tail, tip], PREFIX + "Tail", voxel=0.011)
    joined.data.materials.append(
        mat_prov("PipMat_BodyLavender", (0.73, 0.63, 0.83), 0.92)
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


def dent_toe_grooves(ob, centers_world, sigma=0.030, depth=0.013):
    """Surcos entre dedos: hundimientos gaussianos en la punta (espacio local del objeto)."""
    centers = [Vector(c) - ob.location for c in centers_world]
    for vert in ob.data.vertices:
        g = 0.0
        for c in centers:
            g = max(g, gauss(vert.co, c, sigma))
        vert.co.y += depth * g  # empuja hacia atras (+Y) entre los bultos de dedos
    ob.data.update()


def build_limbs(scene):
    coll = collection(scene, "PipBaby_01_BODY")
    mat = mat_prov("PipMat_BodyLavender", (0.73, 0.63, 0.83), 0.92)
    for side, tag in ((1, "L"), (-1, "R")):
        # V3: patas esbeltas (cuerpo estrecho medido en la referencia)
        pts = [
            (side * 0.155, -0.055, 0.42),
            (side * 0.180, -0.115, 0.27),
            (side * 0.165, -0.150, 0.14),
            (side * 0.155, -0.170, 0.09),
        ]
        leg = tube_mesh(
            PREFIX + "FrontLegSrc_" + tag, pts, [0.045, 0.039, 0.035, 0.032], radial=20
        )
        paw = deformed_sphere(
            PREFIX + "FrontPawSrc_" + tag,
            (side * 0.155, -0.205, 0.072),
            (0.054, 0.078, 0.040),
            lambda v: Vector((v.x, v.y - 0.10 * max(0.0, -v.y) ** 2, v.z)),
        )
        parts = [leg, paw] + toe_bumps(
            (side * 0.155, -0.292, 0.062), -0.282, 0.062, 0.033, "FrontToeSrc_" + tag
        )
        fore = join_and_remesh(parts, PREFIX + "FrontLeg_" + tag, voxel=0.009)
        dent_toe_grooves(
            fore, [(side * 0.155 + dx, -0.298, 0.062) for dx in (-0.019, 0.019)]
        )
        fore.data.materials.append(mat)
        link_to(fore, coll)
        # pie trasero plantigrado con dedos
        foot = deformed_sphere(
            PREFIX + "HindFootSrc_" + tag,
            (side * 0.200, -0.130, 0.072),
            (0.075, 0.130, 0.058),
            lambda v: Vector(
                (v.x * (1 - 0.18 * max(0.0, -v.y)), v.y, v.z - 0.10 * max(0.0, -v.z))
            ),
        )
        parts = [foot] + toe_bumps(
            (side * 0.200, -0.252, 0.058), -0.245, 0.056, 0.038, "HindToeSrc_" + tag
        )
        hind = join_and_remesh(parts, PREFIX + "HindFoot_" + tag, voxel=0.010)
        dent_toe_grooves(
            hind,
            [(side * 0.200 + dx, -0.258, 0.058) for dx in (-0.021, 0.021)],
            sigma=0.028,
            depth=0.012,
        )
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
    mat_teal = mat_prov(
        # V3: teal medido en la referencia (#155A7F sombra..#5AB3D3 luz) -> medio
        "PipMat_ScarfTeal",
        (0.31, 0.61, 0.72),
        1.0,
        wool=True,
        sheen=0.4,
    )
    mat_cream = mat_prov(
        "PipMat_ScarfCream", (0.86, 0.91, 0.89), 1.0, wool=True, sheen=0.4
    )
    for idx, (rad, zz, tilt) in enumerate(
        ((0.178, 0.585, 0.15), (0.162, 0.615, -0.03))
    ):
        bpy.ops.mesh.primitive_torus_add(
            major_radius=rad,
            minor_radius=0.052 if idx == 0 else 0.045,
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
            vert.co.x += 0.010 * math.sin(ang * 7 + idx)
            vert.co.z += (
                0.013 * math.sin(ang * 5 + 1.3 * idx) * (1 if vert.co.y < 0 else 0.4)
            )
        ring.data.update()
        scarf_band_materials(ring.data, mat_teal, mat_cream, "angle")
        smooth_objs()
        link_to(ring, coll)

    # V3: extremo colgante mas ancho y largo, cayendo por el pecho derecho
    path = [
        (0.095, -0.235, 0.585),
        (0.125, -0.262, 0.47),
        (0.140, -0.268, 0.36),
        (0.132, -0.245, 0.26),
        (0.118, -0.215, 0.17),
    ]
    width = 0.105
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
            y = c.y - 0.010 * (1 - vv * vv) + 0.011 * math.sin(vv * 6 + f * 10)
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
    target = (0, 0, 0.62)
    if kind == "front":
        cam.location = (0, -3.00, 0.70)
    elif kind == "side":
        cam.location = (3.00, 0, 0.70)
    elif kind == "three_quarter":
        cam.location = (1.95, -2.25, 1.15)
    elif kind == "presentation":
        cam.location = (1.35, -2.75, 0.95)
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
    views = (
        ["front"] if silhouette else ["front", "side", "three_quarter", "presentation"]
    )
    saved_mats = {}
    if silhouette:
        black = mat_prov("PipMat_SilhouetteBlack", (0.01, 0.01, 0.01), 1.0)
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


def export_glb(scene, path, target_tris=60000):
    """GLB para web: copias decimadas de la criatura (sin suelo/luces/camara),
    origenes en el suelo. El .blend master conserva la resolucion completa."""
    creature = [
        ob
        for ob in scene.objects
        if ob.type == "MESH" and ob.name.startswith(PREFIX) and "Ground" not in ob.name
    ]
    total_faces = sum(len(ob.data.polygons) for ob in creature)
    ratio = min(1.0, max(0.22, target_tris / max(total_faces, 1)))
    print(
        "GLB: faces master=%d ratio=%.2f -> objetivo ~%d tris"
        % (total_faces, ratio, target_tris),
        flush=True,
    )
    temp = collection(scene, "PipBaby_EXPORT_TEMP")
    copies = []
    for ob in creature:
        cp = ob.copy()
        cp.data = ob.data.copy()
        cp.name = "Export_" + ob.name
        temp.objects.link(cp)
        if ratio < 0.99:
            mod = cp.modifiers.new("WebDecimate", "DECIMATE")
            mod.ratio = ratio
            select_only([cp])
            bpy.context.view_layer.objects.active = cp
            bpy.ops.object.modifier_apply(modifier=mod.name)
        copies.append(cp)
    # origenes al suelo (0,0,0) para que el GLB nazca centrado
    scene.cursor.location = (0, 0, 0)
    select_only(copies)
    bpy.ops.object.origin_set(type="ORIGIN_CURSOR")
    select_only(copies)
    bpy.ops.export_scene.gltf(
        filepath=path,
        export_format="GLB",
        use_selection=True,
        export_apply=False,
        export_materials="EXPORT",
        export_animations=False,
    )
    print("GLB saved:", path, os.path.getsize(path), "bytes", flush=True)
    for cp in copies:
        bpy.data.objects.remove(cp, do_unlink=True)
    bpy.data.collections.remove(temp)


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
        blend_path = os.path.join(here, "pip_baby_v3.blend")
        bpy.ops.wm.save_as_mainfile(filepath=blend_path)
        print("Saved:", blend_path)
        export_glb(scene, os.path.join(here, "pip_baby_v3.glb"))
        render_views(scene, cam, os.path.join(here, "renders", "v3"))
        render_views(scene, cam, os.path.join(here, "renders", "v3"), silhouette=True)
        bpy.ops.wm.save_as_mainfile(filepath=blend_path)
        print("Saved (post-renders):", blend_path)


main()
