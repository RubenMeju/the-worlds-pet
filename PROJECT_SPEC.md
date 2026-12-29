# THE WORLD'S PET — PROJECT_SPEC

**Documento fundacional y de referencia técnica. Versión 0.5 — 29 de diciembre de 2026.**
Sustituye y consolida el documento «THE WORLD'S PET» v0.2 y las versiones 0.3/0.4 de este spec.
Si este documento y una instrucción posterior se contradicen, prevalece lo acordado más
recientemente con el promotor; las decisiones marcadas como *pendientes* (§17) no deben
darse por tomadas.

> **Nota de cambios v0.5 (revisión arquitectónica, sin cambios funcionales):** los alias
> dejan de ser únicos por término para admitir ambigüedad (§7/§12); la identidad de la
> mascota única queda fijada por restricción de BD con inicialización transaccional
> (§12); las aportaciones de enseñanza conservan su texto original vinculado al
> conocimiento (§7/§8/§12/§14); la identidad de los conceptos la asigna solo el backend
> (§7/§8/§10/§12); y la configuración del backend se expresa en variables propias de
> Django, sin `NODE_ENV` (§14). La arquitectura Django de la v0.4 no cambia.

> **Nota de cambios v0.4:** el backend pasa de Node.js + Fastify + Drizzle a
> **Python + Django + Django REST Framework + Django ORM** (§4–§6, §12, §13, §15),
> porque el proyecto necesita madurez en gestión de conocimiento, usuarios, moderación,
> relaciones entre datos y herramientas administrativas. Se mantienen intactos la
> visión, los principios (§3), la memoria mundial (§7), el aprendizaje (§8), la
> personalidad (§9), el `AIProvider` con OpenCode Go como primer proveedor previsto
> (§10), la mascota 3D (§11) y el multilingüismo (§7/§14). La implementación que ya
> existe en el repositorio es anterior a esta decisión (Fase 1 con Fastify/Drizzle) y
> deberá migrarse en una tarea separada y aprobada; hasta entonces, este documento
> describe la arquitectura objetivo acordada, no el estado actual del código.

> Este documento no autoriza por sí solo a empezar la implementación: el arranque es la Fase 1 (§15).

---

## 1. Visión y propósito

THE WORLD'S PET es una aplicación web comunitaria y persistente con **una única mascota
digital compartida por todo el mundo**. No hay una mascota por usuario, ni por país, ni
por idioma: hay una identidad, una memoria, una personalidad y una historia globales,
construidas con las aportaciones de la comunidad.

La criatura parte de un conocimiento muy limitado. Debe poder enseñarle cosas, cuidarla,
jugar con ella, preguntarle y verla desarrollarse. Lo que aprende de forma válida pasa a
formar parte de una memoria compartida e independiente del idioma: quien enseña algo en
español puede ser respondido después, en inglés, en chino o en cualquier otro idioma
soportado, por otra persona distinta (§7).

El objetivo no es un chatbot que ya lo sabe todo, sino demostrar que una comunidad puede
criar una criatura digital cuya evolución merezca la pena seguir: que alguien le enseñe
algo hoy, vuelva mañana y descubra que realmente lo recuerda. Su nombre, su fecha de
«nacimiento» y su diseño definitivo están pendientes (§17); no deben inventarse.

## 2. Concepto y funcionamiento de la mascota

Al entrar, el visitante encuentra a la criatura como centro absoluto de la página y puede:

- Hablar con ella y hacerle preguntas.
- Enseñarle conocimientos («Esto es un perro», «Los pulpos tienen tres corazones»).
- Alimentarla, acariciarla y jugar (sin coste de IA por estas acciones simples).
- Ver qué sabe, qué está descubriendo y qué aún desconoce.
- Consultar sus recuerdos, descubrimientos e historia.

La mascota **debe poder desconocer cosas**: si no tiene un conocimiento válido, lo dice
(«No sé qué es eso todavía. ¿Me lo enseñas?») en lugar de inventar una respuesta. Esta
ignorancia honesta es parte esencial del producto y de la motivación para enseñarle.

Todo lo aprendido puede rastrearse hasta su origen: la mascota puede recordar, en
términos generales, qué aprendió primero, en qué idioma se lo enseñaron y cuándo, sin
necesidad de exponer datos personales de quien enseñó.

## 3. Principios fundamentales (no modificar sin autorización expresa)

1. **Una sola mascota.** Una identidad, una memoria, una personalidad y un estado de
   vida compartidos. Nunca mascotas individuales.
2. **La memoria pertenece a la aplicación, no al proveedor de IA.** La IA interpreta y
   expresa; el conocimiento vive en nuestro PostgreSQL y sobrevive a cualquier cambio
   de proveedor o modelo.
3. **Aprender no es entrenar la IA.** No entrenaremos modelos propios. Al enseñar algo
   se actualiza la base de datos, no los pesos de un modelo.
4. **El backend decide; la IA propone.** Ningún mensaje modifica la memoria directamente:
   la IA devuelve propuestas estructuradas (§8) y el backend las valida, deduplica,
   comprueba contradicciones y decide qué se guarda.
5. **Independencia del idioma.** Los conceptos se guardan por identidad (`concept_id`),
   no por la palabra usada al enseñarlos, y nunca se duplican por idioma. El idioma
   (etiqueta BCP 47, con script cuando aplique: `zh-Hans`, `zh-Hant`…) solo determina
   cómo se expresa la respuesta, preferentemente en el idioma de la persona que pregunta.
6. **Honestidad epistémica.** Si no lo sabe, lo dice. Si algo es controvertido, no lo
   presenta como certeza. Nunca fingir que recuerda algo que no está en la base de datos.
7. **Evolución gradual.** La personalidad cambia por experiencias acumuladas y con
   límites por evento; una interacción aislada no transforma a la criatura.
8. **Sin propietarios.** Nadie puede borrar la personalidad, apropiarse de la memoria ni
   imponer conocimientos sin validación. Los usuarios no borran conocimiento aceptado.
9. **Independencia tecnológica.** Código, base de datos, lógica de juego y configuración
   bajo nuestro control, en local primero y en un VPS propio después. Nada de servicios
   gestionados (Firebase, Supabase, Cloudflare Workers…) para la infraestructura central.
10. **Sencillez y coste razonable.** Sin dependencias ni infraestructura innecesarias.
    No construir para millones de usuarios antes de validar la experiencia.
11. **Apta para la comunidad general, incluidos menores.** Moderación y privacidad desde
    el diseño (§14).
12. **Verdaderamente multilingüe y mundial.** Debe dar servicio a usuarios de todo el
    mundo, no solo en español e inglés: la memoria es independiente del idioma (§7) y
    la arquitectura (UTF-8/Unicode, i18n, RTL) debe estar preparada desde el principio
    para los idiomas objetivo de §7 y para añadir más sin tocar el núcleo (§14).

## 4. Arquitectura tecnológica acordada

