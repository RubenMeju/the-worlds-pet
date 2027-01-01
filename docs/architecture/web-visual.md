# Aspecto visual de la web — noche cinematográfica

Referencia: `ejemplo.png`. La web se plantea como un **cuento nocturno full-bleed**: cielo índigo con estrellas, nebulosa, Tierra con continentes/nubes/atmósfera, luna, nubes, colinas, luciérnagas, halo cálido del orbe, cristal flotante y tipografía redondeada. Sin imágenes pesadas: fondo y planeta son SVG/CSS puros.

> **Nota v0.7 (31 dic 2026, tras auditoría de home/mundo):** el «selector de
> mascotas», el desplegable de evaluación, los avatares de criaturas
> alternativas y el toggle 3D/2D descritos en las fases 2 y 5 eran
> **temporales de evaluación** y **ya no existen en runtime**. La UI es solo
> **Meli / Pip V9** (`/pet/pip-baby-v9-rig.glb?v=1`, LOD móvil `pip-baby-v9-lod.glb?v=1` con cara, cuerpo y orejas incluidos + póster WebP/PNG de
> respaldo), con mundo por fases del día, constelación, estrella de deseo,
> sonido opcional y paseo DOM. El activo tiene 30 morphs, **53 huesos**, 54 clips
> (31 corporales + 23 faciales portables), cuerpo continuo `PipV9_Body` y las
> orejas redondeadas originales de V5; en móviles de gama baja o con ahorro de
> datos sirve el LOD de 23.649 triángulos. Ver `PROJECT_SPEC.md`
> §6.2/§11 y `docs/architecture/pet-gestures.md`.

## Fases aplicadas

| Fase | Contenido | Estado |
|---|---|---|
| 1 | Sesión same-origin (proxy Vite `/api`+`/health` → API), avisos accionables en el composer; requisitos intactos (preguntar con sesión, enseñar con email verificado) | ✅ |
| 2 | Vida visible: respiración más perceptible, deriva ocular ambiental con pausas, parpadeo doble ocasional (25 %); el selector temporal de gestos (`?gesture=`) se retiró en S1 | ✅ |
| 3–4 | Mundo full-bleed (`components/NightSky.tsx`): cielo, estrellas titilantes, estrella fugaz, Tierra SVG con continentes/nubes/atmósfera, luna, nubes, colinas, rayos, luciérnagas, bokeh, viñeta y grano. Marca v2 (`Logo.tsx` + favicon), Fredoka/Nunito autoalojadas (`public/fonts/`, OFL, latino, `font-display: swap`), tokens nocturnos y glass v2 | ✅ |
| 5 | Escena hero: saludo grande con degradado, Meli 3D con cámara baja hero + deriva/parallax de puntero, rig de luces cálida/fría de cine, orbe con glow multicapa/luz/chispas que reaccionan al estado, sombra de contacto; carga con póster de Meli y fallback 2D ilustrado (sin blob emoji). El selector «Elige tu mascota» y el toggle 3D/2D eran temporales y se retiraron en S1 | ✅ |
| 6 | Coreografía y deleite: entradas escalonadas, efectos de mundo por estado (halo/pulso en listening, anillo y tinte violeta en thinking, estallido dorado en learn, lluvia y desaturación en error), composer píldora blanca con botón circular, chat glass, personalidad con barras degradadas, pie con «¿Cómo funciona?»/«Una mascota para todos»/estado colapsable, responsive 1440/1024/390, `focus-visible`, `prefers-reduced-motion`/`reduced-transparency` | ✅ |
| 7 | Mundo vivo (v0.7): fases del día (`dawn/day/dusk/night`), constelación de memoria, estrella de deseo, vuelo de estrella, sonido generativo opcional, intro cinematográfica y paseo DOM de Meli con locomoción 3D | ✅ |

## Recursos visuales

- **Póster / fallback 2D** (`apps/web/public/pet/pip-poster.webp` con respaldo `pip-poster.png`): render transparente de Pip V9 para la carga y el error; el CSS usa `image-set()` con fallback PNG.
- **Avatar**: `/pet/avatars/pip-v9.png` (render del V9); no hay selector de criaturas en runtime.
- **Fuentes** (`apps/web/public/fonts/`): Fredoka 500/600/700 y Nunito 400/600/700/800 (OFL, subconjunto latino, woff2) enlazadas desde `index.html`; sin CDN. Se precargan Fredoka 600 y Nunito 400/700.
- **Marca**: `Logo.tsx` (patita multicolor), `favicon.svg`.

## Post-proceso WebGL: camino preparado

`src/pet3d/postfx.ts` implementa un pipeline opcional (`EffectComposer` + `RenderPass` + `UnrealBloomPass` + `OutputPass` + pase de alfa premultiplicado) que:

- **No entra en el bundle base**: se importa con `import("./postfx.js")` solo si `?fx=1` o `VITE_PET_POSTFX=1` (chunk diferido de ~19 KB).
- Si falla o no se pide, el canvas sigue con `renderer.render` y el glow por sprites/CSS (comportamiento por defecto).
- Mantiene el fondo transparente del canvas: se limpia con alfa 0 y el pase final convierte el RGB de bloom en alfa premultiplicado válido, para que el brillo se sume como luz suave sobre el mundo CSS en vez de pintar un cuadrado.
- `PetCanvas3D` gestiona `setSize`/`dispose` del pipeline; activar por tier de GPU/calidad en el futuro es añadir la condición en `postFxRequested()`.

## Decisiones y fuera de alcance

- **Tema único noche cinematográfica** con variaciones sutiles por estado (frío/violeta en thinking, dorado en learn, lluvia en error).
- **Mirada al cursor**: aplazada a una fase 6 futura (los morphs `gaze_*` y la firma de gestos ya la admiten).
- Sin tema claro, XP/niveles, rig de V2/V3 ni nuevas dependencias pesadas.
- Capturas de verificación: `docs/visual/home-desktop.jpg`, `home-mobile.jpg`, `gestures.jpg`.
