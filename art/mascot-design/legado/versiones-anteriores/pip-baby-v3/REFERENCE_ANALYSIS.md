# Análisis métrico de `ejemplo.png` (referencia de Pip)

> Método: este análisis no es visual — se realizó **programáticamente** con
> PIL/numpy sobre la imagen real (1536×1024): clasificación por color (HSV),
> mapas de densidad ASCII por zonas y medición de bounding boxes de cada
> rasgo. Todos los números de abajo salen de píxeles medidos, no de
> interpretación artística. Fuente de verdad de la reconstrucción V3
> (`../pip-baby-v3/`).

## 1. Layout de la imagen

- Panel grande a la **izquierda** (personaje sentado, escena nocturna con
  estrellas, luna y roca de cristal púrpura-dorada al pie).
- Columna derecha con paneles menores (otras poses/personajes) y franja
  superior. Elementos de UI oscuros/azules.
- El personaje del panel grande ocupa aprox. x[150..700], y[150..860].

## 2. Anatomía medida del personaje (panel grande)

| Rasgo | Medida (px) | Ratio |
|---|---|---|
| Altura total sin antena (coronilla→suelo) | ~500 | 1,00 |
| Cabeza (alta x[301..505±parche], y[300..535]) | ~220 ancho × 235 alto | ancho 0,44 · alto 0,47 del total |
| Cuerpo (y[535..800]) | ~265 alto, ~200 ancho | ancho ≈ 0,9× cabeza |
| **Orejas** (izq x[205..310], der x[436..652], y[385..530]) | envergadura total ~447 | **2,2× ancho de cabeza**; cuelgan hasta el mentón |
| Ojos (blobs oscuros y[375..435]) | ~60 px ancho, centros a 100 px | ancho 0,27× cabeza; separación 0,45×; al 46 % de la altura de cabeza |
| Boca (y[460..478]) | ~60×18 px | 0,27× cabeza, al 72 % de la altura |
| Mejillas rosadas | y[430..460] flanqueando la boca | — |
| Antena: rizo (y[165..300]) | bucle ~140 ancho × 135 alto | **0,64× cabeza de ancho**; cima a 0,27 del total por encima de la coronilla |
| Orbe (oro, x[505..535], y[205..260]) | núcleo ~30 + halo ~70 | cuelga dentro del bucle |
| Bufanda (y[540..600]) | ~180 ancho | 0,82× cabeza; extremo colgante a la derecha del pecho (y hasta 700) |
| Parche facial pálido | alrededor de ojos + hocico (y[294..478]) | — |
| Nariz | **no visible** | — |
| Lengua | **no visible** (boca = medialuna oscura) | — |

## 3. Paleta medida (hex de píxeles reales, escena nocturna)

| Zona | Medio | Rango (p16–p84) |
|---|---|---|
| Cuerpo lavanda (cabeza) | `#A585BC` | `#846491 .. #CBA8E4` |
| Cuerpo lavanda (torso) | `#8969A1` | `#694D77 .. #A883C2` |
| Orejas (rosa mate) | `#CD909A` | `#B46D83 .. #E6B0B4` |
| Parche facial / pecho pálido | `#EDCAD8` | `#DEB7CA .. #FBDFE7` |
| Ojos / boca (oscuro) | `#190F26` | `#060616 .. #321739` |
| Orbe (oro miel) | `#F0C993` | `#DEAC82 .. #FEEAA9` |
| Bufanda teal (en sombra nocturna) | `#377794` | `#155A7F .. #5E95AC` (lit `#5AB3D3`) |
| Glow cálido del orbe | `#EEDDE4`/`#B8908D` | halo blanco-rosado |

Nota: la escena es nocturna (azul desplazado); la paleta objetivo para el
modelo toma los valores lit (p84) como base y los medios como sombra.

## 4. Lectura de forma (mapa clasificado)

El mapa ASCII por clases (P purpura, R rosa, T teal, G oro, D oscuro, W claro)
muestra: antena en rizo con orbe colgado dentro y halo cálido; cabeza redonda
más alta que ancha con parche pálido frontal; ojos enormes oscuros con brillo;
boca medialuna oscura; mejillas rosas; orejas colgantes enormes con cara
 interna rosa dominante; bufanda teal al cuello con extremo cayendo por el
pecho derecho; cuerpo esbelto con pecho pálido; sentado sobre roca de cristal.

## 5. Proporciones objetivo derivadas (usadas en V3)

Normalizado a altura total con antena (=1,0):

| Ratio | Referencia | V3 construida |
|---|---|---|
| Ancho cabeza / total | 0,35 | 0,36 ✅ |
| Envergadura orejas / total | 0,70 | 0,70 ✅ |
| Separación ojos / ancho cabeza | 0,45 | 0,42 ✅ |
| Ancho ojo / ancho cabeza | 0,27 | 0,27 ✅ |
| Ancho rizo / ancho cabeza | 0,64 | 0,67 ✅ |
| Cabeza (alto) / altura sin antena | 0,47 | 0,47 ✅ |

Verificación de render: los dos ojos se detectan como blobs oscuros en la
posición esperada; el orbe lee oro cálido `RGB(233,206,180)`.
