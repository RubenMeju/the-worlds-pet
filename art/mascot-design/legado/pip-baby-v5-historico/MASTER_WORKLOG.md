# Pip V5 — Registro de trabajo del plan maestro

Fecha de inicio: 2026-12-31

## Preservación

- Original intacto: `pip_baby_v5_character.blend` (SHA-256 `530ebdbf16c89f5f169961cfc2564e3082702082e16cfb9dc7b720d3ec10dcfc`).
- GLB público intacto: `apps/web/public/pet/pip-baby-v5-rig.glb` (SHA-256 `bcbc3b55341847a3586d99f8d061e6d44e85f5358f3a92bf71d83436a1712730`).
- Backup completo: `art/mascot-design/backups/pip-v5-pre-master-20261231_193355/`.
- Copia activa de trabajo: `pip_baby_v5_character_master.blend`.
- Checkpoints adicionales: `*_pre_ears.blend`, `*_pre_rig.blend`, `*_pre_weights.blend`, `*_pre_actions.blend`.

## Fases completadas

### Fase 0 — Baseline y procedencia

- Se creó backup del modelo, GLB, manifiesto, scripts relacionados y runtime `pet3d`.
- Se registraron hashes en `baseline_hashes.json` dentro del backup.
- Los clips `sit_idle`, `idle_sniff` e `idle_bow` están definidos en `build_pip_v5.py` y preservados en el GLB público; no están entre las 28 acciones del `.blend` actual.

### Fase 1 — Orejas

- Se eliminaron 120 microcaras degeneradas por oreja (área < `1e-7 m²`) y 28 vértices que quedaron sin uso por oreja.
- Resultado por oreja: 2.187 vértices, 6.555 aristas, 4.370 caras; todas las aristas tienen exactamente dos caras, una sola isla, sin vértices ni aristas sueltos.
- Conservación verificada de `Basis`, `perk`, `droop` y pesos: error máximo 0.
- Render de cámara sin regresión visible.

### Fase 2 — Rig

- `PipV5_Rig`: 47 huesos con `use_deform=True`; `root` y cuatro twist inertes quedaron como no deformantes.
- `PipV5_ControlRig`: 13 huesos con `use_deform=False`; se mantiene desactivado como herramienta de autoría.
- Se crearon seis colecciones en el rig principal y tres en el ControlRig.
- Nombres, jerarquía, acciones, mallas y matrices de pose sin cambios (`max_pose_matrix_delta = 0`).

### Fase 3 — Weight painting

- Corrección limitada a la zona de dedos de `PipV5_FrontLeg_R` y `PipV5_HindLeg_R`, usando la pata izquierda como referencia especular por vértice más próximo.
- Vértices modificados: 567 delanteros y 379 traseros. Zona superior intacta (delta 0).
- Asimetría media: delantera 0,1205 → 0,0072; trasera 0,0968 → 0,0084.
- Pesos normalizados, sin vértices libres, sin negativos y máximo cuatro influencias.
- Prueba de deformación real temporal, sin guardar poses: respuesta derecha/izquierda prácticamente especular en los cuatro pares de dedos. Estado `sleep_loop` restaurado.

### Fase 4 — Transición sentarse/levantarse

- El GLB público ya contiene transiciones correctas y opuestas; no fue modificado.
- En la copia Blender, `stand_to_sit` se invirtió temporalmente para convertirla en la operación inversa de `sit_to_stand`.
- `sit_to_stand` quedó intacta.
- Error máximo de inversión: `1,19e-07`; compatibilidad inicial con `stand_idle` y final con la base sentada verificada.

### Fase 5 — Comprobación de `LowerLid.sad`

- La fuente `add_pip_baby_v4_rig.py` define `lower_dz=0` y `lower_dy=0` para `sad`: es una morph intencionalmente neutra mantenida por compatibilidad.
- No se añadió ninguna deformación nueva.

## Validación global del checkpoint

- 37 mallas de personaje; 27.589 vértices; 52.213 caras.
- 28 acciones en la copia Blender.
- 153 shape keys non-Basis conservadas.
- 0 vértices sin pesos, 0 sumas incorrectas, 0 vértices con más de cuatro influencias.
- Orejas cerradas y topología válida.
- 47 huesos deformantes en rig principal; 0 en ControlRig.