| Capa | Tecnología | Notas |
|---|---|---|
| Frontend | React + TypeScript + Vite | SPA responsive (escritorio y móvil), preparada para i18n y RTL desde el inicio (§6.2, §14) |
| Mascota 3D | Three.js / React Three Fiber (candidatos) | Decisión final tras spike en Fase 3 (§11, §17) |
| Backend | Python + Django + Django REST Framework | Único escritor de la memoria; servicios de dominio separados de las vistas HTTP (§6.1) |
| Base de datos | PostgreSQL + Django ORM | Migraciones nativas de Django, versionadas |
| Validación | Serializers de DRF + validaciones de dominio | En el backend (Python); el frontend valida su entrada frente al contrato de la API |
| API | REST con DRF (inicial) | WebSockets solo cuando una función lo requiera |
| IA | Interfaz propia `AIProvider` (Python) + adaptadores (§10) | `OpenCodeGoProvider` como proveedor real desde el prototipo (Fase 2), sujeto a verificación (§17 P-03); mock solo para tests y desarrollo sin consumo de IA; selección del proveedor por configuración del backend |
| Procesamiento asíncrono | Celery + Redis (a evaluar) | Solo cuando las necesidades reales lo justifiquen; no obligatorio en la primera versión (§6.3) |
| Infraestructura | Docker Compose, Git | Local → VPS Linux propio |
| Proxy inverso / HTTPS | Caddy | En despliegue (Fase 7) |

Flujos: `Usuario → Frontend → Backend → recuperación de memoria → AI Provider → modelo →
Backend (validación) → PostgreSQL / respuesta → Frontend`. El modelo de IA **nunca**
accede directamente a PostgreSQL ni a credenciales: solo recibe el contexto mínimo ya
seleccionado por el backend y devuelve datos estructurados o texto.

## 5. Tecnologías y justificación

- **React + Vite + TypeScript (frontend):** ecosistema y desarrollo rápido del lado del navegador. El tipado del frontend se alinea con el contrato de la API; ya no hay un paquete de tipos único compartido con el backend, porque el backend pasa a ser Python (§6.2, §17 P-14).
- **Django + Django REST Framework (backend):** framework completo y maduro para una aplicación cuyo peso está en el dominio —conocimiento, memoria compartida, usuarios, moderación, relaciones entre datos y administración— más que en servir HTTP: ORM con migraciones, autenticación/usuarios, permisos, panel de administración y herramientas de gestión integradas. DRF aporta la API REST, serializers y validación de entrada/salida.
- **PostgreSQL:** memoria mundial madura y autoalojable; soporta el modelo relacional de conceptos/claims y, si algún día hiciera falta, `pgvector` sin cambiar de motor.
- **Django ORM:** modelos, relaciones, restricciones e índices declarativos en Python, transacciones (`transaction.atomic`) para escrituras de memoria y migraciones nativas versionadas en el propio proyecto Django (útil para deduplicación y contradicciones, con SQL cuando el ORM no baste).
- **Validación en el backend:** serializers de DRF para la entrada HTTP y esquemas/validadores Python en la frontera con cada proveedor de IA para sus salidas (§10); las reglas de aceptación del conocimiento viven en los servicios de dominio, no en las vistas (§6.1).
- **Docker Compose:** el mismo entorno reproducible en local y en el VPS.
- **Caddy:** HTTPS automático y proxy inverso con configuración sencilla en el VPS.
- **AI Provider propio:** desacoplar la lógica del juego de cualquier proveedor (§10).
- **3D en el navegador (Three.js/R3F):** la mascota debe sentirse viva sin motor propio ni infraestructura gráfica compleja (§11).

Queda descartado por decisión expresa: entrenar modelos propios, motores 3D propios,
bases gestionadas o plataformas todo-en-uno para la infraestructura central. El anterior
stack de backend (Node.js + Fastify + Drizzle) queda sustituido por esta decisión v0.4
y no debe seguir usándose como referencia para el backend (el frontend sí conserva
TypeScript, pero solo en el lado del navegador).

## 6. Arquitectura de frontend y backend

### 6.1. Backend (`apps/api`, Django)

Proyecto Django (Python) con Django REST Framework para la API. Responsabilidades:
usuarios e identidad de visitante, interacciones, pipeline de aprendizaje (§8),
recuperación de memoria, personalidad (§9), moderación y límites, registro de uso de
IA (§10) y la API REST. Endpoints iniciales (Fase 2; prefijo `/api`):

- `GET /health` — salud del servicio y de la base de datos.
- `GET /api/pet` — estado público: nombre, mood, energía, edad/existencia, rasgos actuales.
- `GET /api/pet/history` — hitos y descubrimientos recientes (diario público).
- `POST /api/interactions/teach` — enseñar un conocimiento (proceso de §8).
- `POST /api/interactions/ask` — preguntar; responde usando la memoria o admite desconocer.
- `POST /api/care/feed | /api/care/pet | /api/care/play` — acciones de cuidado (Fase 5, sin IA).
- `GET /api/concepts` — conceptos aprendidos (listado público, paginado; detalle en fases posteriores).

**Separación interna (obligatoria):**

- **Modelos (Django ORM):** persistencia y restricciones de integridad (§12); sin lógica de negocio HTTP.
- **Servicios de dominio:** aprendizaje y validación de aportaciones (§8), recuperación de memoria (§7), personalidad (§9), moderación y registro de IA (§10). Son Python puro sin dependencia de `request`/HTTP, usan transacciones cuando escriben memoria y el backend es el único que acepta y persiste conocimiento.
- **API (DRF):** vistas/routers finos, serializers de validación, permisos y throttling; traducen HTTP ↔ servicios y no contienen las reglas de aprendizaje ni de memoria.
- **Proveedores de IA:** adaptadores tras la interfaz `AIProvider` (§10), sin acceso a modelos de BD.

Toda entrada HTTP se valida con serializers de DRF y las salidas de IA con esquemas
Python en la frontera del proveedor (§10); errores con formato único de DRF; CORS
restringido al origen del frontend; límites de tamaño de cuerpo y de tasa en la
configuración de Django/DRF y en el proxy (§14); claves de IA y `SECRET_KEY` solo en
variables de entorno del backend (§14). La conversación es mayoritariamente *sin
estado* por petición: el contexto lo construye el backend desde la memoria, no un
historial infinito de chat. Un entorno local puede servir Django con el servidor de
desarrollo y el definitivo en producción se decide en la Fase 7 (§17 P-01/P-12).

### 6.2. Frontend (`apps/web`, React + Vite)

Una sola experiencia centrada en la mascota, no un panel de administración:

- **Escenario 3D** con la criatura, sus animaciones y su estado emocional (§11).
- **Zona de interacción:** campo para hablar/preguntar, acción explícita de «enseñar» y acciones de cuidado.
- **Paneles informativos:** estado y personalidad, últimos descubrimientos, diario/historia, idiomas conocidos.
- **Interfaz internacionalizada (i18n):** ningún texto visible hardcodeado en un idioma;
  claves con recursos por locale (`es`, `en`, …) y traducción progresiva (§7, §17 P-11),
  formatos regionales con `Intl` (fechas, números) y soporte de dirección RTL
  (atributo `dir`, CSS con propiedades lógicas) para idiomas como el árabe o el urdu.

El frontend consume la API REST (DRF) y mantiene sus tipos TypeScript alineados con el
contrato de esa API (§17 P-14). No accede nunca directamente a PostgreSQL ni al
proveedor de IA, no contiene claves ni lógica de memoria: reacciona al `mood`/estado
devuelto por el backend para animar a la mascota. La interfaz debe funcionar sin WebGL
degradando con elegancia (§11).

### 6.3. Comunicación

REST desde el inicio (Django REST Framework). WebSockets se introducirán solo si una
función en tiempo real lo justifica (p. ej., actividad comunitaria en vivo); no por defecto.

