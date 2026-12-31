# Pip Bebé V4 — Informe de reconstrucción artística e integración web

> Carpeta independiente `art/mascot-design/pip-baby-v4/`. **V1, V2 y V3 no se
> han modificado** (siguen intactos en disco). No se ha hecho commit, push ni
> despliegue. Sin servicios de pago, sin créditos externos y sin IA local.
> Todo el modelado se ejecutó en el Blender 5.3 vivo mediante **Blender MCP**
> (`execute_blender_code`) y se verificó con renders propios inspeccionados
> visualmente.

---

## 1. Qué se descubrió en la referencia

El estudio completo está en [`REFERENCE_STUDY.md`](./REFERENCE_STUDY.md). En
resumen, `ejemplo.png` se inspeccionó visualmente a 1536×1024 y con recortes
ampliados de las tres poses (sentada, de pie saludando y dormida). Los
hallazgos que cambiaron el diseño respecto a V3 fueron:

- **Sí hay nariz**: un botón rosa triangular-redondeado entre los ojos, visible
  en las tres poses. V3 la había omitido por un falso «no visible».
- **Sí hay boca abierta con lengua rosa** en la pose héroe y de pie; V3 la había
  reducido a una mancha oscura tipo bigote.
- **El parche facial es crema-rosado cálido**, degradado sobre mejillas y
  mentón, con **rubor** y **cejas de pelusa lila más oscuro**; no una mancha
  blanca plana.
- **Los ojos son grandes, oscuros y húmedos**: pupila casi negra, iris
  violeta profundo, esclerótica en medialuna externa/inferior, **párpado
  superior grueso oscuro** (no pestañas postizas) con pliegue de piel lila y
  **doble brillo** (principal arriba-izquierda + secundario abajo-derecha).
- **Las orejas son anchas, en forma de vela/pétalo, gruesas y cóncavas**, con
  rodete lila y gran cuenca interior **coral → melocotón**; se despliegan hacia
  fuera y abajo. No son orejas largas de conejo/perro como en V3.
- **La antena es un tallo grueso y afelpado** que nace de un mechón en la
  coronilla, se curva en gancho «C» y lleva el **orbe dorado incandescente
  ensamblado en la punta** (no flotando dentro de un bucle enorme).
- **La bufanda es de punto grueso teal/crema**, dos vueltas con volumen,
  extremo colgante al lado derecho del espectador y flecos; el relieve de tejido
  es muy visible.
- **El cuerpo es rechoncho**: torso lavanda (sin parche blanco en la barriga),
  muslos grandes, patas delanteras cortas y gruesas con 3 deditos, pies
  ovalados hacia delante y **cola plumosa gruesa** curvada hacia arriba.
- **Acabado y luz**: peluche suave con fuzz/subsurface, luz cálida de
  atardecer y relleno frío; el orbe es el único acento cálido saturado.

---

## 2. Defectos detectados en V3 (y V2)

| Aspecto | V2 | V3 | Por qué no bastaba |
|---|---|---|---|
| Proporciones | Cabeza ultrachibi esférica | Ratios medidos correctos | La métrica coincidía, pero la **forma** no: cabeza ovoide sin mofletes, cuerpo/patas largos |
| Rostro | Ojos saltones con pestañas de muñeca, boca con labios raros | Sin nariz, boca tipo bigote, parche blanco plano, sin cejas | La cara no se reconocía como Pip |
| Ojos | Brillos y pestañas artificiales | Aro blanco tipo pegatina, sin párpado carnoso | Mirada artificial |
| Orejas | Largas caídas tipo perro | Estrechas, planas, colgantes, interior pálido | Cambiaba la especie percibida |
| Antena/orbe | Rizo alto y orbe pálido | Tubo fino enorme con orbe suelto dentro y sin luz | Perdía el rasgo firma |
| Cuerpo | Rechoncho pero con extremidades fusionadas | Flaco, con parche blanco ovalado inventado y pies de conejo | Anatomía incorrecta |
| Cola | Tubo grueso | Tubo fino de alambre | Silueta pobre |
| Bufanda | Tubo liso celeste/blanco | Dos donuts lisos y tira plana | Sin apariencia textil |
| Material/luz | Plástico mate, fondo gris | Plástico mate, fondo gris, colores lavados | Sin atractivo emocional ni calidez |

