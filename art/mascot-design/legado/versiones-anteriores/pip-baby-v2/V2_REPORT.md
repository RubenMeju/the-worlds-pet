# Pip Bebé V2 — Informe de la segunda iteración

> Carpeta independiente `art/mascot-design/versiones-anteriores/pip-baby-v2/`
> (movida el 2026-12-30 desde `art/mascot-design/pip-baby-v2/`). La V1
> (`versiones-anteriores/pip-baby-v1/`) y las exploraciones anteriores no se han tocado.

## 1. Análisis previo: referencia vs V1

Comparando `ejemplo.png` con el blockout V1 (`BLOCKOUT_EVALUATION.md`), los defectos
prioritarios eran: ojos tipo pegatina con arco de pestaña leído como ceja; boca ovalada
de sorpresa en vez de sonrisa en medialuna; orbe pegado a la oreja con el rizo abierto;
pies traseros indistinguibles de las manos de frente; colores lavados (sRGB sin
convertir); bufanda con aspecto de tubo salvavidas; hocico plano sin volumen.

## 2. Mejoras aplicadas en V2

| Defecto V1 | Corrección V2 |
|---|---|
| Arco de pestaña = ceja pegada | Párpado superior anatómico: casquete sólido recortado (cubre ~25 % del ojo), sin línea falsa |
| Ojos pequeños, altos, iris claro | Ojos más grandes y bajos como la referencia; pupila grande casi fundida con iris violeta profundo; brillos más finos |
| Boca ovalada de sorpresa | Sonrisa en medialuna (elipsoide hundido: asoma la creciente inferior) + lengua integrada + comisuras |
| Hocico plano | Volumen facial por remesh: puente nasal, manzanas de mejilla y hocico mayor; cabeza más ancha y redondeada |
| Orbe contra la oreja, rizo abierto | Rizo cerrado y redondo; el orbe cuelga dentro del bucle, despegado de la oreja |
| Pies traseros ocultos | Pies traseros más fuera y adelante; dedos mayores con surcos esculpidos entre ellos (manos y pies diferenciados) |
| Colores lavados | Conversión sRGB→lineal correcta + lavanda más profunda |
| Bufanda «tubo» | Anillos más finos y ceñidos, pliegues senoidales más marcados, extremo con onda de tela y material de lana (sheen + bump procedural de punto) |
| Peluche plano | Principled con **sheen 0,55 + subsuperficie 0,35** en el pelaje (sin texturas pintadas todavía) |
| Orejas tipo perro (V1 tardía) | Más largas (0,50 m) y caídas (droop 0,30), interior melocotón mayor |

Sin cambios de alcance: no hay rig, ni animaciones, ni otras etapas; el GLB no trae
morph targets (la vida en web sigue siendo la respiración/rebote de raíz ya existente).

## 3. Artefactos entregados

```
art/mascot-design/versiones-anteriores/pip-baby-v2/
├── pip_baby_blockout_v2.blend      ← editable, escena única Pip_Baby (39 objetos, verificado headless)
├── pip_baby_v2.glb                 ← 2,3 MB · 33 mallas · 13 materiales · ~114k tris · sin animación
├── build_pip_baby_v2.py            ← reproducible: blender -b --python build_pip_baby_v2.py -- --clean-render
├── V2_REPORT.md                    ← este informe
└── renders/
    ├── v2/                         ← front / side / three_quarter / presentation / silhouette
    ├── v2/comparison_v1_v2.png     ← V1 frente a V2
    ├── v2_iter1_lidfix/            ← iteración intermedia archivada (párpado corregido)
    └── web/                        ← capturas reales en la app (ver §5)
```

## 4. Integración web (cambios mínimos, sin rediseñar la app)

| Archivo | Cambio |
|---|---|
| `apps/web/public/pet/pip-baby-v2.glb` | Copia del GLB exportado (2,3 MB) |
| `apps/web/src/pet3d/expressions.ts` | Entrada `pip-v2` («Pip V2») **por defecto**; se conservan Nimbo/Pip/Lumi/Mo en el selector; fallback a la primera entrada |
| `apps/web/src/pet3d/PetCanvas3D.tsx` | Encuadre más protagonista: ocupación 80 %→92 % y exposición 0,92→1,02 (la normalización de escala/origen/luces ya existía y se reutiliza) |
| `apps/web/src/styles.css` | Lienzo más grande: 30×23 rem en escritorio (antes 22×16), 17 rem de alto en móvil (antes 13) |
| `apps/web/src/pet3d/PetViewport.tsx` | Solo comentario actualizado; el fallback CSS, el selector y el botón de vista provisional quedan intactos |
| `apps/web/src/frontend.test.tsx` | Test de la prueba 3D actualizado al nuevo defecto (Pip V2) y al selector de 5 |

La mascota CSS sigue siendo el fallback mientras carga y si el GLB falla
(`modelState === "error"` muestra el placeholder y el aviso, como antes). Chat,
preguntas, enseñanza, historial y autenticación no se han tocado.

## 5. Pruebas ejecutadas

- `pnpm typecheck` ✅ · `pnpm test` ✅ **26/26** · `pnpm build` ✅ (el GLB viaja a
  `dist/pet/pip-baby-v2.glb`; aviso preexistente de tamaño de chunk, sin relación).
- GLB parseado: 33 mallas, 13 materiales, ~114k tris, sin nodos Cube fantasma,
  sin animaciones.
- **Verificación visual real** sobre el dev server ya en marcha
  (`localhost:5173` + backend `127.0.0.1:8001`) con Chromium headless por CDP,
  esperando al canvas WebGL real:
  - `renders/web/web_desktop.png` — Pip V2 grande, centrado, selector en «Pip V2», chat intacto debajo.
  - `renders/web/web_mobile.png` (390×844) — mascota grande sin recortes (orejas y antena completas).
- El `.blend` V2 se verificó abriéndolo en headless: una sola escena `Pip_Baby`.

## 6. Limitaciones honestas

1. **Sigue siendo escultura procedural por código**, no modelado a mano: la cara se
   acerca mucho a la referencia (ojos, boca, orbe, orejas), pero el hocico conserva un
   leve aire «perrito» y las orejas son más de galgo que las felinas de la imagen.
2. **Sin pelo real ni texturas pintadas**: el peluche es sheen+subsuperficie; el bump
   de lana procedural no viaja en el GLB (la bufanda en web es color plano por bandas).
3. **El orbe en three.js se ve más pálido** que en los renders de Blender (ACES +
   emisión del glTF); dorado legible, no luminoso como en la referencia.
4. **Sin rig ni morphs**: en la web no parpadea por morph (no hay); respira y salta por
   la raíz como con los demás modelos. Las expresiones por acción del canvas no le
   aplican a este GLB.
5. **114k tris / 2,3 MB**: aceptable en local; para producción habría que bajar a
   ~40–60k tris (el script ya exporta con decimación a copias, basta bajar el objetivo).
6. El nombre visible bajo la mascota (`Mascota`) viene de la BD existente, no del modelo.

## 7. Cómo evaluarlo

El dev server ya estaba en marcha: abre **http://localhost:5173/** — Pip V2 aparece
por defecto, grande y centrado; el selector conserva las otras criaturas y el botón
«Vista provisional» alterna al fallback CSS. Sin commit ni despliegue (por instrucción).
