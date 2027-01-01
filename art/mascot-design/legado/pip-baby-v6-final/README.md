# Pip V6 — activo final vigente (arte + rig + optimización)

Único activo de la mascota en runtime:
`apps/web/public/pet/pip-baby-v6-rig.glb` (`?v=1`). Esta carpeta es
autocontenida: no importa nada de `legado/` ni de V5.

## Ficha del activo

| Dato | V6 | V5.1 (referencia) |
|---|---|---|
| GLB público | `pip-baby-v6-rig.glb?v=1` | `pip-baby-v5-rig.glb?v=9` |
| SHA-256 | `a3c7df0f7512a057e706bc2be6cf9b69e9644ad562a0142ef4be9374b6251ccd` | `89136f…` |
| Tamaño | **4.887.960 bytes** | 5.425.236 bytes |
| Mallas / primitivas | **31 / 34** | 37 / 39 |
| Vértices / triángulos | **23.355 / 46.470** | 27.589 / 54.938 |
| Esqueleto | **48 joints** (47 deformantes + `root`) | 52 (47 + `root` + 4 twist inertes) |
| Morphs | 30 canónicos (153 shape keys no-Basis) | igual |
| Animaciones | 54 (31 corporales + 16 `face_*` + 7 `viseme_*`) | igual |
| Materiales / texturas | 19 / 5 imágenes embebidas | igual |
| Materiales a doble cara | **3** (boca y bufanda) | 19 |
| Canales de animación | 4.766 | 5.138 |
| FPS de autoría | 30 | 30 |

## Qué cambió V6 respecto a V5.1

`author_v6.py` es una pasada de una sola vez (`pip_anim_version: 5.1 → 6.0`)
sobre la fuente V5.1. No reescribe clips: conserva las 31 acciones V5.1.

### Arte y anatomía
- **Orejas nuevas** (`PipV4_Ear_L/R`): erguidas, grandes y puntiagudas, con
  parche interno rosa limpio (sin borde dentado), 792 triángulos cada una
  (antes 4.370), dos materiales, UV, shape keys `perk`/`droop` y pesos
  `head/ear_1/ear_2`. Huesos `ear_*_1/2` recolocados sobre la nueva geometría.
- **Cara:** cabeza +6 % alrededor del cuello; ojos, párpados y brillos +12 %
  solidarios; cejas +10 %, nariz +7 %, boca +5 %. Se conservan los 30 morphs y
  sus nombres.
- **Extras:** copete 1,55× más visible (fusionado en `PipV4_CrownTufts`), cola
  +16/12/22 % (elevada 2 cm para no tocar el suelo en poses sentadas), bufanda
  de **una sola vuelta** (se eliminó el segundo anillo) fusionada en
  `PipV4_Scarf` (loop + extremo + fleco, 2 materiales).
- **Materiales:** paleta más clara lila-rosada, `roughness` 0,90–0,92 y
  `sheen` 0,92 (aspecto peluche, menos vinilo), backface culling activado en
  todos los materiales cerrados (solo boca y bufanda siguen a doble cara).

### Rig
- Eliminados los **4 huesos twist inertes** (`arm_L/R_twist`, `leg_L/R_twist`)
  y sus 1.240 f-curves de las 31 acciones. Esqueleto: **48 joints**.
- Eliminado el `PipV5_ControlRig` decorativo del `.blend` (no se exportaba).
- Jerarquía, nombres de huesos usados por el runtime, morphs y clips intactos.

### Optimización
- `PipV4_CrownTufts` (4 mechones → 1 malla) y `PipV4_Scarf` (3 mallas → 1):
  **31 mallas / 34 primitivas** frente a 37 / 39.
- GLB **4,89 MB** (−0,54 MB frente a V5.1; margen de 612 KB bajo 5,5 MB).
- `compact_glb` en `build_glb.py` deduplica `bufferViews`; el build sigue
  siendo determinista.

### Runtime
- `PIP_V6` / `PIP_V6_RIG_MORPHS` (antes `PIP_V5`), `id: "pip-v6"`.
- `url: /pet/pip-baby-v6-rig.glb?v=1`, `avatar: /pet/avatars/pip-v6.png?v=1`.
- `GESTURES.sleep.face.droop` 0,3 → 0,72 (orejas más relax al dormir; el
  shape key `droop` de las orejas nuevas es más amplio). Igual en
  `face_clips.py` para `face_sleep`.
- Se retiró de `public/pet` el GLB V5.1 y el avatar V5; el póster se regeneró
  con el render V6 (`?v=3`).

## Estructura

```text
pip-baby-v6/
├── README.md
├── author_v6.py              # pasada V6 de una sola vez sobre la fuente V5.1
├── build_glb.py              # .blend -> GLB (+ face clips + compactado)
├── face_clips.py             # 23 clips faciales portables (sleep droop 0.72)
├── qa_v6.py                  # QA de contacto por pata/bucles/pasos/gestos
├── glb_pose_report.py        # pose de dormir sobre el GLB
├── verify_glb_v6.py          # contrato V6 (48 joints, 31 mallas, 54 clips…)
├── verify_sources.py         # hashes + archivos versionados
├── SOURCE_MANIFEST.json/.md
├── sources/
│   ├── pip_baby_v6_character.blend   # FUENTE ÚNICA V6
│   └── pip_baby_v5_base.blend        # base histórica sin clips (referencia)
└── qa/qa_v6_report.json
```

## Regenerar y verificar

```bash
flatpak run org.blender.Blender -b -P art/mascot-design/pip-baby-v6/build_glb.py
python3 art/mascot-design/pip-baby-v6/verify_glb_v6.py
python3 art/mascot-design/pip-baby-v6/verify_sources.py
flatpak run org.blender.Blender -b -P art/mascot-design/pip-baby-v6/qa_v6.py
```

Salida de prueba sin sobrescribir: `build_glb.py -- --out /tmp/pip-v6.glb`.
`author_v6.py` se niega a reaplicarse si el `.blend` ya es `6.0`; para rehacer
V6 desde cero se parte de la fuente V5.1 (`git show pip-v5.1-final:art/mascot-design/pip-baby-v5/sources/pip_baby_v5_character.blend
> /tmp/v51.blend` y `author_v6.py -- --in /tmp/v51.blend --out sources/pip_baby_v6_character.blend`).

## QA

- `verify_glb_v6.py`: `valid: true` — 4.887.960 B, 80 nodos, 31 mallas,
  30 morphs, 48 joints, 54 animaciones, 16 `face_*`, pose de sueño con
  contacto cabeza-patás 3,7 mm, sin ControlRig ni twist.
- `qa_v6.py`: 31/31 clips OK con reglas V5.1 (contacto por pata, despegue de
  marcha/trote, gestos, sin penetración de suelo; la cola elevada evita el
  −1 cm que aparecía en las sentadas antes de ajustarla).
- Runtime: tests `pet3d` + frontend en verde, `tsc --noEmit`, build y
  `qa:budget`; `GLTFLoader` parsea el GLB final (54 anims, 48 huesos,
  30 morphs).
- Clon limpio: `build_glb.py` reproduce el mismo SHA-256 y `verify_*` pasan.