**Conclusión:** V3 confundió coincidencia de medidas con fidelidad artística.
V4 reconstruye el volumen, la expresión y los materiales a partir de la lectura
visual de la referencia.

---

## 3. Qué se construyó en V4

### 3.1 Geometría orgánica

| Pieza | Construcción V4 |
|---|---|
| **Cabeza** | Malla paramétrica de 128×84 segmentos deformada por campos gaussianos definidos en `pip_v4_shape.py`: mofletes laterales, papada suave, frente abombada, hocico ancho y bajo con almohadillas de labio, cuencas oculares, arcada superciliar y mentón. UV esférica propia y textura pintada en el mismo espacio deformado (parche crema + rubor + halo de hocico). Sin costura en el centro del rostro. |
| **Ojos** | Globos ovoides ligeramente hundidos y convergentes 8°, textura 512² generada por código (esclerótica, iris violeta 30–49°, pupila negra 0–30°, fibras radiales), clearcoat 1.0, **párpado superior oscuro grueso** siguiendo la superficie del globo, pliegue de piel lila por encima y párpado inferior fino. **Dos brillos 3D** emisivos (principal y secundario) sobre la superficie. |
| **Cejas** | Dos arcos de pelusa lila esculpidos con tubo cónico apoyado en la superficie real de la frente. |
| **Nariz** | Botón rosa redondeado-triangular (elipsoide deformado: más estrecho abajo, surco superior), subsurface + brillo suave. |
| **Boca** | Cavidad abierta en «D» dulce con borde continuo (sin esquinas rotas), marrón vino oscuro, integrada por debajo de la piel (borde hundido, centro hacia fuera), **lengua rosa** plana dentro y labio inferior suave. |
| **Orejas** | Malla paramétrica cerrada de 28×16 con perfil de ancho tipo pétalo, **cuenca cóncava real** (cup 0.086, roll 0.040), grosor variable con rodete grueso y panel interior coral→melocotón con textura radial; base insertada en el cráneo y caída hacia fuera-abajo. |
| **Antena y orbe** | Tubo orgánico con radio decreciente (0.062→0.036) y gancho «C» más corto y grueso, mechón de 4 pelusas en la base, orbe dorado emisivo (radio 0.078) ensamblado en la punta. |
| **Cuerpo** | **Torso en pera** (más ancho en caderas, estrecho en hombros, barriga y pecho al frente, grupa atrás) + **relleno de grupa** + **base de cuello bajo la bufanda** + dos muslos + dos pies traseros con 3 deditos, unidos mediante **remesh voxel + suavizado + decimación** (18 000 tris) y surcos de dedos esculpidos por desplazamiento. Verificado cerrado y con torso presente en todas las bandas z. Sin parche blanco inventado. |
| **Patas delanteras** | Dos objetos independientes (brazo grueso + mano + 3 dedos) unidos por remesh voxel con surcos entre dedos (4 200 tris cada uno): extremidades diferenciadas y visibles. |
| **Cola** | Tubo orgánico de radio variable (pluma gruesa, 0.11 de radio máximo) con curva elegante hacia arriba a la izquierda y **raíz enterrada dentro de la grupa/muslo** para que no flote. |
| **Bufanda** | Dos vueltas elípticas con sección achatada, ondulación de pliegues y UV de tejido; extremo colgante ondulado con grosor (solidify + subsurf) al lado derecho del pecho y 5 flecos teal. Textura de punto grueso + **mapa normal** exportado al GLB. |

### 3.2 Texturas procedurales locales (`make_textures_v4.py`)

Todas se generan con PIL/numpy sin IA ni servicios externos:

