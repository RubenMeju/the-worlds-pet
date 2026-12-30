# Plan para reconstruir el cuerpo de Pip V4 (fase cuerpo)

> **ESTADO: EJECUTADO** (iteración 9). Se corrigió `add_ellipsoid_to_bm` para
> generar elipsoides cerrados y manifold, se añadió `check_watertight` y la
> verificación obligatoria de que el torso existe en todas las bandas z, se
> construyó el torso en pera + relleno de grupa + base de cuello unidos por
> remesh voxel con caderas y pies traseros, se enterró la raíz de la cola en la
> grupa y se revisó en frontal, trasera, lateral, tres cuartos y primer plano.
> Resultado verificado: `PipV4_Body` pasa las 4 bandas del torso (267/210/195/
> 301 vértices), es cerrado, GLB válido (114 804 tris) y la web muestra cuerpo
> continuo sin fondo entre las patas y con la cola sujeta.

> Objetivo: que Pip tenga un cuerpo troncal real, orgánico y unido a caderas,
> patas delanteras, traseras y cola, con una lectura lo más parecida posible a
> `ejemplo.png`. Sin tocar V1/V2/V3, sin commit/push y sin servicios de pago.

---

## 0. Diagnóstico actual (ya verificado en la escena viva)

- `PipV4_Body` tiene 9 008 vértices y bbox `x[-0.356..0.356] z[0.003..0.518]`,
  pero **no tiene torso**: no hay vértices en la columna central `z≈0.3–0.4`;
  en `|x|<0.07` solo aparecen ~63 vértices residuales en `z≈0.2`.
- Lo que existe como `PipV4_Body` son en realidad **muslos + pies traseros +
  un fragmento mínimo**. El torso desapareció.
- **Causa raíz**: `add_ellipsoid_to_bm()` genera los elipsoides **abiertos por
  el polo norte**. En la banda final del polo (`j == nv - 1`) el triángulo se
  crea con un vértice repetido (`rows[nv-1][i]` dos veces), `bmesh` lanza
  `ValueError`, se ignora y queda un agujero circular en el polo. Al unir
  torso + caderas + pies con `join_remesh` (remesh voxel), el torso (malla no
  cerrada) colapsa a ~16 vértices mientras las caderas/pies sobreviven.
- Consecuencias visibles (las que reportaste):
  1. Entre las patas delanteras se ve el fondo → no hay pecho/vientre detrás.
  2. La cola nace en el aire detrás de la cadera izquierda → no hay grupa que
     la sujete.
  3. Cabeza + bufanda parecen flotar sobre dos columnas y dos bolas laterales.
  4. El cuerpo no tiene la silueta compacta en pera de `ejemplo.png`.

---

## 1. Anatomía objetivo según `ejemplo.png` (pose sentada)

Referencia visual (panel héroe y pose de pie):

- **Torso compacto en pera**, íntegramente lavanda (sin parche blanco ovalado):
  - Más ancho en caderas/cintura baja y más estrecho en hombros.
  - Pecho redondeado que sube hasta esconderse bajo la bufanda (sin cuello
    visible); la base de la cabeza/bufanda debe apoyarse sobre él sin huecos.
  - Vientre suave y ligeramente hacia delante, visible **entre** las patas
    delanteras y alrededor de ellas.
  - Espalda redondeada que llega hasta la grupa y deja salir la cola.
- **Caderas/muslos**: grandes masas ovaladas a los lados del torso, fundidas
  con él (no esferas pegadas); pies traseros hacia delante con 3 deditos,
  flanqueando a las patas delanteras.
- **Patas delanteras**: dos columnas cortas y gruesas que nacen de los hombros
  bajo la bufanda, ligeramente por delante del vientre, con manos redondas y
  3 deditos. Deben verse **diferenciadas** del torso (sombra/línea de
  separación natural), pero su parte superior debe quedar integrada en el
  pecho, no flotando.
- **Cola**: pluma gruesa que sale de la grupa baja izquierda (detrás del
  muslo), con la raíz **dentro** del torso/cadera; curva elegante hacia arriba
  y a la izquierda, sin hueco ni efecto de flotar.
- **Proporciones** (escala V4: altura sentada hasta coronilla ≈ 1.03; cabeza
  ancho ≈ 0.70):
  - Altura del torso desde el suelo hasta debajo de la bufanda ≈ 0.52–0.55.
  - Ancho máximo del torso+caderas ≈ 0.52–0.56 (≈ 0.78–0.82 × cabeza).
  - Ancho del torso solo a la altura del pecho ≈ 0.30–0.34.
  - Fondo del pecho hacia delante (y ≈ −0.16 a −0.19) por detrás de las patas
    delanteras (que llegan a y ≈ −0.36 en las manos).
  - Profundidad del torso (pecho–espalda) ≈ 0.34–0.38.
