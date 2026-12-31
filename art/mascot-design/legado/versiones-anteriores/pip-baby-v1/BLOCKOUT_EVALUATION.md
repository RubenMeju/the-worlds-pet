# Pip Bebé — Evaluación del BLOCKOUT (v3)

> Alcance cumplido: solo blockout anatómico. Sin rig, sin animación, sin materiales ni
> texturas definitivos (colores planos provisionales para leer las piezas).
> Archivos: `pip_baby_blockout.blend` (escena `Pip_Baby`), `build_pip_baby_blockout.py`
> (construcción reproducible), renders en `renders/blockout_v3/`
> (front / side / three_quarter / silhouette). Iteraciones previas conservadas en
> `renders/blockout_v1_firstpass/`, `renders/blockout_v2/` y `pip_baby_blockout_v1.blend`.

## Lo que funciona

- **Silueta:** en negro a tamaño icono se leen los tres rasgos firma — antena con orbe,
  orejas enormes caídas y bufanda. No se confunde con Luma (round-03) ni con los
  conceptos de round-01/02.
- **Proporciones bebé:** cabeza ≈53 % de la altura sentada; mejillas como punto más
  ancho; torso en pera sobre haunches; pies plantígrados como base. Sentado estable.
- **Anatomía orgánica, no primitivas:** el cuerpo es un único volumen (cabeza+torso+
  haunches+hocico unidos por remesh voxel, sin costuras ni intersecciones visibles);
  patas, cola y antena son tubos con radio decreciente; las orejas son sólidos
  paramétricos con perfil triangular y punta afinada, no láminas.
- **Volumen pensado para poses:** las patas delanteras son piezas separadas con hombro
  (podrán saludar de pie), el torso erguido permite la pose dormida en prono y la
  postura sentada es la canónica. El número de extremidades es coherente en las 3 poses.
- **Cara provisional legible:** ojos grandes con doble brillo colocados por raycast sobre
  la superficie real; hocico bajo y plano; boca abierta; nariz mínima.

## Debilidades honestas (a resolver en la fase de ojos/cara y materiales)

1. **Los ojos son provisionales y se nota:** cúpulas iris/pupila demasiado convexas,
   brillos algo «pegatina», y el arco de pestaña se lee como ceja arqueada. La forma
   almendrada y el bordado fino de la referencia quedan para la fase de cara definitiva.
2. **La boca es un óvalo de sorpresa**, no la sonrisa abierta en medialuna de la
   referencia. Ancho correcto, forma no.
3. **De frente, los pies traseros se funden visualmente con las manos delanteras**
   (se leen dos patas grandes en vez de cuatro apoyos). En tres cuartos sí se distinguen.
4. **Perfil:** el hocico es muy plano (casi sin puente) y el orbe, al estar el rizo en
   el plano frontal, de lado parece una bola sobre un palo. Es la consecuencia geométrica
   del diseño de la antena; el 3/4 frontal es su vista buena.
5. **La bufanda sigue siendo un poco «tubo»:** los anillos son torus deformados; el
   tejido, las rayas finas reales y la caída de tela son trabajo de la fase de materiales.
6. **Color aún pastel** por ser provisional y sin subsurface/sheen; la lavanda de la
   referencia es más profunda. No afecta al blockout.

## Verificación técnica

- Medidas (log de construcción): cuerpo 0,77 × 0,66 × 1,18 m; altura total con antena
  ≈1,55 m en unidades de escena (normalizar al integrar).
- Sin rig ni animación (fuera de alcance, por instrucción). Sin texturas.
- `Round03_Growth` y todos los modelos anteriores intactos en disco (fechas de
  modificación anteriores a esta sesión; nunca se guardó sobre ellos).
- Incidente: la primera construcción en el Blender vivo dejó el hilo principal ocupado
  (>15 min, remesh/corrective-smooth sobre mallas abiertas). Se cerró Blender sin tocar
  los `.blend` en disco, se corrigió el método (tubos cerrados, orejas manifold, sin
  corrective-smooth) y el resto se construyó de forma reproducible en headless, con
  renders locales. Blender quedó relanzado abierto sobre `pip_baby_blockout.blend`.

## Siguiente paso (solo tras tu aprobación visual)

Ojos definitivos + cara (sonrisa en medialuna, párpados), materiales/texturas
provisionales→definitivos, y después rig/expresiones. Nada de eso está hecho todavía.