- `head_albedo` 1024²: lavanda liso con micro-pelusa, parche facial crema-rosado, rubor en mejillas y halo rosado de hocico; ruido periódico para evitar costura UV.
- `eye_albedo` 512²: esclerótica, iris violeta oscuro con fibras y anillo limbal, pupila casi negra.
- `inner_ear` 512²: degradado coral profundo → melocotón con pliegues radiales suaves.
- `scarf_albedo` + `scarf_normal` 1024²: punto grueso de columnas «V» con rayas anchas teal/crema y mapa normal derivado de la altura.
- `backdrop` 512²: degradado vertical azul-violeta → rosa → melocotón para el ciclorama.
- Copias `.jpg` limpias (sin perfil ICC) incrustadas en `.blend` y GLB.

### 3.3 Materiales

19 materiales: peluche lavanda (sheen + subsurface + bump), cabeza con textura, interior de oreja coral (subsurface), cejas, ojo con clearcoat, brillos emisivos, párpado oscuro, pliegue lila, nariz y lengua con subsurface/brillo, boca vino, bufanda con textura + normal, flecos teal, orbe emisivo dorado. En el GLB viajan `KHR_materials_sheen`, `KHR_materials_clearcoat` y `KHR_materials_emissive_strength`; el bump procedural de Blender es solo para render local.

### 3.4 Iluminación y puesta en escena del render

- Ciclorama «infinity cove» emisivo con gradiente vertical (sin horizonte duro) y plataforma cilíndrica con bisel.
- Key cálida, fill fría, rim cálido + rim frío, luz puntual naranja en el orbe y **bloom** de composición (Blender 5.3: grupo `CompositorNodeTree` con `Glare > Bloom`).
- Tone mapping **Standard** con exposición controlada para mantener pasteles saturados; 5 vistas: frontal, lateral, tres cuartos, primer plano de rostro y presentación.

### 3.5 Iteraciones realizadas (registro real)

| Iteración | Qué se vio en los renders | Corrección aplicada |
|---|---|---|
| 1 | Base reconocible pero textura de cabeza moteada, ojos azul claro, boca en «V» con lengua saliente, orejas planas, antena alta y fina, halo con discos duros, cuerpo largo, colores lavados, fondo con corte | Reescritura de forma de cabeza (mofletes), boca redondeada, orejas más gruesas y cóncavas, gafas de párpado pegadas al globo |
| 2 | Boca y orejas mejor; **sobreexposición** por luces/bloom; parche facial demasiado blanco | Se acotó y cálido el parche, se redujo malla/ruido, se corrigió la exposición y el bloom |
| 3 | Aún demasiado brillante/blanco; párpados flotantes | Se descubrió que las luces seguían a 520 W por edición fallida; se redujeron y se ajustó el sheen |
| 4 | Demasiado oscuro (48 W) | Subida a punto medio (190 W) con tone mapping Standard |
| 5 | Ya legible y atractivo; seam vertical en la frente, orejas claras, orbe lima, boca pequeña | Ruido periódico + upsample con padding circular, iris más oscuro/grande, orejas más coral y caídas, boca/nariz más grandes, orbe más naranja |
| 6 | Seam eliminado, boca y mejillas mejores; horizonte duro de fondo, orbe todavía amarillo limón | Fondo convertido en ciclorama curvo, orbe dorado con halo, cejas y párpados más gruesos, patas más gruesas |
| 7 | Ya muy cerca de la referencia; orbe con halo suave; fondo limpio | Ajuste final de luz/pelaje y empaquetado de texturas |
| 8 | Web: texturas grises por ICC inválido de los JPEG de Blender y tono apagado | JPEG limpios con PIL, iluminación Neutral, halo del orbe con sprite aditivo + luz puntual |
| 9 | **El torso faltaba**: se veía el fondo entre las patas delanteras y la cola flotaba. Diagnóstico: `add_ellipsoid_to_bm` dejaba abierto el polo norte de los elipsoides; el remesh voxel colapsaba el torso | Generador de elipsoides cerrado (polos compartidos), `check_watertight` y assert de torso por bandas z; torso en pera + relleno de grupa + base de cuello; raíz de cola dentro de la grupa; brazos con hombro dentro del pecho; nuevas vistas trasera y primer plano verificadas |

### 3.6 Corrección del cuerpo (iteración 9)

