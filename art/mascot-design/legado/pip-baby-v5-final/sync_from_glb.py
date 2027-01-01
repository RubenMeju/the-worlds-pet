#!/usr/bin/env python3
"""Sincroniza las 31 acciones corporales del GLB golden dentro del .blend canónico.

Uso (una sola vez, documentado por provenance):
    flatpak run org.blender.Blender -b <master_con_geometria_y_pesos_finales.blend> \
        -P art/mascot-design/pip-baby-v5/sync_from_glb.py

El resultado es `sources/pip_baby_v5_character.blend`: misma geometría, rig,
pesos, morphs y materiales que el GLB publicado (incluida la limpieza de orejas
y la corrección de pesos de Fase 3 del plan maestro) pero con las 31 acciones
corporales del GLB golden importadas a 30 fps y sin acciones antiguas.

El build habitual NO usa este script: usa directamente el .blend canónico con
`build_glb.py`.
"""
import bpy, os, sys, json, math
from mathutils import Matrix

ROOT = '/home/mejudev/Escritorio/Proyectos/la-mascota-del-mundo'
HERE = os.path.join(ROOT, 'art/mascot-design/pip-baby-v5')
GLB = os.path.join(ROOT, 'apps/web/public/pet/pip-baby-v5-rig.glb')
OUT = os.path.join(HERE, 'sources/pip_baby_v5_character.blend')
s = bpy.context.scene
s.render.fps = 30
s.render.fps_base = 1.0
rig = bpy.data.objects['PipV5_Rig']
char = [o for o in s.objects if o.type == 'MESH' and o.parent == rig]

# 1) importar el GLB golden
before_objs = set(bpy.data.objects); before_acts = set(bpy.data.actions)
bpy.ops.import_scene.gltf(filepath=GLB)
new_objs = [o for o in bpy.data.objects if o not in before_objs]
imp_rig = next(o for o in new_objs if o.type == 'ARMATURE')
imp_actions = {a.name[:-4]: a for a in bpy.data.actions if a not in before_acts and a.name.endswith('.001')}
for t in imp_rig.animation_data.nla_tracks:
    t.mute = True
imp_rig.animation_data.action = None

# 2) mapear nombres y reemplazar acciones
body_names = sorted(imp_actions)
orig_actions = {n: bpy.data.actions[n] for n in body_names if n in bpy.data.actions}
missing = sorted(set(orig_actions) - set(imp_actions))
extra = sorted(set(imp_actions) - set(orig_actions))
print('BODY_ACTIONS orig', len(orig_actions), 'imported', len(imp_actions), 'missing', missing, 'extra', extra)
assert not missing and not extra and len(imp_actions) == 31, (missing, extra)

# renombrar originales y luego importadas al nombre canonico
for name in list(orig_actions):
    orig_actions[name].name = '__old__' + name
for name, act in imp_actions.items():
    act.name = name
    act.use_fake_user = False

# 3) limpiar tracks NLA del rig original y reconstruirlos con las acciones importadas
ad = rig.animation_data
ad.action = None
for tr in list(ad.nla_tracks):
    ad.nla_tracks.remove(tr)
for name in sorted(imp_actions):
    act = imp_actions[name]
    tr = ad.nla_tracks.new(); tr.name = name
    st = tr.strips.new(name, 0, act); st.name = name
    if act.slots:
        st.action_slot = act.slots[0]
    tr.mute = True

# 4) borrar acciones antiguas
for a in [a for a in bpy.data.actions if a.name.startswith('__old__')]:
    bpy.data.actions.remove(a)

# 5) borrar objetos importados y datos temporales
for o in new_objs:
    bpy.data.objects.remove(o, do_unlink=True)
# acciones importadas siguen referenciadas por NLA; el resto de acciones nuevas no
for a in list(bpy.data.actions):
    if a.name not in imp_actions:
        bpy.data.actions.remove(a)

# 6) reset pose y shape keys
for pb in rig.pose.bones:
    pb.location = (0, 0, 0); pb.rotation_quaternion = (1, 0, 0, 0)
    pb.rotation_euler = (0, 0, 0); pb.scale = (1, 1, 1)
for o in char:
    if o.data.shape_keys:
        for kb in o.data.shape_keys.key_blocks[1:]:
            kb.value = 0.0
s.frame_set(0)
bpy.context.view_layer.update()

# 7) guardar
os.makedirs(os.path.dirname(OUT), exist_ok=True)
bpy.ops.wm.save_as_mainfile(filepath=OUT)
print('SAVED', OUT)
print('ACTIONS', len(bpy.data.actions), sorted(a.name for a in bpy.data.actions))
print('NLA', len(ad.nla_tracks), 'FPS', s.render.fps)
