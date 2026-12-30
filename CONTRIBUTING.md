# Contribuir a LA MASCOTA DEL MUNDO

**Leer en:**
[Español](./CONTRIBUTING.md) ·
[English](./CONTRIBUTING.en.md) ·
[简体中文](./CONTRIBUTING.zh-Hans.md) ·
[繁體中文](./CONTRIBUTING.zh-Hant.md) ·
[हिन्दी](./CONTRIBUTING.hi.md) ·
[العربية](./CONTRIBUTING.ar.md) ·
[Français](./CONTRIBUTING.fr.md) ·
[বাংলা](./CONTRIBUTING.bn.md) ·
[Português](./CONTRIBUTING.pt.md) ·
[Русский](./CONTRIBUTING.ru.md) ·
[اردو](./CONTRIBUTING.ur.md) ·
[Bahasa Indonesia](./CONTRIBUTING.id.md) ·
[Deutsch](./CONTRIBUTING.de.md) ·
[日本語](./CONTRIBUTING.ja.md)

> **Idioma principal: español.** Esta es la versión canónica; si alguna
> traducción difiere, prevalece esta versión.

Gracias por ayudar a construir la única mascota compartida por todo el mundo.

Hay dos formas independientes de participar — por favor, no las mezcles:

- **Enseñar a la mascota** ocurre *dentro de la aplicación*, no en GitHub. No
  requiere cuenta de GitHub ni Pull Requests. El prototipo local ya permite
  conversar, enseñar y cuidar; la enseñanza pública espera throttling,
  autenticación y moderación completa.
- **Mejorar el proyecto** (código, documentación, ideas) ocurre aquí en GitHub.
  Esta guía cubre solo esa vía.

## Antes de empezar

1. Lee [`PROJECT_SPEC.md`](./PROJECT_SPEC.md) (v0.6) — es el documento
   fundacional. Sus principios (§3), tecnologías acordadas (§4) y reglas de
   desarrollo (§18) no se cambian unilateralmente; las preguntas pendientes
   están en §17 y no deben inventarse en silencio.
2. Lee [`docs/implementation-decisions.md`](./docs/implementation-decisions.md)
   para las decisiones operativas (versiones, tooling, estructura).
3. Consulta el estado actual con honestidad en la tabla de
   [`README.md`](./README.md): las fases S0–S4 (cuentas, conversación natural,
   memoria privada, curiosidad, cuidados, director de animación) están
   implementadas y probadas en local; la voz autogestionada (S5–S6), la
   moderación completa y el despliegue siguen pendientes.

## Configuración local

Requisitos: **Python 3.13** mediante [uv](https://docs.astral.sh/uv/),
**Node.js 24 + pnpm** y **Docker** (PostgreSQL en desarrollo).

Arranque rápido (arranca base de datos, migraciones, semilla, API y web):

```bash
cp .env.example .env        # rellena POSTGRES_PASSWORD, DJANGO_SECRET_KEY y DATABASE_URL
pnpm install
uv --directory apps/api sync
pnpm dev:local
```

O arranque manual:

```bash
openssl rand -hex 24        # contraseña local de PostgreSQL (mismo valor en ambas variables)
openssl rand -hex 32        # DJANGO_SECRET_KEY
pnpm db:migrate
pnpm db:seed                # siembra la mascota provisional (idempotente)
pnpm dev:api                # terminal 1: Django en 127.0.0.1:8001
pnpm dev:web                # terminal 2: Vite en localhost:5173
```

Notas:

- Las credenciales de IA viven solo en el `.env` del backend, nunca en el
  frontend. `AI_PROVIDER=mock` es el valor por defecto (determinista, sin red,
  sin coste). El proveedor real es solo para experimentación local (P-03).
- Si el puerto `5433` está ocupado, cambia `POSTGRES_PORT` y el puerto de
  `DATABASE_URL` a la vez.

## Hacer cambios

1. Haz fork del repositorio y crea una rama temática desde `main`.
2. Mantén los cambios coherentes con el código cercano y con el spec:
   - Backend: modelos/servicios (dominio) separados de las vistas DRF; el
     backend es el único escritor de la memoria; la capa de IA
     (`apps/api/worldpet/ai.py`) nunca debe acceder a la base de datos ni
     asignar identidades persistentes.
   - Frontend: el estado fluye del backend a las props de `PetViewport`; la capa
     de renderizado debe seguir siendo independiente de la lógica de dominio.
   - La mascota se direcciona **siempre por su identidad fija (`id = 1`)** —
     nunca «la primera mascota» (`first()`/`LIMIT 1` están prohibidos por
     diseño).
3. Añade o actualiza pruebas para los cambios de comportamiento.
4. Ejecuta las comprobaciones antes de abrir un pull request:

   ```bash
   pnpm test          # Vitest (frontend) + pytest (backend, BD de test aislada)
   pnpm typecheck     # TypeScript
   pnpm build         # build de producción del frontend
   pnpm api:check     # comprobación de sistema de Django
   ```

5. Abre el pull request con una descripción clara de *qué* y *por qué*. El
   mantenedor revisa; nada se fusiona sin revisión.

## Acuerdo de Licencia de Colaborador

Se pretende que las contribuciones de código y documentación se hagan bajo el
Acuerdo de Licencia de Colaborador del proyecto: conservas tu copyright y
concedes al proyecto los permisos necesarios para usar, modificar, incorporar,
mantener y explotar comercialmente las contribuciones aceptadas. El texto
actual es un **borrador conceptual** pendiente de revisión legal profesional:
[`docs/legal/CONTRIBUTOR_LICENSE_AGREEMENT.md`](./docs/legal/CONTRIBUTOR_LICENSE_AGREEMENT.md).

Hasta que se publiquen el texto definitivo del CLA y el mecanismo de aceptación,
las contribuciones se gestionan caso por caso por el mantenedor — no trates el
borrador como firmado y no envíes trabajo cuyos derechos no poseas.

## Ideas, errores y debate

Abre un issue para errores, propuestas y preguntas sobre comportamiento,
personalidad, aprendizaje, memoria, arquitectura o evolución. Las ideas
generales que compartas en un issue no se convierten en propiedad exclusiva de
nadie ni obligan al proyecto a implementarlas.

## Reglas firmes

- **Nunca** subas secretos, un `.env` real, volcados/backups de base de datos ni
  datos personales. `.env.example` contiene solo valores de ejemplo seguros.
- No presentes el proyecto como open source OSI ni reutilices su código más
  allá de los [términos de uso del código](./docs/legal/CODE_USE_TERMS.md).
- No afirmes que una decisión pendiente del spec (lista en `PROJECT_SPEC.md`
  §17) está resuelta en código, documentación o comentarios.
- Sigue el [Código de Conducta](./CODE_OF_CONDUCT.md); informa de problemas de
  seguridad mediante [`SECURITY.md`](./SECURITY.md), nunca en issues públicos.
- Si traduces documentación, sigue
  [`docs/i18n/TRANSLATION_STATUS.md`](./docs/i18n/TRANSLATION_STATUS.md) y
  mantén los enlaces internos y comandos intactos.

## Gobernanza

Cómo se revisan y aceptan las decisiones se describe en
[`GOVERNANCE.md`](./GOVERNANCE.md) (modelo interino de mantenedor único).