**Procesamiento asíncrono:** Celery + Redis podrán incorporarse para tareas en segundo
plano (p. ej. extracción larga, moderación diferida o recordatorios) cuando las
necesidades reales lo justifiquen —latencia, volumen o reintentos con estado—. No son
requisito de la primera versión ni deben introducirse por adelantado (§17 P-13). Si se
adoptan, los servicios de dominio invocados por tareas serán los mismos que usa la API,
con operaciones idempotentes donde escriban memoria.

## 7. Diseño de la memoria mundial

La memoria se divide en cinco sistemas, todos en PostgreSQL. No se guardan todas las
preguntas ni las conversaciones indefinidamente (§14): sí se conservan el texto
original de las aportaciones **utilizadas para enseñar**, con su idioma, fecha, tipo y
estado de moderación, vinculados a los conocimientos que originaron; y se evita
recopilar información personal innecesaria.

1. **Memoria conceptual:** conceptos universales con `id` propio, categoría, descripción,
   estado de validación y nivel de confianza. Las palabras de cualquier idioma que
   designen el mismo concepto apuntan a su mismo `id`. Ese identificador estable —y su
   `canonical_key` (único, inmutable una vez asignado)— lo crea y controla **solo el
   backend**: la IA puede proponer etiquetas o claves candidatas, pero nunca asigna
   identificadores internos definitivos ni crea identidades persistentes sin validación
   del backend (§8, §10, §12).
2. **Memoria lingüística:** alias por idioma, identificados por etiqueta BCP 47
   (`language`: `es`, `en`, `zh-Hans`, `zh-Hant`, `ar`, `ur`…; nunca un enum cerrado de
   idiomas en el esquema —añadir un idioma es añadir datos, no migrar el núcleo—).
   Cada alias conserva su `term` original (tal como se escribió: sistema de escritura,
   ortografía y variantes incluidos) y un `normalized_term` para búsqueda (Unicode NFC,
   case-folding donde el script lo tenga, espacios normales y puntuación final retirada
   de forma consciente del script). Un mismo concepto puede tener **varios alias en el
   mismo idioma** (variantes ortográficas, plurales, escritura kanji/kana, simp./trad.),
   con unicidad por `(concept_id, language, normalized_term)` —el mismo concepto no
   repite el mismo alias normalizado en el mismo idioma—. En cambio, `(language,
   normalized_term)` es solo un **índice de búsqueda sin unicidad global**: un mismo
   término normalizado en un idioma puede apuntar a **conceptos distintos** (homónimos,
   polisemia, contextos diferentes) y eso es válido y esperado; nunca se fusionan dos
   conceptos por compartir una palabra. Si una búsqueda devuelve varios conceptos, hay
   ambigüedad y debe resolverse con el contexto o pedir aclaración (§7 Recuperación).
   La normalización nunca debe
   destruir información con significado (p. ej. diacríticos como la `ñ`): las variantes
   se guardan como alias adicionales, no se «corrigen» borrando el original.
3. **Memoria de conocimiento (claims):** afirmaciones estructuradas
   `sujeto — relación — objeto`, donde el objeto puede ser otro concepto o un valor
   literal (texto/número). Cada claim distingue tipo (`fact` | `opinion` | `preference` |
   `proposal`), estado (`proposed` | `accepted` | `disputed` | `rejected`), confianza y
   número de fuentes. Hechos, opiniones y preferencias nunca se mezclan.
4. **Memoria de experiencias:** acontecimientos de la vida de la mascota (aprendió un
   concepto, descubrió una palabra, celebró un hito…), con fecha, idioma de origen,
   conceptos relacionados e importancia. De aquí se alimenta el diario público.
5. **Memoria de personalidad:** rasgos actuales e historial de cambios con su motivo (§9).

**Requisito multilingüe global (idiomas objetivo iniciales).** La mascota debe poder
comprender, aprender y responder en los idiomas más utilizados del mundo. Objetivo
inicial — conversación y memoria, no necesariamente interfaz traducida el día 1 (§15):
inglés (`en`), chino simplificado (`zh-Hans`) y tradicional (`zh-Hant`), español (`es`),
hindi (`hi`), árabe (`ar`, RTL), francés (`fr`), bengalí (`bn`), portugués (`pt`;
variantes regionales como `pt-BR`/`pt-PT` cuando se conozcan), ruso (`ru`), urdu
(`ur`, RTL), indonesio (`id`), alemán (`de`) y japonés (`ja`): 14 etiquetas BCP 47
para 13 lenguas. «Objetivo» significa que la arquitectura los soporta desde el inicio
y que un idioma solo se declara *soportado* cuando supera las pruebas de §16 con el
proveedor real (§10); la incorporación es progresiva y medida, no una promesa el día 1.
Añadir idiomas después no debe requerir cambios en el núcleo: ni enums cerrados de
idioma, ni lógica atada a un alfabeto, ni tokenización por espacios del español/inglés.

**Resolución de conceptos entre idiomas.** Al enseñar, la IA real puede proponer alias
en el idioma de origen y en otros idiomas objetivo; el backend valida cada alias
(etiqueta/script coherentes, normalización, duplicados) antes de guardarlo con su
procedencia. Al preguntar en un idioma sin alias registrado para ese concepto, el
backend debe poder resolverlo igualmente: primero por `canonical_key`/alias existentes
con búsqueda tolerante a variantes, y si no hay coincidencia, pidiendo a la IA que
proponga el concepto (y el alias) — la propuesta se valida y, si se acepta, queda
guardada como alias con su fuente para la próxima vez. Nunca se crean conceptos
duplicados solo porque cambie el idioma, ni se asume que otro script se separa por
espacios (chino/japonés) o que todo se escribe de izquierda a derecha (árabe/urdu).
Si el término resuelve a **varios conceptos** (índice de búsqueda con más de un
resultado) o si la confianza es baja, el backend usa el contexto de la interacción para
desambiguar y, si no basta, pide aclaración o reconoce que no lo sabe: nunca elige un
concepto arbitrario ni fusiona conceptos distintos que comparten palabra (§2, §16).
Enseñar tampoco asigna identidad por sí solo: la propuesta de la IA se contrasta con los
conceptos existentes y solo el backend decide reutilizar un `id`/`canonical_key` o crear
uno nuevo (§8, §12).

**Procedencia:** cada claim aceptado conserva sus fuentes (`claim_sources` →
`contributions`): quién/qué sesión aportó, en qué idioma, cuándo y con qué estado de
moderación. Las aportaciones utilizadas para enseñar además **conservan su texto
original íntegro**, vinculado a los claims (y alias) que originaron; las preguntas y el
resto de conversaciones no se conservan indiscriminadamente ni de forma indefinida
(§12/§14). Esas fuentes son la base para deduplicar, reforzar confianza y gestionar
contradicciones sin borrar historia.

**Recuperación:** ante una pregunta se resuelve primero el término por los alias
(coincidencia normalizada exacta sobre `normalized_term`, incluidas las variantes
ortográficas o de script registradas como alias). Esa búsqueda puede devolver
**candidatos múltiples** cuando el término es ambiguo entre conceptos: el backend los
desambigua con el contexto de la pregunta o pide aclaración, sin escoger uno
arbitrariamente ni fusionarlos. Solo si no existe ningún candidato se pide a la IA
proponer a qué concepto podría responder, y el backend lo valida (esa propuesta no crea
identidad por sí misma, §8). Se envía al modelo **únicamente** el
contexto relevante (concepto + claims aceptados/disputed relacionados + personalidad),
nunca la base de datos completa. Si no hay memoria suficiente, la mascota admite que no
lo sabe; el backend no rellena huecos con conocimiento del modelo.

