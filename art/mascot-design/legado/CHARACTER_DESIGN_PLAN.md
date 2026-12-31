# THE WORLD'S PET — Plan de diseño de personaje
## Una sola criatura, cuatro etapas de vida — y construcción del bebé

> **Estado:** documento de diseño para aprobación. **No se ha modelado nada.**
> **Alcance de esta fase:** análisis de `ejemplo.png`, diseño de las 4 etapas, plan detallado del bebé (etapa 1).
> Las etapas infantil, adolescente y adulta **no** se construyen ahora.
> Etiquetas usadas en todo el documento: **[OBSERVADO]** = visible en la referencia ·
> **[PROPUESTA]** = decisión creativa mía, pendiente de tu aprobación · **[PENDIENTE]** = decisión tuya.

---

## 1. Análisis de `ejemplo.png`

### 1.0 Qué es realmente la imagen (importante)

`ejemplo.png` **no es un turn-sheet ni una hoja de personaje**: es un mockup de interfaz
con tres paneles de la misma criatura («Pip», según el texto del panel grande):

| Panel | Pose | Qué aporta al diseño |
|---|---|---|
| Izquierda (grande) | Sentada de frente/¾ sobre una roca, Tierra nocturna detrás, saluda al espectador | Pose héroe, cara frontal, paleta nocturna |
| Arriba-derecha | De pie sobre la roca al atardecer, ojos cerrados riendo, una pata levantada saludando | Postura erguida, expresión «alegría», silueta lateral de la antena |
| Abajo-derecha | Dormida en prono, barbilla sobre las patas delanteras, «Z z z» | Expresión «sueño»: párpados cerrados en curva, antena caída |

En los selectores de UI aparecen además Nimbo, Lumi y Mo: son **mascotas alternativas
descartadas por la nueva dirección** (una sola criatura para toda la humanidad), no
parte del diseño. No deben contaminar la identidad.

**Inconsistencias de la referencia** [OBSERVADO]: al ser imagen generada, el número y
forma de las extremidades varía entre paneles (en el panel dormido las patas delanteras
parecen «manos» entrelazadas; en el de pie, la pata levantada tiene deditos que en el
panel grande no existen). Las orejas cambian ligeramente de ángulo y la cola solo se ve
en dos paneles. La referencia fija **identidad, paleta y tono**, no anatomía de producción:
la anatomía hay que resolverla y fijarla en el diseño (§3–4).

### 1.1 Silueta y anatomía [OBSERVADO]

- Criatura pequeña, compacta, de inspiración felina/«criatura de peluche» sentada sobre
  las patas traseras, con el torso erguido en forma de pera.
- **La silueta la mandan tres elementos:** antena curvada con orbe (arriba), orejas
  enormes laterales (anchura total ≈ 2,2× la anchura de la cabeza) y cola gruesa que
  curva hacia un lado a ras de suelo.
- Cabeza mucho más ancha que el torso; las mejillas forman la parte más ancha del cuerpo.
- Cuello invisible: la cabeza se apoya casi directamente sobre el torso, camuflado por
  la bufanda y las mejillas.

### 1.2 Proporciones (panel grande, estimadas por perspectiva — no hay vista ortográfica)

| Medida | Valor aproximado |
|---|---|
| Altura de cabeza (barbilla→coronilla) / altura total sentada (sin antena) | ≈ 55 % |
| Anchura de cabeza / anchura del torso | ≈ 1,4× |
| Envergadura de orejas / altura total | ≈ 75 % |
| Diámetro del orbe luminoso / anchura de cabeza | ≈ 25 % |
| Altura del conjunto con antena / altura sin antena | ≈ 1,25× |

Es una proporción **bebé/chibi extrema**: la cabeza es más de la mitad del cuerpo.

### 1.3 Rostro y expresividad [OBSERVADO]

- Cara baja y ancha: ojos grandes situados por debajo del Ecuador de la cabeza,
  hocico muy corto y plano, sin nariz marcada (solo una insinuación mínima).
- Boca abierta en sonrisa amplia en el panel héroe: interior rojo oscuro, lengua rosa,
  comisuras altas. En el panel de pie, risa con ojos cerrados en arco invertido.
- Sin cejas visibles. La expresión descansa en ojos, boca, inclinación de cabeza,
  orejas y antena — eso simplifica el rig (§7) y es un rasgo a preservar.

### 1.4 Ojos [OBSERVADO]