## Fase 6 — Independencia facial lateral en runtime

- Se añadió `GESTURE_ASYMMETRY` en `apps/web/src/pet3d/expressions.ts` para `thinking`, `curious` y `confused`.
- Se añadieron `facialSideForObjectName` y `applyFacialAsymmetry` en `rig.ts`: multiplicadores por lado aplicados después de `resolveFacialPose`, sin nuevos morphs ni una segunda autoridad.
- `PetCanvas3D.tsx` conserva el nombre de cada malla y aplica la variante lateral antes de escribir `morphTargetInfluences`.
- Se añadieron pruebas de detección de lado, multiplicadores, independencia de la base y contrato canónico.
- Validación: 10 archivos de tests y 144 pruebas de `pet3d` superadas; `tsc --noEmit` sin errores.

## Fase 7 — Clip portable de sueño

- Se sincronizó `F3_FACIAL_PRESETS.sleep` con el runtime: `tiny=0.45` y `smile=0.08`.
- Se validó en un GLB temporal que `face_sleep` exporta exactamente esos valores.
- No se mantuvo un intento de idempotencia binaria porque no es necesario para el flujo de exportación nueva.

## Fase 8 — Recuperación de las 31 acciones en Blender

- Se importaron del GLB público `stand_to_sit`, `sit_to_stand`, `sit_idle`, `idle_bow` e `idle_sniff`, se ajustó su escala temporal de 24 a 30 fps y se asignaron al rig existente.
- Se eliminaron los objetos y acciones temporales de importación; la fuente quedó con 31 acciones y 31 pistas NLA.
- Empalmes verificados con distancia angular 0: `stand_idle ↔ stand_to_sit ↔ sit_idle ↔ sit_to_stand ↔ stand_idle`.
- Archivo activo actual: `pip_baby_v5_character_master.blend`.

## Fase 9 — GLB candidato validado

- Se comprobó que las acciones de la fuente no deben sustituir a las del GLB: el asset público contiene correcciones de suelo y contacto adicionales.
- Método final: exportar geometría/morphs/skin desde la copia de trabajo y copiar las 31 animaciones corporales originales del GLB, remapeando nodos por nombre.
- Se regeneraron los 16 clips `face_*` y 7 clips `viseme_*` con el preset de sueño actualizado.
- Se compactaron bufferViews y accessors duplicados sin cambiar datos. Resultado: 5.018.056 bytes, por debajo del presupuesto de 5,5 MB.
- `verify_glb_v5.py`: `valid=true`, sin errores.
- Las 31 animaciones corporales tienen diferencia absoluta 0 frente al GLB original en todos los canales.
- Candidato: `pip_baby_v5_rig_master_candidate.glb`.
- Hash SHA-256: `e88fc78e042f246511dba7a690696049d728ef17a395cc8c781b3f897beebdbf`.
- Resultado detallado: `candidate_validation.json`.
- El GLB público y `SOURCE_MANIFEST.json` no se han modificado; el candidato no está publicado.

## Fase 10 — Publicación autorizada

- El candidato validado se copió a `art/mascot-design/pip-baby-v5/pip_baby_v5_rig.glb` y `apps/web/public/pet/pip-baby-v5-rig.glb`.
- `SOURCE_MANIFEST.json` conserva los hashes del `.blend` original y `base.blend`, añade `character_master.blend` como fuente de trabajo y registra el nuevo GLB local/público.
- `apps/web/src/pet3d/expressions.ts`: asset actualizado a `?v=5`.
- `apps/web/src/pet3d/assetContract.test.ts`: expectativa de versión actualizada a `?v=5`.
- `verify_sources.py`: todas las fuentes OK.
- `verify_glb_v5.py` sobre el GLB público: `valid=true`, sin errores.
- Runtime: 10 archivos de tests y 144 pruebas superadas; `tsc --noEmit` sin errores.
- El `.blend` original de respaldo no fue sobrescrito.

## Incidencia de carga y corrección sparse