Tras la primera integración se detectó que `PipV4_Body` no contenía torso (solo
muslos, pies traseros y un fragmento mínimo), por lo que se veía el fondo entre
las patas delanteras y la cola quedaba flotando. **Causa raíz**: la función
`add_ellipsoid_to_bm` generaba elipsoides abiertos por el polo norte (el
triángulo de cierre se descartaba con un vértice repetido); el remesh voxel
colapsaba el torso. **Solución**:

- `add_ellipsoid_to_bm` reescrita con anillos interiores y polos sur/norte
  compartidos (mallas agua-tight); `check_watertight` valida cada primitiva.
- Torso en pera (centro `(0, 0.014, 0.315)`, radios `(0.178, 0.165, 0.255)` con
  deformación de caderas/hombros, barriga y pecho), relleno de grupa, base de
  cuello bajo la bufanda, muslos y pies traseros unidos por remesh voxel
  (`voxel 0.0105`, smooth 8, decimado a 18 000 tris).
- Verificación automática: la columna central del cuerpo tiene 267/210/195/301
  vértices en las bandas z `0.12–0.22 / 0.24–0.34 / 0.36–0.46 / 0.47–0.55` y la
  malla es cerrada; se añadió render `back` para comprobar grupa y raíz de cola.
- Cola: raíz movida dentro de la grupa/muslo `(-0.035, 0.105, 0.195)` con radio
  0.060 creciente hasta la pluma; sin hueco en frontal, trasera y 3/4.
- Brazos: hombro subido a `(±0.100, −0.050, 0.505)` dentro del pecho, bajo la
  bufanda, manteniendo las patas delanteras como extremidades diferenciadas.

Resultado visual: el fondo ya no se ve entre las patas; hay pecho/vientre
continuo detrás de ellas, la grupa une caderas, espalda y cola, y la silueta
frontal es la de un peluche compacto como `ejemplo.png`.

---

## 4. Herramientas de Blender MCP utilizadas (reales)

Verificado en vivo al inicio: `get_addon_status` → **Blender 5.3.0**, addon 2.9,
protocolo 22 (el servidor espera 23; aviso, funciona por fallbacks),
`libraries`/`generators`/`media`/`render_cloud` **OFF** (no se usaron ni se
contrataron servicios). `get_scene_info` confirmó la escena abierta y luego la
escena nueva `Pip_V4`.

| Herramienta | Uso real |
|---|---|
| `get_addon_status` | Diagnóstico inicial de versión/capacidades |
| `get_scene_info` | Inspección de escena antes y después de construir |
| `execute_blender_code` | **Herramienta principal**: creación de escena/materiales/mallas, remesh, mapas de normales, luces, cámara, render con EEVEE, guardado de `.blend`, exportación GLB y consultas de API de Blender 5.3 |
| `look` | Se intentó al final; falló por un fallo del addon 2.9 con su archivo temporal (`/tmp/blender_look_*.png`). No se actualizó el addon sin autorización. **Los renders se generaron igualmente dentro de Blender con `bpy.ops.render.render` y se revisaron visualmente con el visor de imágenes.** |

Todos los renders de `renders/v4/` y el `.blend`/GLB salieron de ejecuciones
reales en el Blender vivo, no solo de scripts teóricos.

---

## 5. Pruebas ejecutadas

- **GLB** (`python3 verify_glb.py` → `valid: true`): 3 087 916 bytes, 35 nodos,
  35 mallas, 19 materiales, 5 texturas JPEG embebidas **sin ICC**, 114 804
  triángulos, atributos POSITION/NORMAL/TEXCOORD_0, extensiones sheen/clearcoat/
  emissive_strength, 0 animaciones, 0 cámaras, 0 luces, sin `Cube` fantasma.
- **`.blend`**: escena `Pip_V4`, 43 objetos (37 mallas), colecciones
  `00_STUDIO`, `02_BODY`, `02_FACE`, `03_SIGNATURE`, `04_SCARF`, 7 imágenes
  empaquetadas (`packed`) para que el archivo sea autocontenido.
- **Revisión visual de renders** en cada iteración (frontal, lateral, tres
  cuartos, primer plano y presentación): se corrigieron proporciones, rostro,
  ojos, párpados, boca, orejas, antena, orbe, bufanda, fondo, exposición y
  saturación hasta la versión final.