- Enormes: cada ojo ≈ 18 % de la anchura de la cabeza y ≈ 22 % de su altura.
- Iris/pupila casi fundidos en un violeta-azul muy oscuro, casi negro, con un fino
  borde más claro arriba; no se distingue frontera pupila/iris (efecto «ojo de peluche
  brillante» de animación).
- **Doble reflejo** en cada ojo: un brillo redondo grande arriba-izquierda y uno menor
  abajo-derecha — es lo que da la sensación de «mirada viva» y humedad.
- Párpado superior con línea de pestaña oscura y fina que le da forma almendrada
  suave; pestañas como tales: ninguna visible.
- En sueño, el párpado cerrado es una curva gruesa y limpia (una sola línea), muy
  icónica y fácil de riggear.

### 1.5 Antena y esfera luminosa [OBSERVADO] — el rasgo firma

- Una sola antena central que nace en la coronilla, gruesa en la base y afilándose.
- Describe una curva en forma de cayado/báculo (un rizo abierto de ~270°) y la esfera
  cuelga en el extremo, como una luciérnaga o una lámpara.
- Esfera dorada, emisora de luz cálida con halo suave (bloom). Es el **único acento
  cálido** de una paleta fría: por eso «manda» en la imagen.
- La antena es a la vez silueta, fuente de luz narrativa y potencíal actuador expresivo
  (curiosidad = se inclina; sueño = se cae; aprendizaje = se endereza).

### 1.6 Orejas, extremidades, manos, pies y cola [OBSERVADO]

- **Orejas:** muy grandes, triangulares-redondeadas, inclinadas hacia fuera y abajo,
  con la punta redondeada. Interior de color rosa-melocotón claro, borde fino. Recuerdan
  a gato + elefante + murciélago a la vez; esa ambigüedad es parte del encanto y no
  hay que «resolverla» hacia un animal concreto.
- **Patas delanteras:** cortas columnas verticales al sentarse, terminan en patas
  redondas sin dedos definidos (panel héroe). En el panel de pie, la pata levantada
  muestra 3–4 deditos — **[PROPUESTA]** unificar: patas con tres bultos de dedos muy
  suaves, esculpidos, no articulados.
- **Patas traseras/pies:** al sentarse forman dos grandes masas ovaladas plantígradas
  a los lados (muslos) con pies hacia delante; actúan de base estable.
- **Cola:** gruesa, peluda, sale por detrás y curva a un lado a ras del suelo, punta
  redondeada hacia arriba. Visible en panel héroe y en el dormido; oculta al estar de pie.

### 1.7 Bufanda [OBSERVADO]