- Tras la primera publicación se detectó que el cargador real fallaba con `RangeError: Invalid typed array length` en accessors sparse. El verificador estructural no cubría sus bufferViews auxiliares.
- Se restauró temporalmente el GLB anterior y la versión `?v=4`; se confirmó que volvía a cargar con `GLTFLoader`.
- Se rehízo el candidato copiando `sparse.indices.bufferView` y `sparse.values.bufferView` durante la fusión de animaciones y durante la compactación.
- Resultado final: 5.259.236 bytes, 21 accessors sparse compatibles, 54 animaciones y 52 huesos.
- `GLTFLoader.parseAsync` sobre el candidato y sobre el GLB público: carga correcta.
- Las 31 animaciones corporales siguen teniendo diferencia absoluta 0 frente al original.
- Publicación final como `?v=6`, hash SHA-256 `6deb9740f384bb021f290782c4dc81e13ceeca4cc2f07d413c9405b16c0e20e0`.
- `verify_sources.py`: todas las fuentes OK; `verify_glb_v5.py`: `valid=true`; 144 pruebas de `pet3d` y `tsc --noEmit` superados.

## Fase 11 — QA visual, deformaciones y cierre

- QA visual de rostro con renders temporales: neutral, alegría y duda con asimetría lateral. Sin intersecciones visibles en ojos, boca, orejas o bufanda.
- Pruebas numéricas de deformación extrema: las flexiones artificiales de patas y orejas concentran estiramiento local, pero dentro de las 31 acciones reales el estiramiento máximo de aristas es ~1,05 (squash-and-stretch global). No se justifican cambios adicionales de pesos para el rango de uso real.
- `verify_glb_v5.py` ampliado con validación de `bufferView`, rangos de accessors y referencias sparse (`indices` y `values`), además de imágenes.
- Eliminado el candidato intermedio `pip_baby_v5_rig_master_candidate_pre_compact.glb`, inválido y ya no referenciado.
- Cierre de partidas opcionales no ejecutadas por no existir requisito de producto:
  - `run_loop` y `crouch` no se añadieron al catálogo runtime.
  - No se editaron las 31 animaciones corporales para dedos/hombros/`tail_4/5`; se conservaron exactamente las de producción.
  - ControlRig permanece como herramienta de autoría desactivada y los twist como huesos no deformantes; no se introdujo IK en el runtime.
  - No se añadieron nuevas emociones ni morphs fuera del contrato canónico.

## Estado del plan maestro

El alcance aplicable del plan queda cerrado: defectos críticos corregidos, activos preservados, runtime mejorado, candidato publicado y verificado con `verify_sources.py`, `verify_glb_v5.py`, `GLTFLoader`, 144 tests de `pet3d` y `tsc --noEmit`. Las ampliaciones opcionales quedan documentadas como no requeridas.

## Segunda ronda — expresividad corporal y física distal (`?v=7`)

- Backup previo: `art/mascot-design/backups/pip-v5-v6-pre-round2-20261231_200754/`.
- Se añadieron muelles secundarios para `tail_4` y `tail_5` en `PetCanvas3D.tsx`, con menor amplitud y respuesta más lenta que `tail_2/3`; no se modificaron clips para la cola.
- Se amplió `GESTURE_ASYMMETRY` a `error`, `listening` y `speaking`.
- Se añadieron curvas locales de hombro/dedos en tres clips de la fuente Blender:
  - `greet_wave`: hombro y dedos izquierdos.
  - `think_paw`: hombro y dedos derechos.
  - `affection_nuzzle`: hombros y dedos de ambos lados.
- El GLB final se construyó conservando las 31 animaciones corporales originales y sustituyendo solo los canales de rotación de esos huesos en los tres clips enriquecidos. Las otras 28 acciones son idénticas al original.
- Portables faciales regenerados y compactación sparse-aware: 5.280.968 bytes.
- Verificación final: `verify_sources.py` OK, `verify_glb_v5.py` `valid=true`, `GLTFLoader` OK, 145 tests de `pet3d`, `tsc --noEmit` sin errores.
- Publicado como `?v=7`; SHA-256 `607eb5815bdb05f6f48df6e525d141698729f650a4ea6a2a8b4a538f7d52dc86`.
- `run_loop`/`crouch` y nuevas emociones fuera del contrato siguen sin añadirse por no existir requisito de producto.