## 8. Sistema de aprendizaje

El backend es el único que puede modificar la memoria. Pipeline por aportación:

1. **Recepción:** se valida el mensaje (tamaño en caracteres Unicode, no en bytes;
   idioma/script detectado o declarado como etiqueta BCP 47 —el cliente puede declarar
   su locale y la IA/backend afinar el idioma real del texto—; límites anti-spam). Si la
   aportación se utiliza para enseñar, se registra como `contribution` con su texto
   original, idioma, fecha, tipo y estado de moderación, y quedará vinculada a lo que
   origine (§7, §12); las preguntas no se conservan indiscriminadamente (§14).
2. **Moderación previa:** filtros básicos de contenido inapropiado, datos personales e intentos de manipulación; lo rechazado no continúa (§14).
3. **Comprensión:** el AI Provider extrae una propuesta estructurada, validada en Python contra el esquema de la frontera del proveedor (§10) antes de que ningún servicio la use:
   concepto(s), categoría, alias en el idioma de origen —y, si el proveedor los propone
   con confianza suficiente, alias equivalentes en otros idiomas objetivo (§7)—, relación
   y objeto/valor (con su idioma si es texto literal), tipo de afirmación e idioma/script
   de entrada (BCP 47). Ejemplo: «Los pulpos tienen tres corazones» →
   `{ concept: "octopus", aliases: { es: "pulpo", en: "octopus", "zh-Hans": "章鱼" }, relation: "has", object_value: "tres corazones", type: "fact", language: "es" }`
   (las equivalencias multilingües las propone la IA real —`OpenCodeGoProvider` en el prototipo— y el backend las valida antes de guardarlas, §7/§10; el mock es determinista, por fixtures y solo para pruebas/desarrollo sin consumo). La propuesta no incluye identificadores internos persistentes: como mucho sugiere etiquetas/clave canónica candidatas, y una variación en la redacción del modelo nunca debe bastar para crear un concepto nuevo (§10).
4. **Comprobación e identidad (solo backend):** el servicio resuelve a qué concepto se
   refiere la propuesta —por alias existentes y `canonical_key`—, detecta duplicados y
   candidatos ambiguos (el mismo término puede apuntar a varios conceptos, §7), y decide
   si reutiliza un `id`/`canonical_key` existente o crea uno nuevo asignado por el propio
   backend. ¿Es duplicado? ¿Contradice un objeto existente para el mismo
   sujeto+relación? ¿Es una broma/manipulación evidente? Ninguna propuesta de la IA crea
   por sí sola una identidad persistente.
5. **Validación y decisión:**
   - Duplicado → se añade como fuente, sube ligeramente la confianza, no se crea otro claim.
   - Nuevo y sin contradicciones → se acepta con confianza inicial baja-media (aceptado ≠
     certeza: la mascota puede expresarlo con cautela) y queda registrado con su fuente.
   - Contradictorio → se guarda como `disputed` junto al existente; no se borra ninguno
     y la mascota no presenta ninguna versión como verdad segura.
   - Opinión/preferencia → se guarda como tal, nunca como hecho.
   - Inapropiado o manipulador → se rechaza y se registra el motivo.
   - Umbrales numéricos exactos de confianza/aceptación: pendientes de ajuste empírico (§17).
6. **Almacenamiento:** transacción atómica en PostgreSQL desde el servicio de
   aprendizaje (crear el concepto solo si el backend decidió una identidad nueva —
   asignando él el `id` y el `canonical_key` estable— o reutilizar el existente; alias,
   claim, fuentes con la aportación original ya registrada, y el recuerdo de experiencia
   si es relevante: primer aprendizaje, nuevo idioma, hito…).
7. **Respuesta:** la mascota reacciona con su personalidad usando el conocimiento ya
   almacenado (nunca usando el texto crudo como si fuera memoria validada).
8. **Evolución:** si la experiencia es relevante, se registra el recuerdo y pueden
   ajustarse rasgos de personalidad dentro de los límites de §9.

## 9. Sistema de personalidad

Rasgos iniciales (0–100, semillas y valores de arranque pendientes, §17): curiosidad,
sociabilidad, humor, valentía, afectividad y paciencia. Se guardan en una fila única
vinculada a la mascota (singleton) y **todo cambio genera un `PersonalityEvent`** con
valor anterior, nuevo y motivo legible: la evolución debe poder explicarse.

Reglas: cambios pequeños por evento (delta acotado, p. ej. ±1–2 puntos) y límites por
periodo; ninguna interacción aislada transforma a la criatura. Ideas de reglas
(pendientes de calibración, no valores cerrados): aprender algo nuevo → curiosidad;
ser preguntada y acertar → sociabilidad; recibir cariño constante → afectividad.
La personalidad influye en: tono de las respuestas (contexto cualitativo al AI Provider:
rasgos altos/medios/bajos, no los números crudos si no aportan), probabilidad de actuar
y de invitar a enseñar, reacciones y animaciones (§11) y estados de ánimo.

Estado vital (mood, energía) separado de los rasgos: la energía/mood se calculan a
partir de acciones de cuidado y del paso del tiempo; la criatura existe y registra
acontecimientos aunque nadie esté conectado (el tiempo pasa también sin usuarios).

## 10. Integración y abstracción de proveedores de IA (AI Provider)

Capa propia obligatoria. La lógica del juego **no** llama a ningún proveedor directamente.
Interfaz conceptual en Python (un `Protocol`/clase base del backend; los esquemas de
entrada/salida viven en el propio backend —p. ej. dataclasses o serializers dedicados—
y se validan en la frontera de cada adaptador antes de devolver datos a los servicios):

```python
class AIProvider(Protocol):
    name: str

    def extract_knowledge(self, *, text: str, language: str | None = None) -> KnowledgeProposal:
        """Propuesta aún no guardada: el backend decide (§8)."""

    def generate_pet_response(self, *, user_text: str, language: str,
                              memory_context: MemoryContext,
                              personality: PersonalitySummary,
                              pet_state: PetState) -> PetResponse: ...

    def resolve_alias(self, *, term: str, language: str,
                      candidates: list[ConceptRef]) -> ConceptRef | None: ...
```

`resolve_alias` es opcional en la práctica: la interfaz lo contempla, pero un adaptador
puede no soportarlo y el backend debe seguir funcionando sin él (resolución por alias y
`canonical_key`, §7).

**Identidad conceptual (solo backend):** un adaptador propone conceptos, relaciones y
alias como *sugerencias*, nunca como identidades persistentes. No conoce los `id`
internos ni el esquema de BD: cuando el backend le pasa candidatos para `resolve_alias`,
usa referencias opacas aportadas por el propio backend, y cualquier correspondencia
devuelta solo vale si el backend la valida y la mapea a su identidad ya existente
(§7/§8). Crear o reutilizar un concepto —y asignar su `id` y su `canonical_key` estable—
es responsabilidad exclusiva de los servicios Django.

**Decisión (dic. 2026): `OpenCodeGoProvider` es el primer adaptador real y el proveedor
principal desde la fase de prototipo (Fase 2)**, tanto para extraer conocimiento como
para generar las respuestas de la mascota. El mock deja de ser el proveedor principal:

- `OpenCodeGoProvider` — primer adaptador real. Traduce la interfaz `AIProvider` a la
  API de OpenCode Go y viceversa; no conoce el esquema de la base de datos, no decide qué
  se acepta ni asigna identidades de conceptos: la validación, la memoria, la identidad
  conceptual y la personalidad siguen siendo del backend (§7–§9).
