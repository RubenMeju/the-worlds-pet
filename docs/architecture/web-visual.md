# Aspecto visual de la web — noche cinematográfica

Referencia: `ejemplo.png`. La web se plantea como un **cuento nocturno full-bleed**: cielo índigo con estrellas, nebulosa, Tierra con continentes/nubes/atmósfera, luna, nubes, colinas, luciérnagas, halo cálido del orbe, cristal flotante y tipografía redondeada. Sin imágenes pesadas: fondo y planeta son SVG/CSS puros.

> **Nota v0.6 (30 dic 2026, actualizada tras S1):** el «selector de mascotas», el
> desplegable de evaluación y los assets de Claude/Pip V2/V3 descritos abajo eran
> **temporales de evaluación**: **ya se retiraron en S1** y la UI es solo **Pip V4**
> (`/pet/pip-baby-v4-rig.glb` + póster/avatar de Meli), con fallback CSS. La visión
> sigue añadiendo composer único, micrófono push-to-talk, boca de habla (S1 ya mueve
> la boca en texto) y director de animación (S4/S5/S6). Ver `PROJECT_SPEC.md`
> §6.2/§11.

## Fases aplicadas

| Fase | Contenido | Estado |
|---|---|---|
| 1 | Sesión same-origin (proxy Vite `/api`+`/health` → API), avisos accionables en el composer; requisitos intactos (preguntar con sesión, enseñar con email verificado) | ✅ |
| 2 | Vida visible: respiración más perceptible, deriva ocular ambiental con pausas, parpadeo doble ocasional (25 %), selector temporal «Probar gesto» (`?gesture=<acción>`), cache-busting del GLB (`?v=2`) | ✅ |
| 3–4 | Mundo full-bleed (`components/NightSky.tsx`): cielo, estrellas titilantes, estrella fugaz, Tierra SVG con continentes/nubes/atmósfera, luna, nubes, colinas, rayos, luciérnagas, bokeh, viñeta y grano. Marca v2 (`Logo.tsx` + favicon), Fredoka/Nunito autoalojadas (`public/fonts/`, OFL, latino, `font-display: swap`), tokens nocturnos y glass v2 | ✅ |
| 5 | Escena hero: saludo grande con degradado, Meli 3D con cámara baja hero + deriva/parallax de puntero, rig de luces cálida/fría de cine, orbe con glow multicapa/luz/chispas que reaccionan al estado, sombra de contacto; selector «Elige tu mascota» con avatares transparentes reales; toggle 3D/2D; carga con póster de Meli y fallback 2D ilustrado (sin blob emoji) | ✅ |
| 6 | Coreografía y deleite: entradas escalonadas, efectos de mundo por estado (halo/pulso en listening, anillo y tinte violeta en thinking, estallido dorado en learn, lluvia y desaturación en error), composer píldora blanca con botón circular, chat glass, personalidad con barras degradadas, pie con «¿Cómo funciona?»/«Una mascota para todos»/estado colapsable, responsive 1440/1024/390, `focus-visible`, `prefers-reduced-motion`/`reduced-transparency` | ✅ |

## Recursos visuales

- **Avatares** (`apps/web/public/pet/avatars/*.png`, 256×256): renders transparentes reales de cada GLB (capturados en la propia web con `?creature=<id>` y `prefers-reduced-motion`), con fondo circular degradado en CSS.
- **Póster / fallback 2D** (`apps/web/public/pet/pip-poster.png`): render transparente de Pip V4 para la vista 2D, el error y la animación de carga.
- **Fuentes** (`apps/web/public/fonts/`): Fredoka 500/600/700 y Nunito 400/600/700/800 (OFL, subconjunto latino, woff2) enlazadas desde `index.html`; sin CDN.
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
