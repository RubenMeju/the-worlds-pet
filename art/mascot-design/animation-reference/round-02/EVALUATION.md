# THE WORLD'S PET — Round 02 (Game Style) — Evaluación comparativa

Rediseño completo en lenguaje de **videojuego moderno estilizado** (tras descartar
la v1 “plush” de la Round 02 inicial, guardada como `worldpet_cinematic_v1-plush.blend`).
Personajes construidos por perfiles esculpidos (lathe), ojos por capas alineados a la
normal de la cabeza con párpados, manos con dedos, vestuario/rig-blendshape de
preparación y texturas PBR **locales**: mapas albedo/rugosidad generados con PIL
(moteado + grano) multiplicados por zonas de color pintadas por vértice
(hoodie/pantalón/botas, hocico, rubor, franjas, constelaciones). Los GLB de esta
carpeta llevan las texturas incrustadas (sin referencias externas) y los vertex
colors en `COLOR_0`; en three.js/R3F usar `vertexColors: true` sobre el material
para que las zonas se vean. Carencias honestas: sin AO horneado real todavía
(sustituido por degradados pintados en zonas), pinceladas de pelaje aún no
pintadas (el moteado es procedural fino), manos sencillas tipo mitón con dedos y
cejas de geometría estilizada (legibles en primer plano, algo “pegatina”).

## Puntuaciones (1–10)

| Criterio | A · Ember (Companion) | B · Abyss (Wonder) | C · Moon (Soul) |
|---|---|---|---|
| Atractivo emocional inmediato | 8 | 7 | 8 |
| Ternura | 9 | 8 | 8 |
| Originalidad | 6 | 8 | 9 |
| Expresividad facial | 9 | 8 | 8 |
| Personalidad | 9 | 8 | 9 |
| Silueta | 9 | 7 | 9 |
| Calidad visual (cine/juego) | 8 | 7 | 8 |
| Potencial de animación | 9 | 8 | 8 |
| Viabilidad técnica | 9 | 8 | 7 |
| **Total** | **76** | **68** | **74** |

## A — EMBER, el compañero (zorro cachorro aventurero)

- **Firma**: orejas puntiagudas con interior crema, mechones de mejilla,
  cola grande rayada con punta crema, bufanda y hoodie teal con bolsillo.
- **Fuerte**: saluda con la mano en la pose héroe — la emoción del producto
  (“bienvenido”) está en el primer vistazo; colmillo en la sonrisa; silueta
  inconfundible; el sistema de expresiones es el más completo de los tres.
- **Débil**: el más cercano a un zorro genérico (riesgo asumido; lo salvan
  bufanda/hoodie/botitas y las franjas); el interior crema de las orejas lee
  “hoja” de perfil; las manos son mitones con dedos simples.
- **Conservar**: saludo, bufanda, cola rayada, colmillo.
- **Cambiar**: interior de oreja encajado (no lámina lateral), mechones de
  mejilla integrados en la silueta (desde atrás hoy parecen borlas).

## B — ABYSS, el hada acuática (Wonder)

- **Anatomía**: aletas-oreja barridas, cresta de tres aletas, falda festoneada
  con lunares dorados pintados, capa corta con ribete y banda cruzada,
  pestañas y constelación de pecas luminosas.
- **Fuerte**: la cara es la más delicada (ojos turquesa, pestañas, pecas);
  elegancia esbelta distinta de los otros dos; la falda con festón se lee bien.
- **Débil**: las aletas, al caer horizontales, se leen “orejas” más que aletas
  — la firma se diluye de frente; paleta muy pálida (se funde con el fondo
  claro y con la piel de C); la mano levantada queda oculta tras la cabeza.
- **Conservar**: pestañas, pecas luminosas, falda con festón dorado.
- **Cambiar**: aletas más verticales/iridiscentes y mayores para que manden
  en la silueta; saturar el turquesa.

## C — MOON, el acólito lunar (Soul)

- **Anatomía**: capucha índigo con ribete dorado, túnica campana con
  constelación bordada, antenas con orbes dorados luminosos, mangas anchas
  con puños acampanados, botitas asomando bajo el faldón.
- **Fuerte**: presencia serena y misteriosa sin copiar fantasmas ni hadas;
  silueta de capucha+antenas+campana única e/iconográfica; es el que más
  “mundo” sugiere sin decir una palabra.
- **Débil**: el borde cortado de la capucha es algo dentado en primer plano
  (el ribete dorado tapa solo el arco inferior); las estrellas pintadas son
  manchas suaves, no bordado nítido; las manos casi desaparecen en los puños.
- **Conservar**: capucha+orbes, túnica con constelación, gesto de mano junto
  a la mejilla.
- **Cambiar**: borde de capucha con tubo-ribete completo siguiendo la abertura;
  estrellas como geometría diminuta o textura con más contraste.

## Recomendación

**Desarrollar A (Ember) como candidato principal.** No por tener el modelo más
elaborado, sino por el equilibrio: es el primero que transmite la emoción central
del producto al instante (te está saludando), su silueta (orejas puntiagudas +
mechones + cola rayada) es reconocible a 64 px, su cara es la más expresiva del
set y su pipeline (formas simples, texturas ligeras, rig preparado) es el más
viable para producción. **C es el plan B serio**: si A se juzga “demasiado zorro”,
C tiene la identidad más propia y memorable.

Para la siguiente iteración de A: interior de oreja encajado, AO horneado en
el albedo, pinceladas de pelaje en la textura, decimación (~50k → ~25k tris),
blend shapes faciales completas (sustituir la biblioteca de bocas por morphs),
pesos del rig pintados y prueba de lectura a 64/32 px en la interfaz real.

## Notas técnicas verificadas

- GLB válidos y limpiados (sin el `Cube` fantasma del exportador 5.3 y con solo
  la boca neutral): `companion.glb` 4,2 MB/49,6k tris, `wonder.glb` 4,5 MB/59k,
  `soul.glb` 4,3 MB/57k; materiales PBR con albedo+roughness (1024²) y
  `COLOR_0` de vertex colors en las mallas del cuerpo.
- Los GLB conservan el offset del mundo en la escena (origen en el centro de
  la fila, X = −3,4 / 0 / +3,4): al integrar, recentrar cada uno a su origen
  (pies, centro) — en three.js basta `model.position.x` compensado o recentrado
  previo en Blender.
- Expresiones: sistema funcional completo (párpados por rotación, mirada por
  pivotes, cejas, biblioteca de 7 bocas, tilt de cabeza) — ver láminas
  `*_expressions.png` y `RIGGING.md`.