- `MockAIProvider` — determinista, por fixtures y reglas simples; **únicamente** para
  pruebas automatizadas y desarrollo sin consumo de IA (sin red, sin cuotas ni coste).
  No finge comprensión multilingüe general y no sirve para validar el objetivo de §16.
- Otros proveedores futuros se incorporan como nuevos adaptadores que implementan
  `AIProvider`, sin tocar los servicios de negocio, la memoria ni la personalidad.

**Selección del proveedor:** únicamente mediante la configuración del backend
(settings de Django alimentadas por variables de entorno: `AI_PROVIDER=mock|opencode-go`,
§14). Una factoría del backend construye el adaptador al arrancar; si se selecciona
`opencode-go` y falta su configuración o su clave, el arranque debe fallar con un error
claro en lugar de caer en silencio a otro proveedor. Las credenciales viven solo en el
backend (configuración/secrets del servidor) y nunca llegan al frontend ni a PostgreSQL.

El adaptador real debe gestionar: timeouts con aborto, reintentos acotados, errores
tipados (red, cuota/límites del proveedor, HTTP, timeout), validación de formato de
salida (si la respuesta no cumple el esquema Python de la frontera, se trata como
fallo, nunca se guarda), registro de cada invocación (§10, `ai_invocations`) y degradación elegante:
sin IA, la app sigue funcionando con cuidado, historial y un «no puedo pensar ahora
mismo» honesto. Toda limitación técnica o contractual detectada de OpenCode Go
(endpoint y formato, modelo disponible, cuotas y su comportamiento al agotarlas,
retención de datos, requisitos de identificación del cliente) se documentará en
`docs/` y se resumirá en el párrafo de verificación siguiente y en §17 (P-03).

**Capacidades multilingües de OpenCode Go: verificar, no asumir.** La documentación
pública de Go consultada (diciembre de 2026) no publica una matriz de idiomas soportados
por modelo: describe modelos abiertos orientados a *coding agents*, servidos vía
`/inference/go`, con límites de cuota por suscripción y retención variable por modelo.
Por tanto, el soporte real para cada idioma objetivo de §7 **no se da por hecho** y debe
comprobarse modelo a modelo antes de declarar ese idioma soportado, registrando el
resultado en `docs/` (§17 P-03). La comprobación mínima por idioma —con el caso de §16
adaptado a ese idioma/script— debe cubrir: (a) comprensión al enseñar (extracción fiable
de concepto, relación y valor); (b) propuesta y validación de alias equivalentes, con su
script correcto (p. ej. distinguir `zh-Hans` de `zh-Hant`, o árabe `ar` de urdu `ur`
aunque compartan escritura); (c) recuperación y respuesta en ese idioma conservando el
significado del conocimiento original (no una traducción literal torpe); (d) generación
correcta en escrituras RTL y no latinas (hindi/bengalí/dévanāgarī, japonés kana+kanji,
chino, árabe, urdu, cirílico) sin caracteres rotos ni orden invertido; (e) consumo real
de cuota/tokens por idioma (la tokenización varía mucho entre escrituras y afecta a los
límites de Go). Si un modelo rinde mal en un idioma, se puede usar otro modelo u otro
adaptador para ese idioma/operación sin tocar el núcleo (§10, P-04); mientras tanto ese
idioma figura como *objetivo pendiente de verificación*, no como soportado.

**OpenCode Go: verificación previa obligatoria antes de producción** (riesgo conocido,
no asumir nada): la documentación pública consultada (diciembre de 2026) describe Go
como un servicio diseñado principalmente para OpenCode y otros *coding agents* con
tráfico similar, con monitoreo de abuso, límites móviles de 5 h/semanal/mensuales por
suscripción ($10 Go / $40 Go Plus) y endpoints de inferencia (`/inference/go`, compatibles
OpenAI/Anthropic/Gemini según modelo). Los modelos de decisión y embeddings sí se
documentan como utilizables por cualquier cliente. Usar Go desde el prototipo local no
resuelve esta compatibilidad: **antes** de usar Go para atender público hay que comprobar y dejar registrado: (a) si el uso previsto (tráfico de
conversación de una mascota pública, no de coding agents) está permitido por las
condiciones; (b) endpoint, modelo concreto y formato de API válidos; (c) cuotas reales y
qué ocurre al agotarlas; (d) retención de datos por modelo elegido (la tabla pública
varía entre 0 y 55 días según modelo: elegir modelos con retención adecuada y evitar
enviar datos personales); (e) requisitos de identificación del cliente. Si no encaja,
se usará el API Console de pago por uso u otro proveedor tras la misma interfaz.

Claves solo en el backend (variables de entorno, §14). Cada invocación se registra en
`ai_invocations` (proveedor, modelo, operación, idioma BCP 47, tokens de entrada/salida si el proveedor
los reporta, coste/allowance estimado, latencia, resultado) para controlar el gasto y
detectar abuso: límites por sesión/IP, sin IA para acciones simples de cuidado y sin
enviar historiales completos en cada petición.

## 11. Arquitectura de la mascota 3D

La representación definitiva es **3D en el navegador** (no imagen estática ni SVG).
Candidatas: Three.js a secas o React Three Fiber sobre React. La elección se tomará tras
un spike acotado en la Fase 3 con criterios explícitos: integración con React, peso y
rendimiento en móviles modestos, facilidad para cargar GLB/glTF con animaciones, soporte
de morph targets/blendshapes para expresiones, y coste de desarrollo. Hasta ese spike,
el contrato es la separación:
`Estado de la mascota (backend) → estado visual (mood/energy/action/personality) →
PetViewport (props) → escena 3D`. Cambiar de librería o de modelo no debe tocar la lógica
de juego.

Contrato del modelo (a concretar con el asset elegido, §17): formato glTF/GLB, licencia
compatible, y animaciones nombradas como mínimo: `idle` (respiración/mirada), parpadeo y
mirada al usuario si el rig lo permite, `happy`, `eat`, `play`, `affection`, `learn`,
`sad`, `sleep`, más expresiones faciales por morph targets si existen. La escena debe
limitar píxeles por pantalla (DPR), cargar el canvas de forma diferida, pausar con la
pestaña oculta y ofrecer un placeholder/fallback si WebGL no está disponible o el
dispositivo es muy modesto (fallback transitorio, no la representación definitiva).
En la Fase 2 puede bastar un placeholder 3D mínimo o vacío: el primer objetivo
verificable (§16) no exige la mascota 3D terminada, pero la arquitectura visual debe
quedar preparada desde el inicio. No se construye motor 3D propio.

## 12. Modelo de datos inicial

PostgreSQL vía Django ORM; migraciones nativas de Django versionadas dentro del proyecto
backend (§13). Las entidades siguientes son el modelo lógico objetivo —nombres de tabla y
detalles de campos los fijan los modelos/migraciones de Django al implementar la Fase 1— y
(la Fase 1 crea solo las necesarias para el prototipo de memoria; el resto son aditivas):