- Prenda ineludible de identidad: tela de punto rayada en verde azulado/turquesa
  (#54B8B2 aprox.) y crema, envuelta dos vueltas al cuello con un extremo colgando
  sobre el pecho (con flecos pequeños en el extremo). En el bebé es deliberadamente
  **sobredimensionada** (cubre cuello y parte del pecho): refuerzo de ternura.

### 1.8 Materiales, texturas y acabado [OBSERVADO]

- Pelaje tipo peluche/peluche de diseño: superficie mate, muy suave, sin hebra visible;
  el volumen se lee por luz rasante y un **fuzz perimetral** (rim light peludo en los
  bordes, sobre todo orejas y cola).
- Acabado de render tipo «película de animación familiar»: subsurface ligero en orejas
  (transluz rosada), ojos con clearcoat brillante, orbe emisivo con bloom.
- No hay costuras, parches ni accesorios más allá de la bufanda.

### 1.9 Colores [OBSERVADO, muestreo visual aproximado]

| Zona | Color aprox. | Uso |
|---|---|---|
| Pelaje principal | Lavanda pálido `#D9C6EC` | Cabeza, torso, cola, orejas (exterior) |
| Pelaje sombra | Lila medio `#B79BD8` | Dorso, laterales, con degradado suave |
| Interior de oreja | Rosa melocotón `#F3BFC0` | Cara interna de orejas |
| Hocico / mejillas | Lavanda casi blanco `#EFE6F7` + rubor rosa difuso | Zona facial inferior |
| Bufanda | Turquesa `#4FB3B0` + rayas crema `#DFF3EC` | Cuello y pecho |
| Orbe | Dorado `#FFD66E` emisivo | Antena — único color cálido |
| Ojos | Violeta oscuro `#2E2448` → casi negro | Mirada |
| Boca | Rojo oscuro `#7A2E3B`, lengua rosa `#E88CA0` | Sonrisa abierta |

### 1.10 Qué la hace adorable y memorable [OBSERVADO + juicio]

1. **Contraste de escala:** cabeza/orbe/orejas enormes sobre cuerpo mínimo = señal
   universal de «bebé que cuidar».
2. **Antena-orbe**: silueta única en negro a 32 px y metáfora visual del aprendizaje
   (una luz que se enciende al descubrir el mundo encaja con el producto).
3. **Bufanda sobredimensionada**: objeto de apego; da escala y «invierno acogedor».
4. **Mirada**: ojos desproporcionados con doble brillo = atención total al usuario.
5. **Ambigüedad animal**: felino/oruga/elefante sin ser ninguno — universal y sin
   referencias culturales. Riesgo a vigilar: que no derive en «gato genérico con
   antena» ni recuerde a IP existentes; la orejas bajas y anchas y el hocico plano
   deben mantenerse alejados de cualquier felino concreto **[PROPUESTA]**.

---

## 2. Identidad visual propuesta

**[PROPUESTA]** Fijar como invariantes de identidad («ADN» que ninguna etapa puede romper):

1. Una sola antena curva con **una** esfera dorada luminosa.
2. Orejas laterales enormes, caídas, con interior rosa-melocotón.
3. Bufanda rayada turquesa/crema (la prenda evoluciona, la prenda no desaparece).
4. Ojos violeta-oscuros desproporcionados con doble brillo.
5. Hocico plano, boca pequeña de sonrisa abierta, mejillas dominantes.
6. Cola gruesa curva a ras de suelo.
7. Paleta fría lavanda/turquesa con un único acento cálido: el orbe.
8. Postura base: torso erguido sobre patas traseras plantígradas sentadas; patas
   delanteras como «brazos» expresivos cortos (resuelve las poses de la referencia
   sin cambiar el número de extremidades).

**[PENDIENTE — tu decisión]** Nombre: la referencia lo llama **«Pip»**. Propongo
conservarlo provisionalmente en archivos y diseño, sin darlo por cerrado.
Otros dos micro-rasgos de originalidad que propongo y que **no** están en la referencia:
(a) un único colmillito inferior diminuto, asimétrico, visible al sonreír;
(b) dos líneas festoneadas muy suaves en el interior de la oreja. Ambos se pueden
descartar sin coste en la etapa de blockout.

### 2.1 Auditoría de exploraciones anteriores (referencia, no base de construcción)

| Fuente | Qué es | Qué conservar como aprendizaje | Por qué no es la base |
|---|---|---|---|
| `art/creature-exploration/round-01` (Little Cloud/Wonder/Soft Spirit/Tiny Being) | 4 conceptos metaball/lathe | La antena rizada de «Little Wonder» ya ganó en identidad a 32 px; método de colocar la cara por raycast sobre la superficie real | Son 4 mascotas alternativas, la dirección actual es **una** criatura |
| `round-02` (Ember/Abyss/Moon, estilo videojuego) | 3 personajes con sistema facial completo | Sistema de ojos por capas + párpados por rotación + biblioteca de bocas + tabla de expresiones (`RIGGING.md`): **método reutilizable** directamente en el bebé | Lenguaje «juego», no el peluche cinematográfico de la referencia; son tres personajes |
| `round-03` («Luma», crecimiento 4 etapas) | Cervatillo con estrella, pecas, cuernos de terciopelo, bufanda teal; 52 %→33 % de cabeza | La tabla de proporciones por edad y la idea de vestuario que madura; honestidad de su `EVALUATION.md` (peso GLB 6 MB, manos mitón, sin AO horneado) | Otra especie y otra identidad (cuernos/estrella). Se reutiliza el **método de crecimiento**, no el diseño |
| `mascota-claude/` round 01 (Nimbo/Pip/Lumi/Mo) — movida fuera del repo el 2026-12-30, intacta | 4 prototipos con shape keys | Catálogo de shape keys faciales ensayado (párpados, boca, mejillas) | Cuatro mascotas distintas; su «Pip» (espiral de helecho) no es el Pip de la referencia |

**Conclusión:** el proyecto ya ha demostrado el pipeline completo (modelado procedural
en Blender → GLB → evaluación). Esta fase nueva lo aplica al diseño de `ejemplo.png`,
sin tocar ningún archivo anterior.

---

## 3. Diseño comparativo de las cuatro etapas

**Principio [PROPUESTA]:** el crecimiento NO es escalar el bebé. Cambian proporciones,
anatomía y lenguaje corporal; permanecen las 8 invariantes de §2. Cada etapa es una malla
nueva con el mismo rig, materiales y convenciones de nombres (rediseñar, no deformar).

| Rasgo | 1 · BEBÉ (a construir) | 2 · INFANTIL | 3 · ADOLESCENTE | 4 · ADULTA |
|---|---|---|---|---|
| Cabeza / altura total corporal | **≈ 55 %** | ≈ 47 % | ≈ 39 % | ≈ 34 % |
| Carácter | Dependiente, asombrado | Juguetón, primer «yo» | Torpe, intenso, vergonzoso | Serena, protectora, sabia |
| Hocico | Plano, casi inexistente; boca baja | Ligeramente marcado; botón de nariz visible | Hocico definido, puente nasal suave | Hocico completo y elegante, sin perder blandura |
| Ojos | Gigantes (≈22 % de la cabeza), redondos, mirada hacia arriba | Grandes, iris violeta ya distinguible de la pupila | Más almendrados, párpado superior con pliegue, mirada lateral expresiva | Calmos, párpado descansado a media altura, brillo doble siempre |
| Expresiones típicas | Asombro, sueño, alegría abierta, llanto-contenido (boca en «o» pequeña) | Curiosidad (cabeza ladeada), entusiasmo, travesura | Vergüenza (orejas caídas, mirada baja), concentración, rebeldía suave | Afecto tranquilo, atención, preocupación leve |
| Antena | Corta, gruesa, rizo cerrado (~270°); orbe grande relativo (≈25 % cabeza), luz cálida constante | Rizo abierto tipo espiral (~180°); orbe mediano, parpadea con la curiosidad | Más larga y recta, curva en «S» juvenil; orbe menor, montura de dos anillos en la base | Curva elegante y estable; orbe «linterna» de luz serena, ligeramente mayor que en teen |
| Orejas | Máximas: caídas, anchas, punta redondeada; interior melocotón liso | Se levantan un poco en la base; festón suave interior | Más largas y estrechas; una punta ligeramente doblada (asimetría adolescente) | Largas, erguidas con caída noble, contorno festoneado definido |
| Extremidades | Cortas: patas delanteras como columnas; pies traseros grandes (base) | Dedos suaves definidos (3), brazos ya «de gesto» | Largas y desgarbadas, gestos grandes | Proporcionadas, gestos medidos; manos con dedos cortos y blandos |
| Cola | Corta-gruesa, curva lateral al suelo | Más larga, punta con zona clara | Pluma esponjosa con franja clara cerca de la punta | Larga y barrida, punta crema (eco de la raya de la bufanda) |
| Bufanda | Sobredimensionada: 2 vueltas, extremo largo hasta el pecho (manta de apego) | 1,5 vueltas, extremo más corto, flecos | 1 vuelta con nudo lateral, más fina | Collarín tejido limpio + extremo corto con hilo dorado (eco del orbe) |
| Pelaje | Uniforme, muy suave; barriga/hocico apenas más claros | Mejillas con mechones suaves; parche de pecho claro | Dorso ligeramente más oscuro con motas tenues que se «aprenden» | Degradado completo dorso oscuro → barriga clara; mechones de mejilla definidos |
| Postura base | Sentada siempre | Sentada / erguida para saludar | Erguida, encorvada ligera de vergüenza | Erguida noble o con una pata apoyada (postura de guía) |

**Lectura de conjunto:** la criatura pasa de «luz que parpadea al descubrir» (bebé) a
«linterna estable que acompaña» (adulta). La antena cuenta la historia sin cambiar de sitio.

---

## 4. Diseño detallado del bebé (etapa 1)

**[PROPUESTA]** Medidas de diseño normalizadas (altura total corporal sentada, sin antena = 1,00):

| Pieza | Especificación |
|---|---|
| Cabeza | Altura 0,52 · anchura 0,58 · mejillas = punto más ancho; frente domo alto, cara aplanada suave |
| Ojos | Centros a ±0,16 de anchura, a media altura de la cara; diámetro ≈ 0,13 (≈22 % de la altura de cabeza) |
| Hocico | Protuberancia baja y ancha (0,20 de ancho) centrada bajo los ojos; nariz = plaquita rosa-marrón mínima |
| Boca | Ancla cerrada: sonrisa pequeña; abierta: media luna con lengua; colmillito inferior único **[PENDIENTE]** |
| Orejas | Base a los lados de la coronilla, caída lateral; envergadura total ≈ 1,05; grosor sustancial (nada de láminas finas) |
| Antena | Nace en coronilla ligeramente desplazada atrás; curva vertical cerrándose sobre el lado derecho del espectador como en la referencia; longitud ≈ 0,35 |
| Orbe | Esfera Ø ≈ 0,13 (25 % de la anchura de cabeza), dorada emisiva |
| Torso | Pera sobre patas traseras; cuello oculto por bufanda; pecho claro apenas sugerido |
| Patas delanteras | Cortas, verticales al sentarse; terminan en patas ovaladas con 3 bultos de dedos suaves |
| Patas traseras/pies | Dos masas-almohada laterales sentadas; pies plantígrados hacia delante Ø≈0,16 |
| Cola | Sale baja trasera, curva al suelo hacia la izquierda del espectador (como la referencia), punta redondeada hacia arriba |
| Bufanda | Dos vueltas al cuello (torus deformado), extremo frontal largo con 5 flecos cortos |

Silueta objetivo: a 64 px deben leerse **orbe + orejas + bufanda** sin confundirse con
ningún otro personaje del proyecto.

---

## 5. Plan de modelado en Blender (bebé)

### 5.1 Auditoría real de herramientas (verificado en vivo, 30-12-2026)

Blender MCP está conectado y operativo. Lo comprobado con llamadas reales esta sesión:

| Herramienta MCP | Estado real | Uso en este proyecto |
|---|---|---|
| `get_addon_status` | ✅ Blender **5.3.0**, addon 2.9, protocolo 22 (servidor espera 23: aviso, funciona por fallbacks) | Diagnóstico |
| `get_scene_info` | ✅ La escena abierta ahora es **`Round03_Growth`** (285 mallas, activa «Adult_Head»): **no trabajar sobre ella** | Inspección sin modificar |
| `execute_blender_code` | ✅ bpy/bmesh/mathutils completos en el Blender vivo | **La herramienta principal**: modelado procedural, materiales, rig, animación, exportación |
| `look` | ✅ Renders de viewport/cámara/ángulos/tiras de frames | Revisión visual de cada gate |
| `search_assets` / `import_asset` | ⚠️ Existem en el catálogo pero Poly Haven/Sketchfab/Poly Pizza están **OFF** | No usar (sin librerías externas) |
| `generate_3d`, `rig_model` (servicios), `generate_gaussian_world` | ⚠️ Tripo/Hunyuan/Hyper3D/Meshy/World Labs **OFF** y de pago | **Prohibidos por tu restricción** (sin crédito) |
| `generate_image`, `generate_video`, `render_cloud` | ⚠️ Nano Banana/MiniMax/RenderBoy **OFF** y de pago | Prohibidos; los renders de revisión son locales con `look` |

Telemetría: **off** (`telemetry_consent: false`). Nada sale de localhost.

**Limitaciones honestas (lo que el agente NO puede hacer):**
- No hay herramienta de **escultura interactiva** (brochas) ni de pintado de texturas/pesos
  a mano: todo se construye por código (perfiles, metaballs, campos de deformación por
  vértice, remesh voxel, desplazamiento procedural) y se corrige iterando con `look`.
  Ya es el método que funcionó en las rondas 01–03 y sus evaluaciones son la prueba de
  hasta dónde llega: lectura «juego/peluche» de calidad alta, **no** escultura manual de
  autor cuadro a cuadro.
- **Retopología manual** con edge-loops dibujados: no disponible. Alternativa probada:
  remesh voxel + decimación a cuads orientados, suficiente para peluche sin pliegues.
- El desajuste de protocolo 22/23 puede dar fallos puntuales; actualizar el addon a 2.12
  es un paso recomendado **que requiere tu autorización** (modifica la instalación).
- Blender no está en el PATH (flatpak) y el addon no funciona en modo background:
  Blender debe estar abierto con GUI durante todo el trabajo.

### 5.2 Método de construcción (sin «esferas pegadas»)

La consigna «nada de primitivas unidas» se cumple así, pieza a pieza:

1. **Volumen principal único:** cabeza+torso+patas traseras se construyen como un solo
   volumen orgánico (metaballs convertidos a malla **o** perfil lathe deformado por
   campos gaussianos en código: mejillas, hocico, frente, vientre, haunches), unidos con
   **remesh voxel** para que no haya costuras ni intersecciones visibles. Nada de
   «esfera de cabeza + esfera de cuerpo» reconocibles.
2. **Cara colocada por superficie, no «a ojo»:** ojos, nariz y boca se posicionan con
   raycast sobre la malla real y se alinean a la normal (método ya verificado en rondas
   anteriores).
3. **Orejas:** sólido esculpido desde un perfil extruido con grosor y bordes redondeados
   (solidify + subdiv), interior como pieza encajada ligeramente hundida, no lámina plana.
4. **Antena y cola:** curvas Bézier con **radio decreciente** (taper), convertidas a malla;
   la antena con su rizo completo en un plano ligeramente diagonal.
5. **Patas delanteras y pies:** tubos curvados con taper y extremos redondeados; los dedos
   son **bultos esculpidos** en la propia malla (surcos por desplazamiento), no cilindros pegados.
6. **Bufanda:** dos vueltas como torus deformado al cuello (asiento real sobre el cuerpo) +
   extremo colgante como malla de perfil con onda de tela; flecos como hebras cortas fundidas.
7. **Suavizado final:** subdivisión + shade smooth + escala de control de silueta en
   4 vistas ortográficas antes de pasar a materiales.

### 5.3 Escena y fuentes de verdad durante el modelado

- Archivo nuevo e independiente: `art/mascot-design/baby/source/pip_baby_master.blend`
  (escena `Pip_Baby` limpia: solo la criatura, cámara y 3 luces de estudio; **nunca**
  la escena `Round03_Growth` abierta actualmente).
- Script de construcción versionado (`build_baby.py`) para que cada versión sea
  reproducible, en la línea de los scripts de `mascota-claude/` — cada iteración se
  regenera por código y se corrige sobre las medidas, no con clics perdidos.
- Colecciones: `01_BODY`, `02_FACE` (ojos, párpados, nariz, boca), `03_SIGNATURE`
  (orejas, antena, orbe, cola), `04_SCARF`, `05_RIG`, `00_STUDIO`.

---

## 6. Materiales y texturas

| Material | Construcción | Notas |
|---|---|---|
| Pelaje lavanda | Principled: base `#D9C6EC`, **Subsurface 0,35** (radio rosado), **Sheen 0,6** lavanda claro, Roughness 0,9 | El fuzz «peluche» se logra con sheen + luz rasante; sin pelo real (ver §10) |
| Zonas (hocico, barriga, dorso) | Mapa albedo 2048² generado localmente (PIL/numpy, como en rondas 02–03) con degradados suaves + moteado fino; multiplicado por vertex colors si hace falta | Sin AO horneado todavía: degradado pintado (limitación conocida y aceptada en rondas previas) |
| Interior de oreja | Mismo sistema, rosa melocotón `#F3BFC0`, roughness 0,85 | Pieza separada encajada |
| Ojo | Esfera achatada: iris violeta oscuro con degradado radial por shader, pupila fundida, **Clearcoat 1,0 / Roughness 0,05**; brillos = dos discos emisivos blancos embebidos | El doble brillo es sagrado: no se delega a la iluminación |
| Párpados | Cáscaras de esfera lavanda con línea de pestaña (torus parcial fino oscuro) | Rotables para parpadeo/cierre feliz/sueño |
| Boca | Interior rojo oscuro + lengua rosa como piezas inset; bordes de labio en el pelaje | Variantes por shape key (§7) |
| Orbe | Emissive dorado `#FFD66E`, Emission 3–5, Clearcoat; punto de luz local **solo en escena de render** (no se exporta) | En web quedará como material emisivo |
| Bufanda | Lana: albedo rayado turquesa/crema + bump tejido procedural (brick/noise repetido), Roughness 1,0 | Rayas por UV a lo largo de la prenda |

Textura de producción para web: 1024² (la master de 2048² se conserva en `textures_source/`).

---

## 7. Rig y expresiones

**Armature** (nombres que heredarán las 4 etapas): `root → hips → spine → neck → head`,
`eye.L/R` (mirada por pivote), párpados por rotación sobre el pivote del ojo (método
validado en round-02), `ear.L/R` (2 huesos por oreja: base y punta), cadena de antena
(4 huesos, para lag secundario), `tail.01–03`, hombro/codo/pata delantera L/R,
cadera/pie trasero L/R, `scarf.01` (extremo colgante). Pesos por caída procedural por
vecindad de hueso + revisión de deformación en pose; el pintado a mano fina no está
disponible para el agente (§5.1).

**Shape keys de cabeza** (mínimas para el bebé): `Basis`, `blink.L/R` (o rotación de
párpado), `cheeks_happy`, `mouth.smile_closed`, `mouth.smile_open`, `mouth.o`,
`mouth.yawn`, `mouth.sad`. La biblioteca de bocas intercambiables de round-02 se
sustituye aquí por morphs reales sobre la malla de la cabeza (mejora ya prevista en
su `RIGGING.md`).

**Set de expresiones a entregar:** neutral, alegría (ojos en arco + boca abierta),
curiosidad (mirada arriba + cabeza ladeada + antena se inclina), sorpresa (boca «o» +
saltito), sueño (párpados cerrados + antena caída + respiración lenta),
tristeza suave (pestaña baja + comisuras down), excitación (bounce + antena vibrante).

---

## 8. Animaciones iniciales (solo bebé, clips cortos a 24 fps)

1. `idle` (bucle 4 s): respiración (escala de pecho sutil), parpadeo, mirada que sigue
   con micro-movimientos, balanceo de antena con lag, orejas con leve rebote.
2. `hello_wave` (2,5 s): saludo de la pata derecha, ojos de alegría, inclinación de cabeza.
3. `curious` (2 s): ladeo de cabeza + antena se endereza, mirada arriba.
4. `surprised` (1 s): squash & stretch con saltito y boca «o».
5. `sleepy` (bucle): cabeceo lento, párpados que cierran, respiración profunda,
   orbe atenúa su emisión (keyframe del material).
6. `bounce_happy` (bucle corto): dos saltitos sentada, cola golpea el suelo con lag.

Secundarios (antena, orejas, cola, fleco de bufanda) con desplazamiento senoidal
desfasado por hueso: es lo que separa un peluche «vivo» de una estatua.

---

## 9. Organización de archivos propuesta

```
art/mascot-design/
├── CHARACTER_DESIGN_PLAN.md          ← este documento
├── baby/
│   ├── source/pip_baby_master.blend  (escena de trabajo)
│   ├── source/build_baby.py          (construcción reproducible)
│   ├── textures_source/              (2048² master: albedo/roughness/normal)
│   ├── exports/pip_baby_v001.glb     (versión web; nunca sobrescribir v00x anteriores)
│   └── renders/v001/                 (front/side/rear/three_quarter/face/silhouette_64/expressions/animation_strip)
├── child/   (reservado: misma estructura, no crear hasta su fase)
├── teen/    (reservado)
├── adult/   (reservado)
└── shared/  (paleta.md, convenciones de rig/nombres, textura de bufanda reutilizable)
```

Exploraciones anteriores: `art/creature-exploration/round-01..03` eliminada el
2026-12-30 tras rescatar rig/animación reusable en `animation-reference/`
(`worldpet_growth.blend`, `RIGGING.md`, evaluaciones round-02/03, láminas de
expresiones y tiras de animación). `mascota-claude/` movida fuera del repo,
intacta. Nada de la aplicación web se tocó en esta limpieza.

---

## 10. Limitaciones técnicas (honestas)

1. **Escultura por código, no a mano** (§5.1): el resultado será un peluche estilizado
   de alta lectura (objetivo: nivel visual de las mejores rondas previas, 8–9/10 en
   ternura/silueta), no escultura Pixar con micro-asimetrías. La referencia es una
   imagen, no un modelo: igualarla al 100 % en primer plano no es prometible.
2. **Sin pelaje real** en la versión web: pelostrand no se exporta a glTF y dispararía
   el peso. Se sustituye por sheen + textura de hebras pintada en el albedo/normal.
   (Un groom de render para stills quedaría fuera de esta fase.)
3. **Peso objetivo del bebé web:** ≤ ~25–30 k tris, GLB ≤ ~2,5 MB, texturas 1024².
   Las rondas previas llegaron a 4–6 MB / 50–60 k tris: esta vez la decimación es
   parte del plan desde el blockout, no un parche final.
4. **Trampa conocida del exportador de Blender 5.3:** incluye siempre un nodo `Cube`
   fantasma de la escena por defecto (documentado en round-01). Se exportará desde
   escena limpia y se verificará el GLB tras exportar.
5. **Sin AO horneado** en v1 (degradados pintados, como en rondas 02–03); el AO real
   es mejora posterior si el resultado lo pide.
6. **Protocolo MCP 22 vs 23:** funciona por fallbacks (verificado), pero existe riesgo
   de fallos puntuales a mitad de construcción; la actualización del addon requiere
   tu OK expreso y un reinicio de Blender.
7. **La web no se integra en esta fase:** el GLB se entrega verificado por reimportación
   en Blender y revisión de renders; probarlo en three.js sería una fase posterior
   con tu aprobación (las rondas previas tampoco llegaron a probarlo en motor web).

---

## 11. Orden recomendado de ejecución (con gates de aprobación)

| Paso | Acción | Gate |
|---|---|---|
| 0 | Tus decisiones: nombre «Pip» sí/no · colmillito · festón en oreja · autorizar actualización del addon MCP | **Tu aprobación de este documento** |
| 1 | Crear escena/archivo nuevo `Pip_Baby` (sin tocar `Round03_Growth`) + blockout por código del volumen principal y siluetas ortográficas | Silueta legible a 64 px en negro (antena/orbe/orejas/bufanda) |
| 2 | Cara en detalle: ojos por capas colocados por raycast, párpados, nariz, boca | Primer plano de cara aprobado (es el paso de mayor riesgo) |
| 3 | Orejas, antena+orbe, cola, patas/pies, bufanda | 4 vistas + vista trasera terminada (nada de «espalda vacía») |
| 4 | Materiales y texturas locales §6; luz de estudio cálida/fría | Render héroe tipo referencia |
| 5 | Rig + shape keys + hoja de expresiones | Las 7 expresiones se leen en miniatura |
| 6 | Clips §8 con secundarios | Tira de frames de `look` sin interpenetraciones raras |
| 7 | Decimación, texturas 1024, exportación GLB desde escena limpia, verificación (sin Cube fantasma, triángulos, peso, reimportación) | GLB válido y ligero |
| 8 | Lámina final de presentación (lineup no: solo bebé, pero turntable completo + expresiones + siluetas) | **Tu aprobación antes de cualquier integración web** |

Cada gate: máximo 3 iteraciones de corrección antes de escalar al siguiente; si un
gate no se supera, se vuelve atrás, no se «avanza con deuda».

---

## 12. Criterios para evaluar la calidad del resultado

| Criterio | Cómo se mide | Umbral bebé |
|---|---|---|
| Identidad | Silueta en negro a 64/32 px; ¿se distinguen orbe, orejas, bufanda? | ✅ en los 3 tamaños |
| Ternura / atractivo | Hoja de renders revisada contra la referencia (§1) |Comparable a round-03 bebé (9/10 en su escala) sin copiarla |
| Cara | Primer plano 1:1: ojos con doble brillo, sin «pegatina», hocico sin costuras | Sin primitivas detectables en primer plano |
| Consistencia 3D | Front/side/back/¾: la espalda tiene orejas, cola, bufanda y antena resueltas | Ninguna vista «sin terminar» |
| Expresividad | Hoja de 7 expresiones a tamaño icono | 6/7 legibles a 64 px |
| Animación | Tiras de frames de los 6 clips | Secundarios con lag, sin pops de párpados |
| Técnica web | Tris, peso GLB, nº de materiales, texturas | ≤30 k tris · ≤2,5 MB · ≤8 materiales · 1024² |
| Originalidad | Comparación contra rondas previas y contra la referencia | Mismas invariantes §2, sin parecerse a Luma ni a ningún felino/IP concreto |

---

### Resumen de decisiones que necesito de ti (§11 paso 0)

1. ¿Confirmas el nombre **Pip** (el de la referencia) para la criatura única?
2. ¿Apruebas los dos micro-rasgos propuestos no presentes en la referencia
   (colmillito único inferior y festón interior de oreja) o los descartamos?
3. ¿Autorizas actualizar el addon de Blender MCP (2.9 → 2.12) antes de modelar,
   o preferimos trabajar con el protocolo 22 ya verificado?
4. ¿Apruebas este plan (proporciones §3–4, método §5, gates §11) para empezar
   **únicamente el blockout del bebé** tras tu OK explícito?