- **Comparativas**: `renders/v4/comparison_ref_v2_v3_v4.png` y
  `renders/v4/comparison_faces_ref_v2_v3_v4.png` (referencia, V2, V3 y V4).
- **Web (Chromium real vía CDP sobre `http://localhost:5173/`)**:
  - Escritorio 1440×1100 y móvil 390×844 (DPR 2): Pip V4 carga, canvas WebGL
    presente, aviso de carga desaparece, sin recortes de orejas/antena.
  - Selector: opciones `Pip V4, Pip V3, Pip V2, Nimbo, Pip, Lumi, Mo`; por
    defecto `pip-v4`; cambio a `pip-v3`, vuelta a `pip-v4` y recarga correcta.
  - Fallback: botón «Vista provisional» muestra el placeholder CSS y oculta el
    canvas; «Vista 3D» vuelve a cargar el GLB.
  - **Fix importante descubierto en pruebas reales**: los JPEG que exportaba
    Blender llevaban un perfil ICC que Chromium rechazaba al decodificar
    (`createImageBitmap` fallaba silenciosamente y GLTFLoader dejaba los
    materiales sin textura, renderizándolos grises). Se re-codificaron las
    texturas con PIL (JPEG limpio) y se verificó que `material.map` existe en
    los 4 materiales texturizados.
  - Capturas reales guardadas en `renders/web/web_desktop.png` y
    `renders/web/web_mobile.png`.
- **Frontend**: `pnpm --dir apps/web typecheck` ✅ · `test` ✅ **26/26** ·
  `build` ✅ (se conserva el aviso preexistente de tamaño de chunk).

---

## 6. Integración web (cambios mínimos y acotados)

| Archivo | Cambio |
|---|---|
| `apps/web/public/pet/pip-baby-v4.glb` | GLB final (mismo archivo que `art/mascot-design/pip-baby-v4/pip_baby_v4.glb`) |
| `apps/web/src/pet3d/expressions.ts` | Entrada `pip-v4` («Pip V4») **por defecto**; se conservan Pip V3, Pip V2, Nimbo, Pip, Lumi y Mo |
| `apps/web/src/pet3d/PetCanvas3D.tsx` | Tone mapping `NeutralToneMapping` (evita el lavado gris de ACES), luces reequilibradas con rim cálido/frío, **halo del orbe** (sprite aditivo procedural + luz puntual local) y ajuste de emisivo del orbe. Se conserva el resto de la lógica de carga, respiración, salto, parpadeo y limpieza |
| `apps/web/src/pet3d/PetViewport.tsx` | Solo comentario actualizado a V4; el fallback CSS, el selector y el botón 2D/3D quedan intactos |
| `apps/web/src/frontend.test.tsx` | Test de la prueba 3D actualizado a `pip-v4` y selector de 7 criaturas |

No se tocó chat, preguntas, enseñanza, historial, autenticación, estilos ni
otras funcionalidades. La app sigue disponible en **http://localhost:5173/** con
Pip V4 por defecto.

---

## 7. Limitaciones honestas

1. **Modelado procedural por código**, no escultura manual: la calidad es de
   peluche/toy estilizado de alta lectura, no de esculpido Pixar con
   micro-asimetrías hechas a mano. El cuerpo ya es un volumen continuo (torso,
   grupa, caderas, patas y cola integrada), aunque sin pelaje real por hebras.
2. **Sin pelo real ni groom**: el peluche se consigue con sheen, subsurface,
   bump procedural (solo Blender) y texturas suaves; el GLB no lleva bump
   procedural ni subsurface, aunque sí textura de punto + normal map.
3. **Sin rig, morph targets ni clips**: igual que V3, la vida en el canvas es
   respiración/hop de raíz. No se han implementado otras etapas ni XP/niveles.
   El modelo no trae expresiones propias para cambiar a ojos cerrados/sueño.
4. **Tamaño**: 114 804 triángulos y 3,09 MB; es fluido en escritorio y en el
   móvil probado, pero para producción convendría decimar a ~60–70k tris.