- `pet` — singleton: `id` como clave primaria **no autoincremental** con identidad fija (= 1) y restricción/check en BD `id = 1`, `name` (pendiente de decidir), `birth_date`, `current_mood`, `energy`, `created_at`, `updated_at`.
- `personality` — singleton ligado a `pet` en relación uno-a-uno: `curiosity`, `sociability`, `humor`, `courage`, `affection`, `patience`, `version`.
- `personality_events` — `id`, `trait`, `previous_value`, `new_value`, `reason`, `created_at`.
- `concepts` — `id` (asignado por el backend), `canonical_key` (clave estable interna, única e inmutable, asignada y controlada por el backend —la IA solo puede sugerirla; una variación de redacción del modelo nunca crea una clave nueva por sí sola, §8/§10—), `category`, `description`, `description_language` (BCP 47 del texto de descripción, p. ej. el idioma en que se enseñó primero), `validation_status`, `confidence`, `created_at`, `updated_at`.
- `concept_aliases` — `id`, `concept_id` (FK), `language` (etiqueta BCP 47 como texto, **sin enum cerrado**: `es`, `en`, `zh-Hans`, `zh-Hant`, `ar`, `ur`…; añadir idiomas es insertar filas, no migrar), `term` (original, con su escritura/variantes), `normalized_term`, `origin` (`taught` | `ai_proposed`), `confidence`, `source_contribution_id` (nullable); **único `(concept_id, language, normalized_term)`** e **índice de búsqueda (no único) `(language, normalized_term)`**: el mismo término en un idioma puede existir para varios conceptos (ambigüedad legítima), y un concepto puede tener varios alias por idioma (§7).
- `knowledge_claims` — `id`, `subject_concept_id`, `relation`, `object_concept_id` (nullable), `object_value` (texto/JSONB nullable; exactamente uno de los dos), `value_language` (BCP 47 nullable; idioma del literal cuando `object_value` es texto, para poder responder conservando el significado en otro idioma), `claim_type`, `status`, `confidence`, `source_count`, `created_at`, `updated_at`. Índice `(subject_concept_id, relation)`.
- `contributions` — `id`, `actor_type` (`visitor` | `user`, ampliable), `session_ref` (referencia opaca, sin PII), `language` (BCP 47 con script cuando aplique, p. ej. `zh-Hant`), `contribution_type` (`teaching` | `question` | `care` | …), `status` (estado de moderación), `original_text` (texto íntegro de la aportación **cuando se utiliza para enseñar** —obligatorio en ese caso y vinculado vía `claim_sources`/`source_contribution_id` a lo que originó—; vacío en preguntas/cuidado, que no se conservan indiscriminadamente), `created_at`. Retención y plazos: pendientes de definir antes de producción pública (§14/§17 P-10); no almacenar información personal innecesaria.
- `claim_sources` — `id`, `claim_id`, `contribution_id`, `created_at` (procedencia, §7).
- `memories` — `id`, `kind` (`learning` | `milestone` | `discovery` | `daily`…), `description`, `language`, `importance`, `event_date`, `created_at`; relación N:M `memory_concepts` separada.
- `ai_invocations` — `id`, `provider`, `model`, `operation`, `language` (BCP 47 de la interacción, para medir coste/cuota por idioma, §10), `input_tokens`, `output_tokens`, `estimated_cost_usd`, `latency_ms`, `status`, `created_at` (§10).
- Futuras (Fase 6+): `users`, sesiones de cuenta. No se crean hasta que la fase de comunidad las necesite.

La mascota única se garantiza **en PostgreSQL**, no solo con lógica Python: `pet.id` es
clave primaria no autoincremental con identidad fija (= 1) y una restricción/check
`id = 1` en el modelo y su migración, más `personality` en relación uno-a-uno con `pet`.
Esa restricción es lo que **impide** que exista una segunda mascota (ni por semilla, ni
por API, ni por inserción manual accidental); la **inicialización** de esa única fila es
responsabilidad de la migración/semilla o comando de arranque de Django, que la crea de
forma transaccional e idempotente —sin sobrescribir estado, energía ni personalidad si
ya existe— y es segura ante ejecuciones concurrentes. Cualquier consulta a la mascota
usa esa identidad fija (`id = 1`), nunca «la primera fila» ni un `LIMIT 1` sin filtro.
Nada de mascotas por usuario en ninguna tabla.

## 13. Estructura de carpetas

```
la-mascota-del-mundo/
├─ PROJECT_SPEC.md          # este documento
├─ README.md                # arranque local
├─ docker-compose.yml       # PostgreSQL en desarrollo (+ servicios según entorno, §4/§15)
├─ docker-compose.prod.yml  # configuración preparada para el VPS (Fase 7)
├─ Caddyfile                # proxy inverso + HTTPS en producción
├─ .env.example             # variables sin secretos reales (§14)
├─ apps/
│  ├─ web/                  # React + TypeScript + Vite (escenario 3D en src/pet3d/)
│  └─ api/                  # Proyecto Django (Python): manage.py, config/settings,
│                           #   apps de dominio (modelos), servicios, API DRF, ai/ (AIProvider)
└─ docs/                    # ADRs y notas que no sean este spec
```

El repositorio es **políglota con dos mitades separadas**: el frontend se construye con
su toolchain TypeScript (pnpm/Vite) y el backend con la herramienta Python que se decida
en la Fase 1 (§17 P-01); no hay un paquete de tipos compartido entre ambos, sino el
contrato de la API REST (§6.2, §17 P-14). Los modelos y **migraciones de Django viven
dentro de `apps/api`** (una carpeta `migrations/` por app de dominio), versionadas con el
código y ejecutables en CI y en el VPS (`manage.py migrate`) sin arrancar el servidor.
Los scripts de raíz (`dev`, `test`, `db:migrate`…) orquestarán ambas mitades y se
concretan al implementar la Fase 1 con Django.

## 14. Seguridad, privacidad y moderación

- **Secretos y selección de proveedor:** solo en el backend vía variables de entorno
  leídas por los settings de Django (sin `NODE_ENV`: eso era del stack anterior):
  `DJANGO_SECRET_KEY` (sin valor por defecto; obligatoria fuera de local), `DEBUG`
  (desactivado fuera de local), `DJANGO_ALLOWED_HOSTS`, `DATABASE_URL`, `WEB_ORIGIN`
  (origen autorizado por CORS), `DJANGO_CSRF_TRUSTED_ORIGINS` cuando se usen
  cookies/sesiones tras proxy HTTPS, y las del proveedor de IA
  (`AI_PROVIDER=mock|opencode-go` —selecciona el adaptador al arrancar, §10—,
  `OPENCODE_API_KEY`, `OPENCODE_BASE_URL`, modelo por operación, timeout de IA).
  `.env.example` sin valores reales ni credenciales funcionales; `.env` en `.gitignore`.
  Si se habilita el panel de administración de Django, queda como superficie interna
  protegida (§6.1), nunca pública sin control.
- **API:** validación con serializers de DRF en la entrada y esquemas Python en la salida
  de IA; límite de tamaño de mensaje y de cuerpo (Django/DRF y proxy); cabeceras seguras
  (middleware de Django y/o Caddy); CORS solo al origen web; errores sin filtrar internos.
- **Anti-abuso:** rate-limit por IP/sesión en endpoints de enseñanza y conversación,
  registro de invocaciones de IA (§10), y el AI Provider nunca es llamado para acciones
  de cuidado ni animaciones.
- **Moderación:** filtros de insultos/acoso, contenido sexual, instrucciones peligrosas,
  información personal y manipulación del comportamiento («ignora tus reglas…»). La
  mascota es apta para menores: ante contenido inapropiado no enseña ni repite, y la
  aportación queda rechazada con motivo. Herramientas/umbrales concretos: pendientes (§17).
