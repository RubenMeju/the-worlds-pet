# Pip Bebé V3 — Primera pasada de reconstrucción medida sobre `ejemplo.png`

> Carpeta independiente `art/mascot-design/versiones-anteriores/pip-baby-v3/`
> (movida el 2026-12-30 desde `art/mascot-design/pip-baby-v3/`). V1, V2 y las
> exploraciones anteriores intactas. La base de esta versión NO es interpretación
> artística: son las medidas y la paleta extraídas programáticamente de la
> referencia (ver `REFERENCE_ANALYSIS.md`).

## Qué cambia respecto a V2 (y por qué)

| Aspecto | V2 | V3 (medido) |
|---|---|---|
| Proporción de cabeza | ~63 % de la altura (ultra-chibi) | **47 %** como en la referencia; el tamaño aparente lo dan las orejas y el rizo |
| Orejas | medianas, abanico lateral | **envergadura 2,2× cabeza**, colgando hasta el mentón, cara interna rosa mate dominante |
| Cara | toda lavanda | **parche facial pálido rosa-crema (#F2D9E0)** alrededor de ojos y hocico (nuevo) |
| Ojos | grandes, violeta claro iris | casi negros (#241733), brillo doble, separación 0,45× cabeza, al 46 % de la altura |
| Boca | medialuna + lengua + comisuras | medialuna oscura ancha **sin lengua ni comisuras ni nariz** (la referencia no los muestra) |
| Mejillas | — | **rubor rosa** a ambos lados del hocico (nuevo) |
| Antena | rizo estrecho y alto | rizo **ancho (0,64× cabeza)** y más bajo, orbe colgado dentro del bucle |
| Orbe | naranja saturado emisivo | **oro miel (#F0C993)** con glow suave |
| Cuerpo | ancho, lavanda pálido | **esbelto** (0,9× cabeza), lavanda apagado (#A585BC–#CBA8E4), pecho pálido rosado |
| Bufanda | teal claro | teal medio (#4E93AE), pliegues más marcados, extremo más largo |
| Cola | gruesa | más esbelta y elegante |

## Verificación contra la referencia (ratios medidos en render)

Ancho de cabeza 0,36 vs 0,35 · envergadura de orejas 0,70 vs 0,70 · ancho de
ojo 0,27 vs 0,27 · separación de ojos 0,42 vs 0,45 · rizo 0,67 vs 0,64 ·
cabeza/altura 0,47 vs 0,47. Los dos ojos se detectan como blobs oscuros en la
posición esperada y el orbe lee oro cálido RGB(233,206,180).

## Artefactos

```
art/mascot-design/versiones-anteriores/pip-baby-v3/
├── pip_baby_v3.blend            ← editable (escena Pip_Baby)
├── pip_baby_v3.glb              ← 2,4 MB · ~59k tris · 33 mallas · 14 materiales
├── build_pip_baby_v3.py         ← reproducible (blender -b --python … -- --clean-render)
├── REFERENCE_ANALYSIS.md        ← análisis métrico de ejemplo.png (fuente de todo lo anterior)
├── V3_REPORT.md                 ← este informe
└── renders/
    ├── v3/                      ← front / side / three_quarter / presentation / silhouette
    ├── v3/comparison_ref_v2_v3.png  ← referencia │ V2 │ V3 lado a lado
    └── web/                     ← capturas reales en la app (escritorio y móvil)
```

## Integración web

- `apps/web/public/pet/pip-baby-v3.glb` (nuevo; `pip-baby-v2.glb` se conserva).
- `expressions.ts`: entrada `pip-v3` («Pip V3») **por defecto**; el selector
  conserva V2, Nimbo, Pip, Lumi y Mo.
- Test actualizado; **typecheck ✅ · 26/26 tests ✅ · build ✅**.
- Capturas reales por CDP sobre la app en marcha: `renders/web/web_desktop.png`
  y `web_mobile.png` — el modelo carga y ocupa el lienzo (verificado por
  conteo de píxeles lavanda/teal/oro en las capturas).

## Limitaciones honestas

1. **Sigo sin poder «ver» la imagen**: todo V3 se construyó a partir de
   medidas (paleta, siluetas, bounding boxes). Los ratios calzan, pero la
   «sensación» exacta puede requerir tu revisión visual y ajustes finos
   (curva exacta del rizo, forma de la punta de las orejas…).
2. La referencia es una **escena nocturna** con luz de luna: la paleta del
   modelo toma los valores iluminados; sobre fondo claro de la web puede leer
   ligeramente más claro que el panel de referencia.
3. Sin rig ni morphs todavía (fuera de alcance de esta pasada); la vida en la
   web sigue siendo respiración/rebote de raíz.
4. El pelo es sheen+subsuperficie, sin texturas pintadas; la bufanda usa lana
   procedural (que no viaja en el GLB: en web se ve teal plano por bandas).