- **Color/material**: lavanda principal ligeramente más profundo que la cabeza
  (`#AA84DB` aprox.), con degradado muy suave más claro/rosado en pecho y
  vientre si se integra sin riesgo (nunca un óvalo blanco duro). Sheen +
  subsurface + rugosidad de peluche, coherente con brazos y muslos.

---

## 2. Fases de ejecución

### Fase A — Corregir la base geométrica (obligatorio antes de tocar el cuerpo)

1. **Reescribir `add_ellipsoid_to_bm` / generación de elipsoides** para que
   sean 100 % cerrados y manifiold:
   - Un solo vértice de polo sur y uno de polo norte compartidos, unidos por
     abanicos de triángulos a los anillos adyacentes; sin vértices duplicados
     ni triángulos degenerados.
   - Alternativa robusta: generar una esfera UV paramétrica con polos
     compartidos y aplicar radios/rotación/deformación por vértice.
2. Añadir helper de verificación `check_watertight(ob)`:
   - 0 aristas de borde, 0 aristas no-manifold, volumen firmado > 0.
   - Se ejecuta sobre **cada** primitiva antes del remesh y aborta el build si
     alguna falla.
3. Aplicar la corrección a **todos** los elipsoides del modelo (torso, caderas,
   pies, dedos, manos, nariz, lengua, brillos), no solo al torso. Re-renderizar
   para confirmar que cara, nariz y lengua no regresan (deben mejorar incluso).
4. Verificar que `join_remesh` conserva cada componente: tras el remesh,
   comprobar que existe volumen en la columna central (`|x|<0.08`) en
   `z = 0.12, 0.22, 0.32, 0.42, 0.50` y que el bbox y el volumen son los
   esperados. Añadir un assert que falle si el torso vuelve a desaparecer.

### Fase B — Construir el torso y unirlo a caderas y pies traseros

Volúmenes propuestos (coordenadas V4, frente = −Y, arriba = +Z):

| Pieza | Centro | Radios (x,y,z) | Notas |
|---|---|---|---|
| Torso/pera | (0, +0.012, 0.315) | (0.175, 0.165, 0.255) | Deformación tipo pera: ensanchar x/y hasta ~1.22 en la mitad inferior (`z<0.12`), estrechar hombros arriba; panza suave hacia −Y (≈0.025); pecho hacia −Y bajo la bufanda; cima del domo en z≈0.57 para entrar en la bufanda; base en z≈0.06 |
| Muslo L/R (conservar, revisar solape) | (±0.205, +0.028, 0.185) | (0.145, 0.175, 0.180) | Debe solapar claramente con el torso en x≈0.16–0.20 para que el remesh los fusione sin cuello |
| Pie trasero L/R | (±0.220, −0.108, 0.070) | (0.122, 0.185, 0.074) | Con 3 dedos; revisar que el talón conecte con el muslo |
| Relleno de grupa/espalda baja | (0, +0.105, 0.205) | (0.155, 0.105, 0.115) | Volumen de transición para que espalda baja, caderas y raíz de cola no queden huecos |
| Cuello/base bajo bufanda | (0, +0.005, 0.505) | (0.125, 0.120, 0.095) | Asegura continuidad hombros–bufanda–cabeza sin verse (queda tapado por la bufanda) |

Proceso:
1. Unir torso + relleno de grupa + muslos + pies + dedos traseros.
2. **Voxel remesh** ~0.010–0.0115 → **Smooth** (8–12 iteraciones, factor
   0.75–0.85) para fusionar transiciones (sin costuras visibles) → **Decimate**
   a ~16–20k tris.
3. Tallar surcos de dedos en los pies traseros (mantener el método actual de
   desplazamiento gaussiano).
4. Comprobar desde frente que el torso rellena el hueco entre patas y que
   sobresale entre la bufanda y las caderas.

### Fase C — Integrar patas delanteras y cola

1. **Patas delanteras**:
   - Repasar también su remesh con los elipsoides ya cerrados; mantenerlas
     como objetos separados para que se lean como extremidades diferenciadas.
   - Subir/extender el inicio del brazo bajo la bufanda/hombro (`z≈0.50`,
     `x≈±0.105`, `y≈−0.06`) para que se solape con el pecho y no parezca
     pegado por delante; el hombro queda oculto por la bufanda.
   - Manos ligeramente más redondas y hacia delante (como en la referencia),
     con 3 dedos visibles.
2. **Cola**:
   - Extender la raíz de la cola hacia dentro de la grupa/muslo izquierdo:
     nuevo primer punto dentro del cuerpo (p. ej. `(-0.045, +0.115, 0.195)`),
     radio inicial ~0.065–0.075, y continuar la curva actual hacia
     `(-0.11, +0.185, 0.165) → … → punta (-0.43, 0.085, 0.49)`.
   - Dos opciones (elegir tras probar):
     a) **Recomendada**: cola separada con raíz bien enterrada en la grupa
        (mismo material, solape ≥ 0.08) → conserva la curvatura suave y evita
        que el remesh deforme la punta.
     b) Unir solo el primer tramo de la cola al remesh del cuerpo para una
        transición aún más orgánica (más costoso de afinar).
   - Verificar desde atrás, lateral y tres cuartos que no hay luz/hueco entre
     cola y grupa.