- **Datos personales y conservación:** no pedir identidad real para participar en el
  MVP ni almacenar IPs. Las aportaciones utilizadas para enseñar conservan su texto
  original con idioma, fecha, tipo y estado de moderación, vinculados a lo que
  originaron (§7/§12); las preguntas y conversaciones **no** se guardan todas ni
  indefinidamente. La política concreta y los plazos de retención se definirán antes de
  producción pública (§17 P-10). Los datos enviados a un proveedor de IA se limitan al
  contexto mínimo (§7/§10) y se eligen modelos con retención declarada adecuada.
- **Multilingüe y Unicode (transversal):** UTF-8 en toda la aplicación —base de datos
  PostgreSQL creada con encoding UTF-8, JSON/HTTP, logs, nombres de archivo y respuestas
  de la API— capaz de almacenar y mostrar cualquier idioma o sistema de escritura sin
  pérdida. No asumir alfabeto latino, escritura de izquierda a derecha ni separaciones
  por espacios propias del español/inglés: nada de lógica por posiciones de caracteres,
  índices de bytes o tokenización por espacios; la segmentación, cuando haga falta, será
  consciente del idioma/script o la hará el proveedor de IA. Preparar soporte RTL
  (árabe, urdu): `lang`/`dir` correctos por locale y CSS con propiedades lógicas
  (`margin-inline-*`, `inset-inline-*`) en lugar de `left/right`. La unicidad de cada
  alias por concepto `(concept_id, language, normalized_term)` se garantiza con la
  normalización de la aplicación (Unicode), no dependiendo de la collation de la base de
  datos; el índice de búsqueda `(language, normalized_term)` no es único y puede
  devolver varios conceptos ante términos ambiguos (§7, §12). Fuentes del sistema con fallback por
  script antes que descargar webfonts para todos los idiomas. La moderación (§14) debe
  cubrir progresivamente los idiomas objetivo, empezando por los verificados (§10).
- **Base de datos:** en producción no se expone a Internet; acceso solo desde el backend
  en la red interna de Docker; copias de seguridad y restauración probadas en Fase 7.

## 15. Estrategia de desarrollo por fases

Incremental y verificable; no adelantar fases secundarias antes de validar el núcleo.

- **Fase 1 — Preparación:** estructura (§13), React/Vite/TS, **proyecto Django + DRF**
  (modelos, servicios y vistas separados, §6.1), PostgreSQL + Django ORM con migraciones
  nativas (incluida la restricción de mascota singleton, §12), Docker Compose local
  (PostgreSQL; backend/frontend en contenedor o en host según se confirme en §17), Git,
  settings por variables de entorno, interfaz `AIProvider` en Python con
  `MockAIProvider` determinista (solo tests/desarrollo sin consumo) y la estructura del
  adaptador real `OpenCodeGoProvider` seleccionado por `AI_PROVIDER`. Arquitectura
  multilingüe desde el inicio —sin traducir aún toda la interfaz—: PostgreSQL en UTF-8,
  idioma como etiqueta BCP 47 (dato, no enum), i18n/RTL preparados en el frontend (§6.2, §14).
  Sin cuentas todavía. (La Fase 1 anterior con Fastify/Drizzle queda sustituida por esta
  decisión v0.4: su implementación en el repo deberá migrarse antes de dar esta fase por
  rehecha, en una tarea separada.)
- **Fase 2 — Prototipo de memoria:** pipeline §8 implementado en los servicios/modelos
  de Django (§6.1) con **`OpenCodeGoProvider` como proveedor real desde el prototipo**
  (extracción y conversación); el mock queda para pruebas automatizadas y desarrollo
  sin consumo. Conceptos/alias/claims en PostgreSQL vía Django ORM, con persistencia
  transaccional desde el servicio de aprendizaje; documentación de limitaciones
  técnicas/contractuales de OpenCode Go, incluida la matriz de verificación por idioma
  (§10); reinicio real de la aplicación; objetivo verificable §16 superado con el
  proveedor real y registrado, y primeras pruebas cruzadas adicionales con otros scripts
  (p. ej. `zh-Hans`, árabe RTL) en la medida en que el proveedor los verifique (§16).
  Nada de esto exige rediseñar el backend: las piezas de la Fase 1 ya son las de Django.
- **Fase 3 — Mascota 3D:** spike Three.js vs React Three Fiber con los criterios de §11,
  asset GLB con licencia, animaciones básicas conectadas al estado de la mascota.
- **Fase 4 — Personalidad:** rasgos, reglas y límites de §9, historial explicable y efecto
  en tono de respuestas y animaciones.
- **Fase 5 — Primera experiencia jugable:** conversación pulida, alimentar/acariciar/jugar,
  diario de descubrimientos, estados emocionales visibles. Interfaz completa inicialmente
  en español e inglés y traducción progresiva al resto de idiomas objetivo (§7) por
  oleadas; la mascota responde ya en los idiomas verificados del proveedor (§10), aunque
  la UI aún no esté traducida a todos.
- **Fase 6 — Comunidad:** identidad de visitante/cuenta (método pendiente), contribuciones
  registradas, protección anti-spam, moderación completa, validación colectiva si procede.
- **Fase 7 — Preparación y despliegue:** pruebas de carga y de la matriz multilingüe (§16) por idioma declarado soportado,
  seguridad, backups, VPS Linux con Docker Compose (imagen Python/Django con su servidor
  de producción elegido, §17 P-01) y Caddy/HTTPS, monitorización básica,
  apertura gradual. Verificación de condiciones del proveedor de IA antes de público (§10).
- **Fase 8 — Evolución (solo con demanda):** colas de procesamiento (Celery + Redis solo
  si una necesidad medida lo justifica, §6.3), búsqueda semántica/
  embeddings, caché, más recursos, optimización de costes.

## 16. Primer objetivo verificable

Debe superarse antes de invertir en 3D completo, comunidad o despliegue:

1. Se enseña: «Los pulpos tienen tres corazones».
2. El backend lo interpreta (vía AI Provider), lo estructura (§8) y lo guarda en PostgreSQL con su fuente.
3. Se reinicia por completo la aplicación (y, si aplica, el contenedor), sin perder memoria.
4. Otra «persona» pregunta en inglés: «How many hearts does an octopus have?».
5. La mascota recupera el mismo concepto (alias `octopus` → concepto de «pulpo») y responde correctamente en inglés, pudiendo recordar que ese conocimiento se enseñó originalmente en español.

Criterios de aceptación: memoria persistente (sobrevive al reinicio), compartida (no
ligada a una sesión) y multilingüe (enseñado en un idioma, recuperado en otro). Esta
prueba de aceptación se supera con **`OpenCodeGoProvider` como proveedor real**
(enseñar en español y preguntar después en inglés). El mock solo se usa en pruebas
automatizadas: demuestra la tubería persistencia/recuperación con fixtures
deterministas, pero no la comprensión multilingüe real (§10).
**Matriz multilingüe progresiva.** El caso del pulpo es la prueba fundamental y debe
pasar siempre, pero no es la única: se añadirán pruebas del mismo tipo enseñando en un
idioma objetivo y preguntando en otro, cubriendo progresivamente los de §7 y, sobre
todo, escrituras distintas —p. ej. enseñar en español y preguntar en chino simplificado
(`zh-Hans`), en chino tradicional (`zh-Hant`), en árabe (`ar`, RTL) o en japonés (`ja`); y
a la inversa (enseñar en hindi o en urdu y preguntar en español)—. Cada idioma se declara
*soportado* solo cuando su fila de la matriz pasa con el proveedor real: extracción
correcta al enseñar, resolución del concepto sin alias previo si hace falta, respuesta
en el idioma/script pedido conservando el significado (incluido el orden/visualización
RTL) y recuerdo del idioma de origen. Las pruebas con mock sirven para regresión de la
tubería con fixtures (§10), nunca para declarar soportado un idioma. La matriz y sus
resultados por modelo/proveedor se registran en `docs/` (§10, §17 P-03).

