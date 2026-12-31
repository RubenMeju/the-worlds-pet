# Round 03 — «Luma»: crecimiento en 4 etapas (estilo videojuego)

Un solo personaje que crece. Identidad constante en las 4 etapas: **estrella frontal
pintada, constelación de pecas en el hocico, bufanda rayada teal, motas que se aplagan
con la edad, cuernos de terciopelo que ramifican, orejas que se alargan y cola que se
llena**. Proporciones: bebé 52 % cabeza (1,15 m), niño 44 % (1,56 m), adolescente 37 %
(1,94 m), adulto 33 % (2,30 m + cuernos). Vestuario que madura: bebé (solo bufanda
sobredimensionada) → niño (bufanda + shorts) → adolescente (hoodie + shorts + cinturón
y bolsa) → adulto (+ capa corta con ribete dorado y flecos en la bufanda).

## Calidad técnica

- **Texturas** (`textures/`, también empaquetadas en el .blend): albedo 2048² pintado
  por zonas UV (hocico, rubor, pecas, estrella, motas, panel de barriga, hoodie,
  shorts) × vertex colors de AO simulado/zonas; rugosidad 1024² por zonas; normal 1024²
  desde altura procedural (moteado + hebras). Bump suave; sin AO horneado real todavía.
- **GLB por etapa** (`baby/child/teen/adult.glb`, 6,1–6,4 MB, 51–62k tris, con
  `COLOR_0` + tangentes + texturas incrustadas; sin el Cube fantasma del exportador
  ni bocas no neutrales). Pesos: altos para móvil — próximo paso: decimación a
  ~20–25k tris y texturas WebP/1024 en producción. En three.js: `vertexColors: true`.
  Los GLB conservan el offset X de la fila en escena: recentrar al integrar.
- **Expresiones** por etapa (láminas `adult_expressions.png` completa y
  `growth_expressions.png`): párpados, mirada, cejas, 7 bocas y tilt de cabeza.
- **Animación** (tiras `*_animation.png`, 1–48 f a 24 fps en el .blend): respiración
  (torso + bob de cabeza), parpadeo (f21–22 y f39–40), saludo del brazo derecho
  (niño→adulto) y balanceo suave de cabeza (bebé). Pivotes `{Etapa}_HeadPivot` /
  `{Etapa}_ShoulderPivotR` ya parentados; armature simple por etapa (sin pesos,
  ver `../round-02/RIGGING.md` como referencia de método) y 3 shape keys por cabeza.

## Evaluación honesta

| Criterio (adulto) | Nota | Comentario |
|---|---|---|
| Ternura / atractivo | 9 | La estrella + pecas + bufanda dan cara memorable; el bebé es el pico de ternura. |
| Originalidad | 8 | Cervatillo con cuernos de terciopelo + constelación: propio, sin copiar IP. |
| Expresividad | 9 | Las 8 emociones se leen en las 4 etapas. |
| Silueta a 64 px | 8 | Adulto: cuernos+orejas+bufanda inconfundibles. Bebé: estrella+bufanda mandan. |
| Calidad juego | 7 | Texturas sólidas pero procedurales; falta pincelada/AO horneado y detalle de pelaje. |
| Animación | 8 | Sistema completo (pivotes/párpados/boca/armature); falta pintado de pesos. |
| Viabilidad | 7 | Aún pesado para móvil gama baja (tris/texturas): requiere pase de optimización. |

**Debilidades concretas**: manos mitón con dedos simples; cejas como piezas
estilizadas (legibles, algo “pegatina” en primer plano); la capita del adulto
lee collar rígido; la cola del bebé queda pequeña tras la bufanda; el hocico
pintado + geometría de nariz conviven bien pero el rubor es sutil en render
claro. Nada de esto bloquea la dirección: es la iteración de pulido.

## Siguiente iteración (si se aprueba la dirección)

1. AO horneado real multiplicado en el albedo + pinceladas de pelaje en textura.
2. Decimación + texturas 1024 WebP para móvil; recentrado de GLB a origen.
3. Pesos del armature + morphs faciales completos (sustituir biblioteca de bocas).
4. Clips por etapa más allá del idle ya animado: bebé (gateo como pose
   alternativa), niño (saltito y saludo), adolescente (salto + gesto de
   pensamiento), adulto (caminar tranquilo + gesto de cariño). La base
   (respiración, parpadeo y saludo) ya está animateada en el .blend y se ve
   en las tiras `*_animation.png`.
