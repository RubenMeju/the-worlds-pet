# Pip V5.1 — activo vigente (V5 final + pasada de animación)

Único activo de la mascota en runtime:
`apps/web/public/pet/pip-baby-v5-rig.glb` (`?v=9`). Esta carpeta es
autocontenida: no importa nada de `legado/`.

## Ficha del activo

| Dato | Valor |
|---|---|
| GLB público | `apps/web/public/pet/pip-baby-v5-rig.glb` |
| SHA-256 | `89136f660ff11abe8bf81f3cb486fba1bf6fa5bea4ed6df5b5a94fd10e577887` |
| Tamaño | 5.425.236 bytes (presupuesto ≤ 5.500.000) |
| Mallas / vértices / triángulos | 37 / 27.589 / 54.938 |
| Esqueleto | 52 joints (47 deformantes + `root` + 4 twist inertes) |
| Morphs | 30 canónicos (153 shape keys no-Basis en el `.blend`) |
| Animaciones | 54 = 31 corporales + 16 `face_*` + 7 `viseme_*` |
| Materiales / texturas | 19 / 5 imágenes embebidas |
| FPS de autoría | 30 |
| Pose de dormir | 3/4, cabeza sobre las patas; contactos verificados en el GLB |

## Estructura

```text
pip-baby-v5/
├── README.md                     # este archivo
├── author_v51.py                 # pasada V5.1 de contacto/expresividad (una vez sobre V5)
├── build_glb.py                  # build canónico .blend -> GLB (+ clips faciales + compactado)
├── face_clips.py                 # generador autocontenido de face_*/viseme_*
├── sync_from_glb.py              # herramienta de procedencia (una vez)
├── qa_v5.py                      # QA de contacto por pata/bucles/pasos/gestos
├── glb_pose_report.py            # informe de la pose de dormir sobre el GLB
├── verify_glb_v5.py              # contrato completo del GLB
├── verify_sources.py             # hashes + archivos versionados del manifiesto
├── SOURCE_MANIFEST.json/.md      # hashes, papeles y cómo regenerar
├── sources/
│   ├── pip_baby_v5_character.blend   # FUENTE ÚNICA (geometría, rig, 31 clips V5.1)
│   └── pip_baby_v5_base.blend        # base de autoría sin clips (referencia)
└── qa/qa_v5_report.json          # último QA (31/31 clips OK, reglas V5.1)
```

## Regenerar el GLB final

Requisitos: Blender 5.3 (Flatpak `org.blender.Blender` o binario `blender`).

```bash
flatpak run org.blender.Blender -b -P art/mascot-design/pip-baby-v5/build_glb.py
python3 art/mascot-design/pip-baby-v5/verify_glb_v5.py
python3 art/mascot-design/pip-baby-v5/verify_sources.py
flatpak run org.blender.Blender -b -P art/mascot-design/pip-baby-v5/qa_v5.py
```

- El build escribe directamente en `apps/web/public/pet/pip-baby-v5-rig.glb` y
  es determinista (mismo SHA-256 en dos ejecuciones).
- Para una salida de prueba: `... build_glb.py -- --out /tmp/pip-v5-test.glb`.
- `build_glb.py` normaliza el fin de las pistas NLA (evita que el exporter
  pierda el último frame por `125.999992`) y compacta `bufferViews`
  duplicados (~80 KB recuperados).
- Si se toca el `.blend` canónico, hay que actualizar su hash en
  `SOURCE_MANIFEST.json`; si cambia el GLB, también `?v=` en
  `apps/web/src/pet3d/expressions.ts` y los tests de contrato.

## V5.1 — qué cambió sobre V5 final

`author_v51.py` aplicó capas aditivas deterministas sobre las 31 acciones
(no cambia huesos, morphs, nombres ni número de clips):

- **Contacto por pata (2 mm):** `idle_breath`, `idle_bored`, `stand_idle`,
  `speaking_base`, `listening_base`, `eat_chew`, `affection_nuzzle`,
  `confused_hmm`, `curious_tilt`, `idle_look`, `idle_sniff`; en `greet_wave` y
  `think_paw` solo las patas de apoyo.
- **Respiración/vida:** más rango de pecho/columna en `idle_breath`
  (`chest` 1,7°), `idle_bored` (0,9°) y `stand_idle` (1,5°), con cola y orejas.
- **`listening_base`:** cabeza/cuello ~9,6°/6,3° con inclinación, orejas
  erguidas y cola (antes máx. 2,9°).
- **`speaking_base`:** acentos de cabeza/pecho (4,0°) y hombros, sin tocar
  los visemas.
- **`eat_chew`:** cabeza baja (11,1° de rango) con masticación de cuello/torso.
- **`affection_nuzzle`:** nuzzle real hacia el hombro (cabeza 16,7°, cuello
  8,2°, cola 10,4° y orejas relajadas).
- **`think_paw`:** la pata delantera derecha se levanta hasta ~28,6 cm y se
  mantiene visible junto a la bufanda (brazo `arm_R_1` 84,1° de rango), con
  cabeza ladeada hacia la pata.
- **`walk_loop` / `trot_loop`:** zancada real en el sitio (cadena de pata
  desplazada ±S/2, `S=0,16 m` / `0,14 m`) con la pata en apoyo fijada al
  suelo (≤3 mm) y la de vuelo manteniendo su elevación: 8,5/6,5 cm en paso y
  10,0/7,5 cm en trote. Se añadió curl de dedos en vuelo.
- **Runtime de locomoción:** `WALK_STRIDE_FACTOR=0.129`,
  `TROT_STRIDE_FACTOR=0.198` (medidos sobre la zancada real), umbral de trote
  0,30 y topes de `timeScale` 2,5 / 3,0 para sincronizar sin patinaje.

`author_v51.py` se niega a reaplicarse sobre un `.blend` con
`pip_anim_version == "5.1"`. Para rehacer V5.1 desde cero hay que partir de la
fuente V5 (`git show pip-v5-final:art/mascot-design/pip-baby-v5/sources/pip_baby_v5_character.blend`).

## Procedencia

1. V5 final (`pip-v5-final`): GLB `fbdc0a…` regenerado desde la fuente canónica
   (31 acciones importadas del golden `607eb5…` + 23 clips faciales).
2. V5.1 (`pip-v5.1-final`): `author_v51.py` sobre esa fuente + build canónico →
   GLB `89136f…` (`?v=9`). Clips faciales/visemas siguen con diferencia 0
   respecto al golden; los 31 corporales parten del golden y solo cambian los
   canales descritos arriba.

## QA de V5.1

- `verify_glb_v5.py`: `valid: true` (37 mallas, 30 morphs, 52 joints,
  54 animaciones, 16 `face_*`, presupuesto y pose de sueño).
- `qa_v5.py`: 31/31 clips OK con reglas nuevas: contacto por pata (≤6 mm en
  patas de apoyo), despegue de marcha/trote, `think_paw`/`greet_wave` con pata
  levantada, y rangos mínimos de gesto; informe en `qa/qa_v5_report.json`.
- Runtime: tests `pet3d` (146) + resto web (235 en total), `tsc --noEmit`,
  build y `qa:budget` en verde.

## Qué NO se tocó en esta pasada

El contrato de 52 joints, 30 morphs y 54 animaciones se congela. La mejora
artística (fidelidad a `ejemplo.png`, malla, peluche, orejas/cola) y la limpieza
profunda de rig/optimización quedan para V6. Los informes históricos que
originaron V5 están en `../legado/pip-baby-v5-historico/`; V4 y anteriores en
`../legado/`.