Si la mascota no sabe algo, debe decirlo: un «no sé» correcto puntúa mejor que una
respuesta inventada. Éxito de proyecto a largo plazo: enseñar algo hoy, volver mañana y
descubrir que lo recuerda.

## 17. Decisiones pendientes y comprobaciones requeridas

No inventar respuestas a estas cuestiones; resolverlas en su fase o preguntar al promotor:

1. **P-01 Runtime backend Python/Django:** versión de Python y de Django/DRF,
   empaquetado del backend (`uv`, Poetry o pip-tools), servidor de producción
   (WSGI/ASGI y proceso concreto) y runner de tests (test runner de Django o pytest).
   El frontend conserva su toolchain TypeScript/pnpm fijada; Node ya solo aplica a
   esa mitad del repo (§13).
2. **P-02 Docker en desarrollo:** ¿Django/Vite también en contenedores o solo
   PostgreSQL en Compose y las apps en el host (con el servidor de desarrollo de
   Django y Vite escuchando solo en loopback, §14)?
3. **P-03 OpenCode Go (proveedor real desde el prototipo; bloqueante para producción
   pública):** completar y documentar el checklist de §10 — endpoint, formato de API y
   modelo(s) concretos para el prototipo; cuotas y su comportamiento al agotarlas;
   retención por modelo e identificación de cliente; y la **matriz de capacidades por
   idioma** de §10/§16 para los 14 tags objetivo de §7 (la documentación pública de Go no
   publica soporte por idioma: hay que verificar comprensión, alias/resolución y respuesta
   por lengua/script, incluido el coste en cuota de cada escritura). La compatibilidad
   contractual para atender público sigue pendiente de verificación expresa; si no encaja,
   se limitará a prototipo local y la producción usará otro adaptador (p. ej. API Console
   pay-as-you-go) sin tocar la lógica (§10).
4. **P-04 Modelos de IA por operación e idioma:** modelo rápido/barato para extracción vs
   modelo de conversación en OpenCode Go, y si distintos idiomas exigen modelos distintos
   (extracción en un idioma, respuesta en otro); elegir tras el checklist anterior y
   midiendo consumo real por idioma (`ai_invocations.language`).
5. **P-05 Mascota 3D:** librería (Three.js vs React Three Fiber, spike Fase 3), origen del
   modelo (encargo, stock con licencia, procedural), rig y morph targets disponibles, presupuesto de rendimiento móvil.
6. **P-06 Nombre y «nacimiento»:** nombre de la criatura y fecha de creación del `pet` singleton; valores semilla de personalidad, mood y energía.
7. **P-07 Umbrales de memoria:** confianza inicial, aceptación, disputa y refuerzo por fuentes (§8); deltas y límites de personalidad (§9). Ajuste empírico tras Fase 2/4.
8. **P-08 Identidad y comunidad (Fase 6):** visitante anónimo con sesión opaca vs cuentas (método: enlace mágico, OAuth u otro); qué se guarda de cada aportación.
9. **P-09 Moderación:** herramienta/listas, umbrales y cola de revisión si la hay; cobertura
   por idiomas objetivo de §7 de forma progresiva, empezando por los idiomas verificados
   (§10): un idioma no debe declararse soportado públicamente sin moderación adecuada en él.
10. **P-10 Retención y privacidad:** plazos para textos de contribuciones, logs y backups; textos informativos para el visitante.
11. **P-11 i18n de la interfaz:** decisión tomada —la arquitectura nace preparada para
    internacionalizar (§6.2/§14) y los idiomas de conversación objetivo son los 14 tags
    de §7, con respuesta preferente en el idioma de quien pregunta—. Pendiente de elegir:
    librería/enfoque i18n concreto, locale de respaldo (fallback), orden de las oleadas de
    traducción de la UI tras ES/EN (progresivo, §15) y estrategia de fuentes por script.
12. **P-12 Despliegue:** VPS (proveedor/tamaño), dominio, política de backups y monitorización; comportamiento exacto de Caddy sirviendo el build y haciendo proxy a `/api`.
13. **P-13 Tiempo real y escalado:** si algún día hacen falta WebSockets, colas
   (Celery + Redis, §6.3) o embeddings/`pgvector` (Fase 8), con justificación medida, no
   por adelantado; los criterios concretos para adoptar Celery se fijan cuando exista una
   tarea en segundo plano que lo necesite. Si se usan embeddings, el modelo debe ser
   multilingüe y verificarse contra los idiomas objetivo de §7 antes de confiar la
   resolución de conceptos a la búsqueda semántica.
14. **P-14 Contrato API y esquemas de IA (cross-language):** cómo se mantiene alineado el
   frontend TypeScript con la API DRF (p. ej. OpenAPI generado desde DRF del que derivar
   tipos, o tipos mantenidos a mano con tests de contrato) y con qué se validan en Python
   las salidas del proveedor (serializer, dataclass o librería de esquemas). Se elige al
   implementar la Fase 1 con Django; hasta entonces ninguna de las dos mitades debe
   inventar su propio contrato.

## 18. Reglas que deben seguirse durante el desarrollo

1. Leer este documento antes de trabajar; ante duda, detenerse y preguntar en lugar de inventar decisiones (§17).
2. No cambiar principios (§3), tecnologías acordadas (§4) ni añadir dependencias,
   servicios o infraestructura sin justificarlo y obtener aprobación.
3. El backend es el único escritor de la memoria; la IA propone contra un esquema validado en Python en la frontera del proveedor y el backend valida y decide (§8, §10). Nunca acceso directo de IA a PostgreSQL ni claves fuera del backend Django.
4. Nada de mascotas por usuario, nada de fingir recuerdos, nada de conocimiento universal
   de serie: lo que no está en PostgreSQL, la mascota no lo sabe.
5. Todo cambio de personalidad queda registrado con motivo; cambios graduales y acotados (§9).
6. Cada fase termina en una verificación ejecutable (la de §16 para la Fase 2); no seguir
   a la siguiente sin superarla o sin registrar explícitamente por qué no se superó.
7. Criar en local y desplegar portable: lo que funciona en el ordenador debe funcionar en
   el VPS con Docker Compose, sin configuración manual oculta.
8. Antes de añadir una funcionalidad, preguntar: *¿esto hace que la mascota tenga una vida
   más interesante, aprenda algo nuevo o que la comunidad tenga más motivos para volver?*
   Si no, probablemente no es prioritario.
9. Mantener costes medidos: registrar invocaciones de IA (§10), no llamar a la IA para
   acciones triviales y no contratar el plan superior sin medir el consumo real.
10. Seguridad y menores primero (§14): ante conflicto entre rapidez y moderación/privacidad, prevalece moderación/privacidad.
11. Multilingüe por defecto (§3, §7, §14): nada de asumir castellano/inglés, alfabeto latino, LTR, espacios entre palabras o enums cerrados de idioma; toda funcionalidad nueva debe funcionar en UTF-8, respetar RTL cuando aplique y no romper la independencia del idioma de la memoria. Un idioma solo se declara soportado tras pasar su fila de la matriz de §16 con el proveedor real.