5. **Fidelidad**: V4 mejora mucho la cabeza, ojos, hocico, orejas, antena,
   bufanda y silueta, pero sigue siendo algo más «juguete liso» y con ojos un
   poco más saltones que la referencia; las orejas podrían caer aún más y el
   pelaje podría tener más fuzz de silueta. La referencia no ofrece vistas
   laterales/traseras ortográficas, así que esos ángulos son interpretación.
6. **Halo del orbe**: en Blender es bloom de composición; en la web es un
   sprite aditivo + luz puntual añadidos en Three.js (no viajan en el GLB, donde
   el orbe sí lleva emisión y clearcoat).
7. **`look` de Blender MCP** no funcionó por el desajuste de addon 2.9/Protocolo
   22–23; no se actualizó el addon porque modifica la instalación y requiere
   autorización. La verificación visual se hizo con renders reales de Blender y
   capturas reales de la web revisadas con el visor de imágenes.
8. **Sesión de Blender**: el Blender vivo queda con la escena `Pip_V4` abierta;
   los archivos V1/V2/V3 en disco no se tocaron.

---

## 8. Artefactos y reproducción

```
art/mascot-design/pip-baby-v4/
├── pip_baby_v4.blend              ← escena Pip_V4 (texturas empaquetadas)
├── pip_baby_v4.glb                ← GLB final (3,09 MB · ~114,6k tris · 19 mats)
├── build_pip_baby_v4.py           ← construcción completa (MCP / bpy) + renders + GLB
├── make_textures_v4.py            ← texturas locales (PIL/numpy)
├── pip_v4_shape.py                ← función de forma de la cabeza compartida
├── verify_glb.py                  ← validación del GLB
├── make_comparisons.py            ← láminas comparativas
├── REFERENCE_STUDY.md             ← estudio visual de ejemplo.png
├── BODY_PLAN.md                   ← plan y cierre de la fase cuerpo
├── V4_REPORT.md                   ← este informe
├── textures/                      ← PNG maestros + JPG limpios + backdrop
└── renders/
    ├── v4/                        ← front / back / side / three_quarter / face / presentation
    │                                + comparison_ref_v2_v3_v4.png
    │                                + comparison_faces_ref_v2_v3_v4.png
    └── web/                       ← web_desktop.png · web_mobile.png (reales)
```

Reproducción:

```bash
cd art/mascot-design/pip-baby-v4
python3 make_textures_v4.py
# En el Blender vivo vía Blender MCP (execute_blender_code):
#   exec(compile(open("build_pip_baby_v4.py").read(), "build_pip_baby_v4.py", "exec"),
#        {"__name__": "__main__", "__file__": ".../build_pip_baby_v4.py"})
python3 verify_glb.py
python3 make_comparisons.py
```

---

## 9. Valoración frente a los criterios de aceptación

| Criterio | V3 | V4 |
|---|---|---|
| Fidelidad artística | Otro personaje con ratios parecidos | Mucho más cerca: mofletes, nariz, boca abierta, cejas, parche crema, orejas cóncavas, orbe en punta, bufanda de punto |
| Anatomía 3D | Esfera + piezas | Volumen orgánico continuo (cabeza deformada, cuerpo por remesh, orejas cerradas con cuenca, párpados y brillos 3D) |
| Calidad del rostro | Sin nariz, boca-bigote | Nariz, boca dulce con lengua, rubor, cejas y hocico integrado |
| Expresividad de ojos | Aro blanco con pestañas postizas | Iris profundo, párpado carnoso, pliegue y doble brillo |
| Volumen del hocico | Hocico plano inexistente | Montículo frontal + almohadillas + mentón |
| Naturalidad de orejas | Largas/planas | Anchas, gruesas, cóncavas, coral degradado |
| Antena y orbe | Tubo fino con orbe suelto | Gancho orgánico grueso, orbe dorado emisivo con halo y luz |
| Bufanda | Tubo liso celeste | Punto teal/crema con relieve normal map, pliegues y flecos |
| Silueta | Conejo delgado | Peluche rechoncho con orejas vela, cola pluma y orbe |
| Personalidad / atractivo | Frío/artificial | Cálido, tierno y reconocible como Pip |