### Fase D — Materiales y sombreado del cuerpo

- Material de cuerpo = peluche lavanda V4 (`#AA84DB`, sheen + subsurface +
  bump en Blender; en GLB sheen). Debe casar con brazos, caderas y cabeza.
- Opcional (solo si queda natural y no ensucia el GLB): degradado muy suave
  más claro/rosado en pecho y vientre mediante textura/vértice color, **sin
  forma de óvalo blanco** (la referencia es casi todo lavanda).
- Si se usa textura nueva: generarla con PIL en `make_textures_v4.py` y
  exportar copia JPEG limpia sin ICC (lección aprendida de V4).
- Mantener la bufanda tapando la unión cuello/hombros.

### Fase E — Renders, gates de revisión y comparación con `ejemplo.png`

Generar en cada iteración (vía Blender MCP, `bpy.ops.render.render`):

- `front`, `side`, `three_quarter`, `back` (nueva), `face` y `presentation`.

Gates obligatorios antes de dar por buena la fase:

1. **Frontal**: no se ve el fondo entre las patas delanteras; hay pecho/vientre
   detrás; se ve continuidad bufanda → torso → caderas; la cola sale de detrás
   de la cadera izquierda sin hueco.
2. **Tres cuartos**: volumen único y suave torso-cadera-pata; sin esferas
   pegadas ni costuras; manos y pies diferenciados.
3. **Lateral**: silueta en pera reconocible (pecho, barriga, grupa), cola
   integrada, brazo naciendo del hombro.
4. **Trasera**: espalda redonda, grupa llena, raíz de cola unida, bufanda y
   orejas correctas.
5. **Primer plano**: la cara no ha empeorado (ojos, párpados, hocico, boca,
   textura de cabeza intactos).
6. **Comparación**: actualizar `comparison_ref_v2_v3_v4.png` y comparar
   frontal/3-4 con el panel héroe de `ejemplo.png`; el torso debe leerse como
   el peluche compacto de la referencia.
7. **Chequeo automático**: `PipV4_Body` con vértices en la columna central en
   todos los niveles z; malla cerrada; sin componentes perdidos; `verify_glb.py`
   en verde.

### Fase F — Exportación y web

- Reconstruir ejecutando `build_pip_baby_v4.py` en el Blender vivo vía
  `execute_blender_code`, guardar `pip_baby_v4.blend` (texturas empaquetadas),
  exportar GLB (JPEG limpios sin ICC) y copiar a
  `apps/web/public/pet/pip-baby-v4.glb`.
- `python3 verify_glb.py` y `pnpm --dir apps/web typecheck && test && build`.
- Capturas reales con Chromium/CDP en escritorio (1440×1100) y móvil
  (390×844): confirmar que ya no se ve el fondo entre las patas y que la cola
  no flota.
- Guardar capturas en `renders/web/` y actualizar `V4_REPORT.md` y las
  comparativas. No tocar V1/V2/V3, no hacer commit/push/deploy.

---

## 3. Riesgos y mitigaciones

| Riesgo | Mitigación |
|---|---|
| El remesh vuelve a perder el torso | Corregir cierres de polos + asserts de agua-tightness y de presencia de vértices por bandas z antes/después del remesh |
| Costura dura entre torso y muslos | Solape amplio + remesh voxel + smooth; validar en 3/4 y trasera |
| Cola aún flotante o con costura | Raíz enterrada ≥0.08 dentro de la grupa (o unir primer tramo al remesh) y revisión trasera/lateral |
| Patas delanteras “pegadas” o fusionadas | Mantenerlas como mayas independientes con hombro dentro del pecho bajo bufanda y sombra natural de separación |
| Perder la cara actual | No tocar `pip_v4_shape.py` salvo lo estrictamente necesario; re-render de `face` y comparativa de rostro |
| Textura/GLB gris en web | Copias JPEG limpias sin ICC + `verify_glb.py` + captura web real |
| Peso/triángulos | Objetivo cuerpo ≤ 20k tris; total GLB ~115k o menos; texturas ya optimizadas (~3,1 MB) |

---

## 4. Orden de trabajo recomendado

1. Corregir generador de elipsoides + helper `check_watertight` (Fase A).
2. Montar torso + grupa + caderas + pies traseros y validar que el torso
   sobrevive al remesh; primer render de control (Fase B).
3. Integrar patas delanteras y raíz de cola (Fase C); iteración visual 1.
4. Ajustar silueta/proporciones contra `ejemplo.png` en frontal, 3/4, lateral
   y trasera (iteraciones 2–3).
5. Cierre: materiales, comparativas, GLB, web y documentación (Fases D–F).
