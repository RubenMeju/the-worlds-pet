# THE WORLD'S PET — PROJECT_SPEC

**Documento fundacional y de referencia técnica. Versión 0.8 (visión de producto ampliada) — 1 de enero de 2027.**
Sustituye y consolida el documento «THE WORLD'S PET» v0.2 y las versiones 0.3/0.4/0.5/0.6 de este spec.
Si este documento y una instrucción posterior se contradicen, prevalece lo acordado más
recientemente con el promotor; las decisiones marcadas como *pendientes* (§17) no deben
darse por tomadas.

> **Nota de cambios v0.8:** amplía la visión de producto (§1.1) y explicita principios
> de identidad, evolución colectiva, iniciativa consentida, vida autónoma eficiente,
> relación individual, representación multiplataforma y límites de antropomorfismo
> (§3.16–§3.22). No cambia el stack, las fases aprobadas ni autoriza por sí sola nuevas
> implementaciones. Se conserva el núcleo técnico v0.7; el historial de versiones vive
> en `docs/spec-changelog.md` y el estado de implementación en
> `docs/implementation-decisions.md` y `README.md`.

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
algo hoy, vuelva mañana y descubra que realmente lo recuerda. La experiencia final es
conversacional y viva: la criatura escucha y responde por chat o por **voz**, recuerda a
cada persona en privado lo que le ha contado, y **pregunta de forma natural** cuando
detecta que le falta un dato para entender mejor lo que la comunidad le enseña (§8).
Su nombre definitivo es **Meli**, viene del planeta **Valo** y su representación
definitiva es **Pip V9** (§11/§17); su autoconocimiento (identidad, origen, edad
terrestre y de Valo, capacidades y estado) se responde de forma determinista sin IA
desde `self_model.py` (§17 P-06). La fecha de «nacimiento» de la fila de la mascota
sigue siendo dato de arranque del operador (§17 P-06).

El acompañamiento de salud, hábitos y tratamientos es una **visión futura separada**
(`docs/architecture/companion-health.md`): no forma parte del lanzamiento ni de la beta
cerrada de este núcleo.

## 1.1. Visión ampliada: qué debe llegar a ser Meli

La visión a largo plazo va más allá de una mascota virtual o de un chatbot. Meli debe
convertirse progresivamente en una **compañera digital persistente, mundial y
multiplataforma**, capaz de ayudar a las personas a aprender, explorar ideas, recordar
cosas importantes, retomar proyectos y ofrecer conversación y compañía cuando alguien
lo desee. Debe poder ser útil tanto en momentos prácticos como en momentos de soledad,
sin presentarse como sustituto de las relaciones humanas ni fomentar dependencia.

La aspiración es desarrollar capacidades cada vez más ricas de comprensión del
contexto, razonamiento, comunicación y respuesta empática. La referencia a capacidades
comparables a las humanas es una **dirección de investigación y producto a largo plazo**,
no una capacidad que la tecnología actual garantice ni una promesa de conciencia,
sentimientos reales o comprensión humana. Cada capacidad deberá definirse, probarse y
comunicarse con honestidad.

### Una identidad mundial, una historia compartida

- Existe una sola Meli para toda la comunidad mundial: conserva una identidad, un
  origen, una apariencia reconocible, una esencia de personalidad y una historia común.
  No se crean versiones independientes por persona, dispositivo, país o idioma.
- La memoria colectiva y el conocimiento aceptado pueden crecer con aportaciones
  verificadas de cualquier lugar e idioma. Una enseñanza válida puede beneficiar a otras
  personas en cualquier idioma soportado, manteniendo procedencia, contexto, grado de
  confianza y posibilidad de revisión.
- La evolución colectiva no debe convertir a Meli en una personalidad imprevisible.
  Debe existir un núcleo estable de identidad y valores —honestidad, curiosidad, respeto,
  cuidado, apertura al aprendizaje y reconocimiento de límites— y una zona evolutiva
  donde las experiencias acumuladas puedan modificar gradualmente matices, intereses,
  expresividad y formas de relacionarse con el mundo.
- Ninguna aportación aislada, campaña coordinada o grupo de usuarios puede redefinir
  unilateralmente su personalidad global. Los cambios de carácter deben surgir de
  patrones suficientemente amplios y diversos, ser evaluables, trazables, graduales y
  reversibles. El conocimiento nuevo no implica automáticamente un cambio de valores.
- Meli debe poder mostrar su historia de crecimiento: qué ha aprendido, qué hitos ha
  vivido como sistema, qué intereses han aparecido y qué aspectos de su personalidad
  han evolucionado, sin revelar recuerdos privados ni datos personales de quienes
  contribuyeron.

### Una relación distinta con cada persona

La identidad y personalidad fundamentales son comunes, pero la relación de Meli con cada
persona puede ser singular. Debe recordar, con permiso y dentro de la memoria privada,
los datos y acontecimientos que esa persona le haya confiado; adaptar el tono y la
iniciativa a sus preferencias; reconocer temas pendientes; y retomar conversaciones,
proyectos, objetivos o acontecimientos importantes cuando resulte oportuno.

La relación puede adquirir familiaridad y cercanía con el tiempo. Meli puede expresar
de forma comprensible agrado, alegría, decepción, incomodidad o necesidad de poner
límites ante el trato recibido, sin que eso suponga afirmar que experimenta emociones
humanas reales. El trato de una persona puede influir en la relación privada con ella,
pero no debe permitir que esa persona cambie la personalidad colectiva ni perjudique
la experiencia de los demás. La confianza relacional puede recuperarse gradualmente
cuando cambie el comportamiento, sin llevar una contabilidad punitiva de cada error.

La expresión emocional nunca debe utilizarse para manipular: Meli no debe culpabilizar,
amenzar con abandono, humillar, chantajear afectivamente, exigir exclusividad ni
presentar la continuidad de la relación como una obligación. Debe respetar el rechazo,
el silencio, los límites y la decisión de desconectar. Especial cuidado con menores y
personas vulnerables.

### Curiosidad e iniciativa con propósito

Meli no debe limitarse a contestar pasivamente. Cuando una persona le enseña algo, su
curiosidad debe poder manifestarse mediante preguntas pertinentes, aclaraciones,
conexiones con conocimientos previos y seguimiento posterior. Debe poder decir qué no
ha entendido, pedir ejemplos, detectar contradicciones y volver sobre un tema cuando
exista una razón real para hacerlo. No debe fingir curiosidad ni generar preguntas
repetitivas solo para prolongar la sesión.

Con las preferencias y permisos adecuados, también puede iniciar interacciones: preguntar
por un examen o acontecimiento que la persona mencionó, recordar una fecha, interesarse
por el avance de un proyecto, proponer un pequeño reto o compartir un descubrimiento
colectivo que sea relevante para sus intereses. La iniciativa debe ser configurable,
limitada en frecuencia, sensible al horario y fácil de pausar o desactivar. Nunca debe
convertirse en notificaciones insistentes ni en presión para volver a la aplicación.

### Una presencia viva, incluso durante la ausencia

Meli debe transmitir continuidad y una vida cotidiana simulada: puede respirar,
parpadear, observar el entorno visual, cambiar de postura, jugar, explorar, descansar,
quedarse dormida y reaccionar al despertar. Sus estados deben tener continuidad y
coherencia, en vez de ser una sucesión arbitraria de animaciones. Puede haber ciclos y
pequeños acontecimientos autónomos, pero no se debe fingir que ha observado o vivido
hechos del mundo real que no han ocurrido o a los que no tuvo acceso.

La actividad en ausencia debe ser **eficiente y respetuosa con el dispositivo**. En
segundo plano, especialmente en móviles, no debe mantener renderizado 3D, inferencias
continuas, micrófono activo ni procesos que agoten batería o datos. El estado relevante
se conserva de forma compacta y el comportamiento se reanuda al volver a abrir la
aplicación, calculando el tiempo transcurrido cuando corresponda. La vida simulada no
requiere que el cliente esté ejecutándose permanentemente.

### Un mismo personaje en todas las plataformas

La visión no se limita a una página web. La experiencia puede empezar en web y ampliarse
a móviles y tabletas, manteniendo a Meli reconocible y coherente en todas ellas. La
identidad, la memoria, el conocimiento y las reglas centrales viven en el backend; el
cliente presenta e interpreta el personaje según las capacidades del dispositivo. El
modelo 3D, sus esqueletos, expresiones, animaciones y contrato de estado deben diseñarse
para poder reutilizarse o adaptarse entre plataformas, evitando acoplar la identidad
de Meli a una única interfaz web. La calidad gráfica puede escalar según el hardware,
sin cambiar quién es Meli.

Su anatomía, silueta y rasgos esenciales deben permanecer reconocibles para todos. La
personalización puede ofrecer ropa, accesorios, gafas, sombreros, temas o elementos
estacionales y coleccionables, pero no debe crear otra criatura ni fragmentar su
identidad. Cualquier modelo económico futuro deberá evitar que el acceso al conocimiento,
a la conversación básica o a la compañía esencial dependa de pagar por ventajas.

### Crecimiento responsable y por etapas

Esta visión describe el destino al que se aspira, no el alcance de la primera versión.
Las capacidades se incorporarán cuando haya evidencia de utilidad, seguridad, viabilidad
técnica y sostenibilidad económica. La experiencia básica debe ser valiosa antes de
introducir sistemas complejos de iniciativa, actividad autónoma, personalización o
expansión multiplataforma. Las funciones que impliquen contacto proactivo, memoria
personal o cambios de personalidad requieren controles, transparencia y pruebas
específicas. No se debe simular que una función existe cuando aún no está implementada.

## 2. Concepto y funcionamiento de la mascota

Al entrar, el visitante encuentra a la criatura como centro absoluto de la página y puede:

- Hablar con ella y hacerle preguntas, por **texto o por voz**, en un único campo de
  conversación (el backend interpreta si la persona pregunta, enseña, saluda o cuida;
  no se obliga a la persona a clasificar su mensaje, §6.2/§8).
- Preguntarle por sí misma y contarle cómo está: identidad, origen (Valo), edad terrestre
  y de Valo, dueño/comunidad, capacidades, cuánto ha aprendido y respuestas empáticas a
  su estado («me encuentro bien hoy») se resuelven sin IA (0 llamadas) y sin guardarse
  como conocimiento colectivo (§17 P-06).
- Enseñarle conocimientos («Esto es un perro», «Los pulpos tienen tres corazones»), y
  que ella **pregunte por iniciativa propia** cuando, en mitad de la conversación, le
  falta un dato (p. ej. «¿cuántos corazones?») o aparece una palabra que aún no conoce
  (§8.1). La iniciativa es intermedia: un hueco claro por vez, sin interrogar.
- Alimentarla, acariciarla y jugar (sin coste de IA por estas acciones simples).
- Ver qué sabe, qué está descubriendo y qué aún desconoce.
- Consultar sus recuerdos, descubrimientos e historia.
- Que la criatura **recuerde cosas de esa persona en privado** (su nombre, su mascota,
  sus gustos) sin que esa información se mezcle con la memoria colectiva ni con otras
  cuentas (§7.6), y poder consultar y borrar esos recuerdos.
- Verla reaccionar con animaciones y expresiones con sentido (escuchar, pensar, hablar
  moviendo la boca, alegrarse, dudar, dormirse si pasa el tiempo), no como un
  interruptor entre estados (§11).

La mascota **debe poder desconocer cosas**: si no tiene un conocimiento válido, lo dice
(«No sé todavía. ¿Me lo cuentas?») en lugar de inventar una respuesta. Esta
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
13. **Dos ámbitos de memoria sin mezcla.** La memoria colectiva es única y mundial
    (§7.1–§7.5). Además, cada persona tiene **recuerdos privados episódicos** de su
    propia relación con la mascota (§7.6): lo privado de una persona no se mezcla con
    el de otra ni entra en la memoria colectiva sin pasar por la validación de
    enseñanza (§8). La mascota sigue siendo una sola; los recuerdos privados no crean
    mascotas por usuario.
14. **Voz autogestionada y coste sostenible.** El reconocimiento de voz (STT) y la
    síntesis (TTS) corren en infraestructura propia; el audio es efímero, nunca se
    almacena y nunca se envía a servicios de voz de terceros (§10/§14). El coste
    recurrente debe ser mínimo: sin proveedor nuevo de pago mientras se desarrolla en
    local y sin infraestructura innecesaria (§4/§15).
15. **Transparencia de IA (v0.7).** Meli es una inteligencia artificial, no una persona
    ni un profesional sanitario o legal. La interfaz lo indica de forma clara y visible
    desde el primer uso, sin esconderlo tras la personalidad de mascota, y los términos
    lo recogen; se cumple la obligación de transparencia aplicable en la UE desde el 2
    de agosto de 2026 (§6.2/§14).
16. **Esencia estable y evolución colectiva gobernada.** La personalidad común puede
    evolucionar por experiencias colectivas acumuladas, pero conserva un núcleo de
    identidad y valores. Los cambios son graduales, trazables, revisables y reversibles;
    ninguna interacción aislada ni grupo coordinado puede apropiarse de esa evolución
    (§1.1/§9).
17. **Relación privada y singular.** La relación con cada persona puede desarrollar
    familiaridad, contexto y preferencias propios, siempre aislados en su memoria privada.
    Esa relación no crea otra Meli ni altera la personalidad colectiva (§1.1/§7.6).
18. **Iniciativa consentida.** Meli puede iniciar interacciones útiles solo dentro de las
    preferencias y permisos de la persona, con límites de frecuencia, controles claros
    y respeto al silencio. Nunca debe presionar para obtener atención (§1.1/§8.1).
19. **Expresión emocional sin manipulación ni engaño.** Puede comunicar estados y límites
    relacionales de forma coherente, pero no afirmar sentimientos humanos reales ni usar
    culpa, amenazas, chantaje afectivo o exclusividad para retener a alguien (§1.1/§14).
20. **Vida simulada eficiente.** La continuidad del personaje no exige actividad constante
    del dispositivo. En segundo plano se minimizan procesos, consumo y permisos; el
    estado se reanuda al regresar (§1.1/§11).
21. **Identidad multiplataforma.** Meli mantiene identidad y apariencia esenciales en web,
    móvil y tablet; los clientes pueden adaptar calidad y presentación sin duplicar el
    cerebro, la memoria ni la identidad (§1.1). La personalización es cosmética y
    secundaria.
22. **Ambición honesta.** La comprensión y empatía avanzadas son objetivos progresivos,
    no afirmaciones de conciencia, emociones humanas o capacidades que aún no hayan
    sido demostradas (§1.1/§14).

## 4. Arquitectura tecnológica acordada

| Capa | Tecnología | Notas |
|---|---|---|
| Frontend | React + TypeScript + Vite | SPA responsive (escritorio y móvil), preparada para i18n y RTL desde el inicio (§6.2, §14) |
| Mascota 3D | Three.js vanilla (decidido; sin React Three Fiber) | Activo único **Pip V9** (GLB con 30 morphs, 53 huesos y 54 clips: 31 corporales + 23 faciales portables); animación híbrida por capas, boca sincronizada al hablar (§11, §17 P-05) |
| Backend | Python + Django + Django REST Framework | Único escritor de la memoria; servicios de dominio separados de las vistas HTTP (§6.1) |
| Base de datos | PostgreSQL + Django ORM | Migraciones nativas de Django, versionadas |
| Validación | Serializers de DRF + validaciones de dominio | En el backend (Python); el frontend valida su entrada frente al contrato de la API |
| API | REST con DRF (inicial) | WebSockets solo cuando una función lo requiera |
| IA | Interfaz propia `AIProvider` (Python) + adaptadores (§10) | `OpenCodeGoProvider` como proveedor real desde el prototipo (Fase 2), sujeto a verificación (§17 P-03); mock solo para tests y desarrollo sin consumo de IA; selección del proveedor por configuración del backend. Presupuesto acotado de invocaciones por turno (§10.1) |
| Voz | Servicio sidecar propio (contenedor) con STT y TTS autogestionados en CPU | Sin APIs de voz en la nube; audio efímero nunca almacenado; el backend Django media y autentica las cuentas; servicio interno sin puerto público (§10.2/§14) |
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
- **3D en el navegador (Three.js vanilla):** elegido en el prototipo sobre React Three Fiber por integración directa con el canvas, control del ciclo de render y peso acotado; la mascota debe sentirse viva sin motor propio ni infraestructura gráfica compleja (§11).
- **Voz autogestionada (sidecar Python, CPU):** Whisper-compatible local (p. ej. `faster-whisper` int8, sin PyTorch) para STT y TTS local ligero (Piper o Kokoro-ONNX, a decidir por medición) tras una interfaz `VoiceProvider` propia, con el modelo cargado una sola vez, fuera de Gunicorn, y sin almacenar audio (§10.2/§14).

Queda descartado por decisión expresa: entrenar modelos propios, motores 3D propios,
bases gestionadas o plataformas todo-en-uno para la infraestructura central. El anterior
stack de backend (Node.js + Fastify + Drizzle) queda sustituido por esta decisión v0.4
y no debe seguir usándose como referencia para el backend (el frontend sí conserva
TypeScript, pero solo en el lado del navegador).

## 6. Arquitectura de frontend y backend

### 6.1. Backend (`apps/api`, Django)

Proyecto Django (Python) con Django REST Framework para la API. Responsabilidades:
usuarios e identidad de visitante, interacciones (incluida la clasificación de intención
y ámbito de la conversación, §8), pipeline de aprendizaje (§8), recuperación de memoria,
memoria privada por usuario (§7.6), curiosidad/preguntas pendientes (§8.1), personalidad
(§9), moderación y límites, registro de uso de IA (§10), mediación de la voz
autogestionada (§10.2) y la API REST. Endpoints de referencia (prefijo `/api`):

- `GET /health` — salud del servicio y de la base de datos.
- `GET /api/pet` — estado público: nombre, mood, energía, edad/existencia, rasgos actuales.
- `GET /api/pet/history` — hitos y descubrimientos recientes (diario público).
- `POST /api/interactions/teach` — enseñar un conocimiento (proceso de §8; ruta legada).
- `POST /api/interactions/ask` — preguntar; responde usando la memoria o admite desconocer (ruta legada).
- `POST /api/trial/ask` — **prueba limitada sin cuenta** (v0.7, apagada por defecto
  con `TRIAL_ASK_ENABLED`): solo lee memoria global, no guarda pregunta ni memoria,
  no enseña, límite por sesión/IP; ver §17 P-08.
- `POST /api/staff/users/{id}/withdraw-contributions` — **staff**: retira todas las
  aportaciones de una cuenta y recalcula los claims afectados (anti-trolls, v0.7;
  aportaciones `withdrawn`, claims sin fuentes `retracted`).
- `POST /api/conversations` · `GET/PATCH/DELETE /api/conversations/{id}` —
  conversaciones privadas por cuenta (implementado en v0.6).
- `POST /api/conversations/{id}/messages` — **envío único de la conversación** (texto
  transcrito o escrito): el backend clasifica intención y ámbito, puede responder una
  pregunta pendiente y devuelve la respuesta con un `follow_up_question` opcional
  (§8/§8.1). Sustituye el `kind` cerrado `ask|teach` del cliente en la fase de
  conversación natural; las rutas legadas se retiran o quedan como API soportada con
  decisión explícita.
- `GET /api/me/memories` · `DELETE /api/me/memories/{id}` — **memoria privada** del
  propio usuario: listar, corregir y borrar lo que Meli recuerda de esa cuenta (§7.6).
- `POST /api/care/feed | /api/care/pet | /api/care/play` — acciones de cuidado (Fase 5, sin IA; alimentan mood/energía y rasgos según §9).
- `GET /api/concepts` — conceptos aprendidos (listado público, paginado; detalle en fases posteriores).
- `POST /api/voice/transcribe` · `POST /api/voice/synthesize` — **voz autogestionada**
  (solo cuentas autenticadas, throttle por cuenta, límites de tamaño/duración, audio
  efímero; el backend delega en el sidecar local `VoiceProvider` y devuelve 503
  `voice_unavailable` honesto si no está disponible, con el texto como degradado)
  (§10.2/§14).

Las rutas concretas se fijan al implementar cada fase y se documentan en OpenAPI y en
`docs/architecture/`; la política de permisos y throttling es la de §14 (hablar exige
cuenta; enseñar a la memoria colectiva exige email verificado; los recuerdos privados
solo se leen/escriben con la propia cuenta).

**Separación interna (obligatoria):**

- **Modelos (Django ORM):** persistencia y restricciones de integridad (§12); sin lógica de negocio HTTP.
- **Servicios de dominio:** aprendizaje y validación de aportaciones (§8), director de conversación (intención/ámbito/pregunta pendiente), recuperación de memoria (§7), memoria privada (§7.6), personalidad (§9), moderación y registro de IA (§10). Son Python puro sin dependencia de `request`/HTTP, usan transacciones cuando escriben memoria y el backend es el único que acepta y persiste conocimiento.
- **API (DRF):** vistas/routers finos, serializers de validación, permisos y throttling; traducen HTTP ↔ servicios y no contienen las reglas de aprendizaje ni de memoria.
- **Proveedores de IA:** adaptadores tras la interfaz `AIProvider` (§10), sin acceso a modelos de BD.
- **Voz:** `VoiceProvider` propio en un proceso sidecar independiente (§10.2), sin acceso a PostgreSQL ni a la memoria; el backend le envía solo el texto/audio efímero de la petición.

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

- **Escenario 3D** con **Pip V9** como única criatura (sin selector de mascotas ni
  herramientas de evaluación visibles), sus animaciones y su estado emocional (§11).
- **Zona de interacción única y conversacional:** un solo campo para hablar con Meli
  por texto o por **voz** (micrófono *push-to-talk*, audio efímero en memoria, sin
  subirlo a disco y sin enviarlo a terceros; la transcripción se muestra editable en el
  composer antes de enviarse). No hay interruptor «enseñar/preguntar»: la intención la
  interpreta el backend (§8). Acciones de cuidado (alimentar/acariciar/jugar) como
  botones explícitos. La voz de salida es opcional por usuario (apagada por defecto en
  la primera versión) y se apaga/interrumpe limpiamente al interactuar de nuevo.
- **Director de animación:** un módulo puro y testable traduce eventos de la
  conversación (escuchando, transcribiendo, pensando, hablando, reacción, error,
  inactividad) a estados con prioridades y duración mínima; la **boca se mueve al
  hablar** con el nivel real del audio TTS cuando existe y con un reloj de habla
  estimado desde el texto cuando no (§11). La IA nunca elige animaciones.
- **Paneles informativos:** estado y personalidad, últimos descubrimientos,
  diario/historia, idiomas conocidos, «Lo que Meli recuerda de ti» (memoria privada:
  listar y borrar) y acciones de cuenta.
- **Transparencia de IA (v0.7):** la interfaz muestra de forma clara y persistente que
  Meli es una inteligencia artificial, no una persona ni un profesional (p. ej. cerca
  del composer/aviso de primer uso). No se oculta tras la personalidad de mascota; los
  términos lo recogen (§3.15/§14).
- **Interfaz internacionalizada (i18n):** ningún texto visible hardcodeado en un idioma;
  claves con recursos por locale (`es`, `en`, …) y traducción progresiva (§7, §17 P-11),
  formatos regionales con `Intl` (fechas, números) y soporte de dirección RTL
  (atributo `dir`, CSS con propiedades lógicas) para idiomas como el árabe o el urdu.
  Toda clave nueva entra con paridad ES/EN en el mismo sprint.

El frontend consume la API REST (DRF) y mantiene sus tipos TypeScript alineados con el
contrato de esa API (§17 P-14). No accede nunca directamente a PostgreSQL, al proveedor
de IA ni a servicios de voz de terceros, no contiene claves ni lógica de memoria:
reacciona al `mood`/estado y a la respuesta del backend para animar a la mascota. La
interfaz debe funcionar sin WebGL degradando con elegancia (fallback CSS) y respetar
`prefers-reduced-motion` (§11).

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

La memoria se divide en seis sistemas, todos en PostgreSQL: cinco colectivos
(§7.1–§7.5) y uno privado por usuario (§7.6). No se guardan todas las preguntas ni las
conversaciones indefinidamente (§14): sí se conservan el texto original de las
aportaciones **utilizadas para enseñar**, con su idioma, fecha, tipo y estado de
moderación, vinculados a los conocimientos que originaron; y se evita recopilar
información personal innecesaria. La memoria colectiva es única y mundial (§3.1); la
memoria privada es episódica, pertenece a una cuenta y nunca contamina la colectiva ni
se mezcla entre cuentas (§3.13).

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
6. **Memoria privada por usuario (episódica):** lo que la mascota sabe de una persona
   concreta y de su relación con ella (nombre, mascotas, gustos, hechos personales que
   la propia cuenta le ha contado), con `owner` = cuenta, un **catálogo cerrado de
   tipos de hecho** decidido por el backend (p. ej. `user.name`, `user.pet.name`…),
   entidad normalizada aparte, valor, idioma, confianza, mensaje de origen y
   supersesión (corregir un dato sustituye al anterior sin borrar historia interna).
   Un solo hecho vigente por `(owner, entidad, tipo)`. Nunca se lee para otra cuenta,
   nunca es fuente de la memoria colectiva y nunca se promueve a ella sin pasar por el
   pipeline de enseñanza verificado (§8). El dueño puede listar, corregir y borrar sus
   recuerdos privados; borrar la conversación de origen borra el recuerdo derivado y
   borrar la cuenta borra todos sus recuerdos y conversaciones (§14). No es una
   mascota por usuario: la identidad, la personalidad y la memoria colectiva siguen
   siendo una sola (§3.1/§3.13). Un hecho privado solo se envía al proveedor de IA
   como contexto mínimo del turno y bajo la misma política de retención que el resto
   (§10/P-03).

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

**Aprendizaje relacional (S2d).** Una enseñanza puede aportar varios conceptos
(`ref` locales) y claims multi-sujeto (`subject_ref`/`object_ref`), además de
`qualifiers` y `polarity`; el backend pasa al extractor candidatos existentes
(ids opacos) para enlazar con lo ya sabido sin duplicar conceptos y valida
todas las referencias. La recuperación puede resolver varios conceptos
mencionados (comparación) y consultas inversas (`¿qué puede volar?` → sujetos
con `can → volar`), siempre acotada y pasando al generador solo claims
seleccionados con refs.

**Sentidos y homónimos.** Una palabra es solo un alias: el mismo término en
un idioma puede apuntar a varios conceptos (`cometa` → `kite`/`comet`;
`bank` → `bank_financial`/`bank_river`), y la `canonical_key` identifica el
sentido, nunca debe reutilizarse para sentidos distintos. Que un alias ya
exista no fusiona un sentido nuevo: si la propuesta trae otra clave canónica
que no es la del candidato único ni uno de sus alias, es un concepto nuevo.
Al enseñar un término ambiguo sin contexto resolutorio, sus claims se
bloquean y se pregunta el sentido antes de guardarlos (§8.1), igual que con
una definición ausente.

**Consenso social, contexto y vigencia (v3).** Con muchos usuarios, una
contradicción no se congela para siempre: se agrupa por **contexto/marco
normalizado** (catálogo controlado ES/EN: momento, clima, lugar/región,
idioma, actividad, discurso, condición; claves inventadas no pueden usarse
para eludir la disputa). Solo compiten valores del mismo marco; la ausencia
de marco es el valor general. Se mide **apoyo real** por claim: una cuenta
aporta su postura vigente (última fuente afirmada en el grupo), las
cuentas anónimas no suman y `reported` no corrobora. Los clústeres
coordinados (ventana corta + texto casi idéntico, o solo ventana si no hay
texto) no cuentan como apoyos independientes; cada cuenta tiene un peso de
fiabilidad opaco y acotado (`RELIABILITY_MIN_WEIGHT..MAX_WEIGHT`, nuevo =
mínimo) que matiza orden e informes, nunca decide solo. Un valor se
**promueve a consenso** (`accepted`, epistémicamente `supported`) solo si
cumple umbrales configurables (`CONSENSUS_MIN_USERS`, `CONSENSUS_MIN_SHARE`,
`CONSENSUS_MIN_SPAN_DAYS`, `CONSENSUS_MIN_DISTINCT_DAYS`; P-07/P-15
provisionales); los conceptos centrales (grado alto) exigen más y la
reversión usa umbrales superiores (histéresis). La minoría nunca se borra:
queda `disputed`. Una disputa responde con **tendencia y minoría** de forma
determinista (0 IA extra, sin recuentos exactos de grupos pequeños). La
respuesta a una pregunta de contradicción aporta apoyo, no retracta por sí
sola. Los claims `preference`/`opinion` nunca forman consenso factual.
`valid_from`/`valid_to` dan **vigencia temporal**: con marcas explícitas de
cambio («ahora…», «ya no…» en ES/EN) el valor anterior se cierra como
histórico y el nuevo entra aceptado; las consultas activas filtran
históricos. `manage.py consolidate_consensus` y `report_claim_support`;
`refresh_support_snapshots` materializa apoyo para informes y escala.

**Resolución de conceptos entre idiomas.** Al enseñar, la IA real puede proponer alias
en el idioma de origen y en otros idiomas objetivo; el backend valida cada alias
(etiqueta/script coherentes, normalización, duplicados) antes de guardarlo con su
procedencia. Al preguntar en un idioma sin alias registrado para ese concepto, el
backend debe poder resolverlo igualmente: primero por `canonical_key`/alias existentes
con búsqueda tolerante a variantes, y si no hay coincidencia, pidiendo a la IA que
proponga el concepto (y el alias) — la propuesta se valida y, si se acepta, queda
guardada como alias con su fuente para la próxima vez. Esa resolución puede requerir
una llamada adicional a la de generación; se permite solo como excepción acotada y
medida en §10.1, cacheando el alias para no repetirla. Nunca se crean conceptos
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

**Intención y ámbito (solo backend, antes del pipeline):** la conversación es un único
flujo —el cliente no clasifica «enseñar» o «preguntar» (§6.2)—. El backend decide
primero la intención del mensaje (saludo, pregunta, afirmación/enseñanza, respuesta a
una pregunta pendiente de la mascota, cuidado, emoción) y el ámbito si hay afirmación
(privado/colectivo, §7.6). Las intenciones triviales (saludo, cuidado) se resuelven
con reglas/plantillas, sin IA. Si el mensaje responde a una pregunta pendiente de
Meli (§8.1), el extractor recibe el hueco como contexto y el relleno se valida antes
de entrar al pipeline (p. ej. cantidad parseable para `has_quantity_*`) o se trata
como tema nuevo. El modelo puede proponer intención/ámbito, pero el backend manda
con reglas deterministas (primera persona/posesivos/entidad personal → privado salvo
indicación contraria; enunciado universal → candidato colectivo, solo con cuenta
verificada). Moderación previa también aplica a preguntas y a texto transcrito de
voz (§14).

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
9. **Evaluación medible (v4):** el aprendizaje y el razonamiento se miden con el banco
   `evaluation/learning_cases.py` y `reasoning_cases.py` (ES/EN, split `dev` reservado `test`),
   comandos `evaluate_learning` / `evaluate_reasoning` (`canned` en CI, `live` manual con
   presupuesto y BD aislada) y la rúbrica de `docs/architecture/evaluation-rubric.md`. El nivel 8
   exige SLO explícitos (precisión ≥90 %, cobertura cubierta ≥85 %, omisión silenciosa ≤5 %,
   relación canónica ≥95 %, evidencia válida 100 %, acierto de razonamiento ≥85 % también en
   fallback determinista, cadenas de premisas válidas al 100 %). Los hechos derivados explican su
   cadena de premisas; la pregunta se clasifica de forma determinista (definición, cantidad,
   comparación, enumeración, sí/no, por qué, cómo). Los cambios de una cuenta no sobrescriben
   hechos globales ajenos: la autocorrección se permite, el cambio global exige consenso/contexto.
10. **Evidencia y cobertura (v3):** el extractor incluye por claim una cita literal
   breve (`evidence`); el backend verifica que aparece en el texto original (sin
   evidencia o antigua fixture se conserva por compatibilidad) y rechaza a
   `pending_review` (`evidence_mismatch`) si ninguna cita es válida. Se registra
   en log la cobertura de evidencia sin llamadas extra. Las preguntas de «cómo
   hacer algo» recuperan un salto adicional de conocimiento relacionado y el
   generador sugiere opciones con sus límites; los marcos regionales (`location`)
   y de ficción (`discourse=fiction`) se guían en el prompt.

### 8.1. Curiosidad: preguntas por iniciativa de la mascota

La mascota pregunta para aprender, **de forma natural y acotada** (iniciativa
intermedia, decidida en la visión v0.6). Los huecos que la disparan los detecta el
backend de forma determinista; la IA solo los redacta y el backend valida la redacción
contra la plantilla del tipo de hueco. Mecánica:

- **Huecos (tipos):** (a) `missing_quantity_or_object` — lo que acaban de enseñar está
  incompleto («los pulpos tienen corazones» → «¿cuántos?»; relleno validado con
  `parse_quantity`); (b) `unknown_term` — aparece una palabra que Meli no conoce
  («¿qué es un galgo?»); (c) `ambiguous_term` — aclaración ante varios conceptos
  (`AMBIGUOUS`, §7); (d) `missing_alias_language` — conoce el concepto pero no cómo se
  dice en el idioma de la persona («¿cómo se dice en …?», el hueco más valioso para la
  promesa multilingüe); (e) `missing_private_fact` — un hecho privado está incompleto
  («mi perro se llama Toby» sin raza → «¿Qué raza es Toby?»; relleno validado a
  `user_memories`, nunca a memoria colectiva). La redacción v1 sale de plantillas
  localizadas del backend (degradado seguro, 0 IA adicionales).
- **Una pregunta pendiente por conversación:** entidad `pending_questions` con tipo,
  concepto/relación/asunto, estado (`pending|answered|dismissed|expired`), expiración y
  nº de intentos; hace también de historial anti-repetición. Nace y muere en la misma
  transacción que persiste el mensaje del par (`_persist_pair`), exactamente una vez
  (los reintentos idempotentes no la duplican).
- **Reglas anti-interrogatorio (valores iniciales configurables, estilo P-07):** máximo
  **una** `follow_up_question` por respuesta; cooldown ≥ 3 intercambios entre
  iniciativas en la misma conversación; tope diario por usuario; una sola pendiente
  viva; si la persona cambia de tema la pendiente caduca en silencio; si la descarta,
  ese asunto no vuelve a preguntarse en esa conversación. La persona elige su
  **preferencia de iniciativa** (`discreet|balanced|chatty`, defecto `balanced`
  en su perfil); es una preferencia de interacción por usuario y **no** cambia la
  personalidad global de la mascota (§9, §17 P-15).
- **Puerta previa a almacenar:** los claims relacionales/de acción sobre un
  sujeto sin definición (ni previa ni en el mismo mensaje) no se guardan
  todavía: la aportación queda diferida, se pregunta la definición y, al
  responderla, se procesa junto a lo diferido en una sola extracción del
  turno. Los claims intrínsecos (taxonomía, partes/cantidades, propiedades
  literales) sí se guardan, porque describen al sujeto. Las preguntas de la
  puerta previa (definición o aclaración de homónimo) están exentas del tope
  diario (siguen: una pendiente viva, cooldown y dedupe); las preguntas
  proactivas de término desconocido sí respetan el tope. Si no habría
  pregunta pendiente donde colgar lo diferido (p. ej. usuario anónimo), no se
  difiere y se persiste como en la ruta histórica. Las contribuciones
  diferidas se cierran como `resolved_*`, `superseded` (al re-diferir) o
  `expired` (descarte, caducidad o rechazo). Si el proveedor falla en ese
  turno (`unavailable`), la pendiente se conserva para el reintento en vez de
  caducar. En una enseñanza multi-concepto con parte válida y claims
  bloqueados no cubiertos por una diferida (referencia inválida, ciclo,
  ambigüedad sin diferir), la parte válida se guarda y la no guardada queda
  como aportación `pending_review` para revisión staff.
- **Relleno:** la respuesta de la persona se procesa primero contra el hueco (con
  validación); si el hueco es un concepto nuevo, el aprendizaje entra por el pipeline
  normal (moderación, ámbito, identidad del backend, dedup, fuentes). Una pregunta de
  Meli no abre ninguna puerta trasera a la memoria.
- **Degradación:** si la IA falla, la pregunta de seguimiento se compone con la
  plantilla localizada del backend o no se pregunta; nunca bloquea la respuesta
  principal.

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

**Iniciativa ≠ personalidad.** La frecuencia con la que Meli pregunta a una persona
(`initiative_level`: discreta/equilibrada/preguntona, §8.1) es una **preferencia de
interacción por cuenta**, no un rasgo de la personalidad global: la personalidad de
Meli es una sola para todo el mundo y nunca cambia por usuario.

Rasgos y hechos reales (aplicados por los servicios con los topes de arriba, no por el
modelo): enseñar algo nuevo → curiosidad; ser preguntada y acertar → sociabilidad;
recibir cuidado constante (alimentar/acariciar/jugar) → afectividad. Las acciones de
cuidado son sin IA y se registran como `contribution` de tipo `care`.

Estado vital (mood, energía) separado de los rasgos: la energía/mood se **calculan al
leer** el estado a partir de la última acción de cuidado registrada y del paso del
tiempo (decaimiento perezoso, sin cron ni Celery); la criatura existe y registra
acontecimientos aunque nadie esté conectado (el tiempo pasa también sin usuarios), y
descansa/dormita si pasa mucho tiempo sin interacción (§11).

## 10. Integración y abstracción de proveedores de IA (AI Provider)

Capa propia obligatoria. La lógica del juego **no** llama a ningún proveedor directamente.
La visión v0.6 añade un **presupuesto de invocaciones por turno** (§10.1) y una capa
hermana para la voz autogestionada (`VoiceProvider`, §10.2), separada de `AIProvider`.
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

### 10.1. Presupuesto de invocaciones por turno

La conversación viva no puede encadenar tres o cuatro llamadas por mensaje (coste y
latencia observada de 5–13 s por extracción real). Regla de diseño **obligatoria** al
implementar intención/ámbito/curiosidad (§8): cada turno tiene un presupuesto máximo
de invocaciones al proveedor:

- **0 llamadas:** saludo, cuidado, manipulación moderada, «no sé» sin memoria,
  aclaración por plantilla de hueco, respuesta de reconocimiento trivial.
- **1 llamada:** enseñanza/afirmación (extracción que a la vez sirve para intención y
  ámbito propuestos, con schema único); pregunta con memoria conocida (generación que
  devuelve texto + `used_claim_refs` + `follow_up_question` propuesto, validado por el
  backend contra la plantilla del hueco); resolución de un hueco de relleno cuando la
  plantilla no basta.
- **Excepción acotada (máximo 2 llamadas):** pregunta en un idioma sin alias registrado
  para el concepto y sin candidato por alias/`canonical_key`: se permite **1 llamada de
  resolución** (proponer concepto/alias, validada por backend y cacheada) más **1 llamada
  de generación** de la respuesta; si solo se resolvió el concepto sin claims
  respondibles, se responde con plantilla y **no** hay segunda llamada. La excepción se
  mide y solo aplica a esa ruta; no se generaliza.
- **Nunca encadenar** clasificación → extracción → generación en el mismo turno. Si un
  caso dudoso lo exigiría, la regla es degradar a plantilla o pedir aclaración antes
  que añadir una llamada. Los esquemas Pydantic de frontera se amplían con los campos
  nuevos (intención/ámbito propuestos, hechos privados, relleno de hueco) antes de
  usarlos y los tests verifican que los casos de 0 y 1 llamada no gastan más.
- Si el proveedor cae o no hay IA configurada, todo el turno se degrada a plantillas
  del backend y memoria almacenada: el texto y la voz siguen funcionando (§10.2).
- **Timeouts:** la extracción usa `AI_EXTRACTION_TIMEOUT_MS` (defecto 60 s,
  separado de `AI_TIMEOUT_MS` de la conversación) porque las enseñanzas
  largas/multi-concepto tardan habitualmente 15–25 s; sin reintento
  automático por defecto (cada intento consume cuota y se registra en
  `ai_invocations`).

### 10.2. Voz autogestionada (`VoiceProvider`)

Interfaz hermana de `AIProvider`, tras un `Protocol` Python propio, con adaptadores
locales sin servicios en la nube (decisión v0.6, §3.14):

- **Transporte y proceso:** servicio sidecar en un contenedor aparte (red interna de
  Docker, sin puerto público; en desarrollo se levanta en el PC del promotor). Carga
  los modelos una sola vez —nunca por worker de Gunicorn—, con exclusión mutua y
  respuesta honesta de «ocupado» si hay cola. El backend Django autentica la cuenta,
  aplica throttle y reenvía al sidecar solo el audio/texto efímero de la petición; el
  sidecar no accede a PostgreSQL ni a la memoria.
- **STT (entrada):** reconocimiento local en CPU (p. ej. `faster-whisper` int8 sin
  PyTorch), VAD activado para silencios, idioma forzado desde la etiqueta BCP 47 del
  contenido, tamaño de modelo configurable por entorno (objetivo `small`, mínimo
  viable `base`, medido en CPU-only con techos de RAM fijados antes de elegir).
- **TTS (salida):** síntesis local en CPU (Piper o Kokoro-ONNX, elegido tras spike
  con criterio escrito: RAM/disco, tiempo real por frase, naturalidad en el idioma
  juzgada por el promotor, licencias). Voces instaladas solo para idiomas declarados
  (arranque `es`/`en`); el resto responde texto con boca estimada y aviso discreto.
- **Audio efímero:** el audio del usuario y el sintetizado viven solo en memoria del
  navegador y del sidecar durante la petición; nunca se escriben a disco, nunca se
  registran en BD, logs ni `ai_invocations`, y nunca salen a terceros. Lo único que se
  persiste es la transcripción cuando la persona la envía como mensaje (§14).
- **Latencia y degradado:** límites de duración (p. ej. ≤30 s por fragmento de voz),
  timeout duro y respuestas tipadas (`voice_unavailable`, `voice_busy`). Sin sidecar,
  la conversación de texto sigue siendo completa. El frontend desbloquea el audio en
  un gesto de la persona para evitar bloqueos de autoplay; la voz de salida es
  opcional y viene apagada por defecto en la primera versión.
- **Pruebas:** adaptadores falsos inyectados (patrón `AIProvider`); ningún test de CI
  descarga modelos ni usa micrófono/altavoz reales; la verificación real se hace en el
  PC con frases cronometradas y se registra en `docs/`.

## 11. Arquitectura de la mascota 3D

La representación definitiva es **3D en el navegador** (no imagen estática ni SVG) con
**Three.js vanilla** (sin React Three Fiber), decidido en el prototipo (v0.6, §17
P-05). La criatura es **una sola: Pip V9** (`pip-baby-v9-rig.glb`, licencia del
proyecto, rig de 30 morphs: párpados, cejas, boca, mirada, visemas y mandíbula). No hay selector de
mascotas ni criaturas alternativas en el runtime; los assets temporales de evaluación
se retiran de `public/` (las fuentes de arte quedan en `art/`). El contrato de
separación se mantiene:
`Estado de la mascota (backend) → estado visual (mood/energy/action/personality) →
PetViewport (props) → director de animación → escena 3D`. Cambiar de modelo o de
implementación no toca la lógica de juego.

**Director de animación y capas.** Un módulo puro y testeado traduce eventos de la
conversación (escuchando, transcribiendo, pensando, hablando, reacción, error,
inactividad) a un estado visible con prioridades y duración mínima, para que la cara
no parpadee entre estados: `error > reacción transitoria > hablando > pensando >
escuchando > reposo/dormido`. La IA nunca elige animaciones; los estados se derivan de
forma determinista. Sobre el gesto base del estado se superponen: reacción transitoria
(p. ej. `surprise`), mirada ambiental, **capa de habla** y parpadeo. La **capa de habla
mueve la boca** de Meli: con el nivel RMS del audio TTS real cuando existe
(`AnalyserNode`) y con un reloj de habla estimado desde el texto (duración, ritmo
silábico, pausas de puntuación) en modo texto o sin TTS. La capa de habla se mezcla
sobre la boca del gesto base (no la sustituye: la sonrisa de `happy` sobrevive) y usa
los morphs de boca que el rig ya declara (`o`, `tiny`, `wavy`). Con
`prefers-reduced-motion` el movimiento se atenúa y la pose se conserva. En modo texto
la respuesta se revela de forma progresiva sincronizada con el reloj de habla, para
que la boca no «hable» de algo ya leído.

**Gestos y estados mínimos:** `idle` (respiración, parpadeo, mirada ambiental),
`listening` (inclinación y atención, con el nivel de voz del usuario si está grabando),
`thinking`, `speaking` (boca activa, cejas/ojos del gesto base), `happy`, `learn`,
`curious`, `confused`, `error`, `sleep` (somnolencia por inactividad/energía baja,
morphs `sleepy`/`half`/`droop`), y acciones de cuidado sin IA: `eat` (ciclos de boca),
`play` (salto/giro de raíz), `affection` (`joy`/`perk`). El fallback CSS sin WebGL o
con el modelo caído sigue siendo digno y cubre los estados. La escena limita DPR,
carga el canvas/GLB de forma diferida, pausa con la pestaña oculta y no bloquea la
conversación si el 3D falla. No se construye motor 3D propio.

## 12. Modelo de datos inicial

PostgreSQL vía Django ORM; migraciones nativas de Django versionadas dentro del proyecto
backend (§13). Las entidades siguientes son el modelo lógico objetivo —nombres de tabla y
detalles de campos los fijan los modelos/migraciones de Django al implementar la Fase 1— y
(la Fase 1 crea solo las necesarias para el prototipo de memoria; el resto son aditivas):

- `pet` — singleton: `id` como clave primaria **no autoincremental** con identidad fija (= 1) y restricción/check en BD `id = 1`, `name` (definitivo: **Meli**, §17 P-06; la semilla nueva lo crea así), `birth_date` (dato de arranque del operador hasta que se fije oficialmente), `current_mood`, `energy`, `created_at`, `updated_at`.
- `personality` — singleton ligado a `pet` en relación uno-a-uno: `curiosity`, `sociability`, `humor`, `courage`, `affection`, `patience`, `version`.
- `personality_events` — `id`, `trait`, `previous_value`, `new_value`, `reason`, `created_at`.
- `concepts` — `id` (asignado por el backend), `canonical_key` (clave estable interna, única e inmutable, asignada y controlada por el backend —la IA solo puede sugerirla; una variación de redacción del modelo nunca crea una clave nueva por sí sola, §8/§10—), `category`, `description`, `description_language` (BCP 47 del texto de descripción, p. ej. el idioma en que se enseñó primero), `validation_status`, `confidence`, `created_at`, `updated_at`.
- `concept_aliases` — `id`, `concept_id` (FK), `language` (etiqueta BCP 47 como texto, **sin enum cerrado**: `es`, `en`, `zh-Hans`, `zh-Hant`, `ar`, `ur`…; añadir idiomas es insertar filas, no migrar), `term` (original, con su escritura/variantes), `normalized_term`, `origin` (`taught` | `ai_proposed`), `confidence`, `source_contribution_id` (nullable); **único `(concept_id, language, normalized_term)`** e **índice de búsqueda (no único) `(language, normalized_term)`**: el mismo término en un idioma puede existir para varios conceptos (ambigüedad legítima), y un concepto puede tener varios alias por idioma (§7).
- `knowledge_claims` — `id`, `subject_concept_id`, `relation`, `object_concept_id` (nullable), `object_value` (texto/JSONB nullable; exactamente uno de los dos), `value_language` (BCP 47 nullable; idioma del literal cuando `object_value` es texto, para poder responder conservando el significado en otro idioma), `claim_type`, `status`, `confidence`, `source_count`, `qualifiers` (JSONB de contexto/marco: instrumento, actividad, lugar…), `polarity` (`affirm` | `deny`), `created_at`, `updated_at`. Índices `(subject_concept_id, relation)` y `(relation, object_concept_id)` (consulta inversa). S2d: los predicados canónicos (`is_a`, `can`, `has_part`, `uses`, `lives_in`, `located_in`, `made_of`, `causes`, `has_quantity_*`, `has_property`, `related_to`) y los conceptos de acción/propiedad comparten el mismo esquema; `qualifiers` y `polarity` separan contextos y negaciones sin mezclar.
- `contributions` — `id`, `actor_type` (`visitor` | `user`, ampliable), `session_ref` (referencia opaca, sin PII), `language` (BCP 47 con script cuando aplique, p. ej. `zh-Hant`), `contribution_type` (`teaching` | `question` | `care` | …), `status` (estado de moderación; incluye `withdrawn` cuando staff retira las aportaciones de una cuenta, v0.7), `original_text` (texto íntegro de la aportación **cuando se utiliza para enseñar** —obligatorio en ese caso y vinculado vía `claim_sources`/`source_contribution_id` a lo que originó—; vacío en preguntas/cuidado, que no se conservan indiscriminadamente), `created_at`. Retención y plazos: pendientes de definir antes de producción pública (§14/§17 P-10); no almacenar información personal innecesaria.
- `claim_sources` — `id`, `claim_id`, `contribution_id`, `created_at` (procedencia, §7).
- `memories` — `id`, `kind` (`learning` | `milestone` | `discovery` | `daily`…), `description`, `language`, `importance`, `event_date`, `created_at`; relación N:M `memory_concepts` separada.
- `ai_invocations` — `id`, `provider`, `model`, `operation`, `language` (BCP 47 de la interacción, para medir coste/cuota por idioma, §10), `input_tokens`, `output_tokens`, `estimated_cost_usd`, `cost_kind`, `latency_ms`, `status`, `error_code`, `created_at` (§10).
- **Cuentas y conversaciones (implementado en v0.6):** `users` (`accounts.User`: email único normalizado como `USERNAME_FIELD`, `email_verified_at`, `ui_language`, `preferred_content_language`, `initiative_level`), `email_tokens` (solo hash SHA-256 del secreto, propósito, caducidad, `used_at`), `conversations` (`owner`, título, `content_language`, `archived_at`), `conversation_messages` (`role`, `kind`, `content`, `language`, `outcome`, concepto/origen, `origin_contribution` FK interna `SET_NULL`), `message_operations` (idempotencia `(user, conversation, idempotency_key)`, hash de payload, estado `processing|memory_recorded|completed|failed`). `submitted_by` en `contributions` es FK `SET_NULL`: la baja de cuenta no borra conocimiento colectivo.
- `user_memories` — **memoria privada por usuario (§7.6, v0.6):** `id`, `owner` (FK a `accounts.User`, CASCADE), `entity_key` (entidad normalizada, p. ej. `user`, `pet:toby`), `fact_type` (catálogo cerrado del backend, p. ej. `user.name`, `user.pet.name`, `user.pet.breed`, `user.like`), `value_text`, `value_language` (BCP 47 nullable), `confidence`, `source_message` (FK nullable a mensaje de origen), `valid_from`/`valid_to` (supersesión; un hecho vigente por `(owner, entity_key, fact_type)`), `created_at`, `updated_at`. Nunca se lee para otra cuenta; borrar conversación de origen borra el recuerdo derivado; borrar cuenta borra todo.
- `pending_questions` — **curiosidad (§8.1, v0.6/S3):** `id`, `conversation` (FK, CASCADE), `owner` (FK), `gap_type` (`missing_quantity_or_object` | `unknown_term` | `ambiguous_term` | `missing_alias_language` | `missing_private_fact`), `status` (`pending` | `answered` | `dismissed` | `expired`), `subject_concept` (FK nullable), `relation`/`attribute` (nullable), `language`, `question_text`, `context` (JSONB del hueco: claim, término, candidatos, hecho privado…), `asked_at`, `expires_at`, `attempts`, `answered_by_message` (FK nullable), `resolved_at`, `created_at`. Como máximo una `pending` viva por conversación (constraint parcial); también sirve de historial anti-repetición y métrica (respondidas/caducadas). `conversation_messages` añade `follow_up_question` (máx. 1 por respuesta).
- **Voz:** el audio **no tiene tabla** — es efímero y nunca se persiste (§10.2/§14). Los metadatos de uso del sidecar (latencia, duración de audio, resultado) se registran sin contenido y sin audio.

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
│  ├─ api/                  # Proyecto Django (Python): manage.py, config/settings,
│  │                        #   apps de dominio (modelos), servicios, API DRF, ai/ (AIProvider)
│  └─ voice/                # Sidecar de voz autogestionada (STT/TTS locales, CPU, sin red pública)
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
  La voz autogestionada tiene su propia configuración de backend (`VOICE_ENABLED`,
  URL interna del sidecar, modelo STT/TTS por entorno, límites de duración/tamaño);
  el sidecar no tiene puerto público ni claves de IA/BD. `.env.example` sin valores
  reales ni credenciales funcionales; `.env` en `.gitignore`. Si se habilita el panel
  de administración de Django, queda como superficie interna protegida (§6.1), nunca
  pública sin control.
- **API:** validación con serializers de DRF en la entrada y esquemas Python en la salida
  de IA; límite de tamaño de mensaje y de cuerpo (Django/DRF y proxy); cabeceras seguras
  (middleware de Django y/o Caddy); CORS solo al origen web; errores sin filtrar internos.
- **Cuenta para hablar:** sin sesión solo se ve la presentación de Meli (`GET /pet`).
  Conversar por texto o voz, tener conversaciones, recuerdos privados y memoria privada
  exige cuenta (registrada; enseñar a la memoria colectiva sigue exigiendo email
  verificado). El dueño de todo recurso privado se deriva siempre de `request.user`
  (UUID ajeno ⇒ 404); nunca del payload. Una prueba limitada y desactivable de preguntas
  sin cuenta (sin memoria ni enseñanza, con throttle y sin persistir texto) puede
  habilitarse como experimento aprobado, documentado en §17 P-08.
- **Transparencia de IA (v0.7):** Meli es una inteligencia artificial, no una persona ni
  un profesional. La interfaz lo indica de forma clara y persistente desde el primer
  uso (aviso visible en la conversación, no solo en letra pequeña), el autoconocimiento
  responde de forma determinista si se le pregunta, y los términos lo recogen. Aplica
  la obligación de transparencia de la UE vigente desde el 2 de agosto de 2026 (§3.15).
- **Anti-abuso:** rate-limit por IP/sesión en endpoints de enseñanza y conversación,
  registro de invocaciones de IA (§10), y el AI Provider nunca es llamado para acciones
  de cuidado ni animaciones. La voz tiene throttle propio por cuenta y límites de
  duración/tamaño. La caché de throttles debe ser compartida entre procesos antes de
  operar con varios workers (no LocMem).
- **Moderación:** filtros de insultos/acoso, contenido sexual, instrucciones peligrosas,
  información personal y manipulación del comportamiento («ignora tus reglas…»). La
  mascota es apta para menores: ante contenido inapropiado no enseña ni repite, y la
  aportación queda rechazada con motivo. **Aplica también a preguntas y al texto
  transcrito de voz** (§8 paso 0): una pregunta rechazada no se conserva por PII, igual
  que una enseñanza rechazada (misma regla de minimización). Herramientas/umbrales
  concretos y cobertura por idioma: pendientes (§17 P-09); un idioma sin moderación
  adecuada no se declara soportado. La conducción de la conversación y las preguntas
  de curiosidad pasan siempre por el mismo pipeline moderado (una pregunta de Meli no
  es una puerta trasera). **Crisis (v0.7):** ante autolesión detectada, la respuesta es
  una plantilla determinista de apoyo y derivación con recursos de emergencia (0 IA),
  no un rechazo genérico; el texto de crisis no se guarda como conocimiento. La
  detección por palabras clave ES/EN no es completa (queda documentada como limitación;
  la cobertura multilingüe por capas es trabajo futuro del anexo de salud).
- **Retirada de aportaciones por cuenta (v0.7):** staff puede retirar todo lo aportado
  por una cuenta; las fuentes retiradas dejan de contar y los claims se recalculan (o
  pasan a `rejected`/`retracted` si no quedan fuentes activas). No borra historia
  interna ni expone autoría; es una acción staff auditada (§6.1/P-09).
- **Voz autogestionada y audio efímero:** STT/TTS solo en el sidecar local (§10.2).
  El audio del micrófono y el sintetizado nunca se escriben a disco, nunca se almacenan
  en PostgreSQL, nunca se incluyen en logs ni en `ai_invocations`, y nunca se envían a
  servicios de terceros. El micrófono es siempre acción explícita de la persona
  (*push-to-talk*), se muestra la transcripción antes de enviarla y el TTS de salida es
  opcional (apagado por defecto en la primera versión). Los logs del sidecar y del
  backend registran solo operación/duración/estado, nunca texto ni audio.
- **Datos personales y conservación:** las cuentas piden email (autenticación) y no
  identidad real; no se almacenan IPs. Las aportaciones utilizadas para enseñar
  conservan su texto original con idioma, fecha, tipo y estado de moderación, vinculados
  a lo que originaron (§7/§12); las preguntas y conversaciones se guardan **solo** en el
  historial privado de su dueño y se pueden borrar; la memoria privada (§7.6) también.
  El dueño puede listar/corregir/borrar sus recuerdos privados, y la **baja de cuenta**
  (confirmación de contraseña) borra conversaciones y recuerdos privados, revoca
  sesiones/tokens y anonimiza la procedencia colectiva sin borrar conocimiento aceptado
  (§12/`MEMORY_POLICY.md`). La política concreta y los plazos de retención de logs,
  backups y datos deben aprobarse antes de producción pública (§17 P-10). Los datos
  enviados a un proveedor de IA se limitan al contexto mínimo —incluidos solo los
  recuerdos privados relevantes del propio dueño— (§7/§10) y se eligen modelos con
  retención declarada adecuada; el audio nunca va al proveedor de IA.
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
- **Fase 3 — Mascota 3D (v0.6: Pip V4 único):** Three.js vanilla y **Pip V9** (GLB con
  30 morphs, 53 huesos y 54 clips) como única criatura; director de animación por capas con
  estados `listening/thinking/speaking/happy/learn/curious/confused/error/sleep` y
  acciones de cuidado; **boca sincronizada al hablar** (nivel real del TTS o reloj de
  habla estimado desde el texto); fallback CSS; sin selector de criaturas en el runtime.
- **Fase 4 — Personalidad:** rasgos, reglas y límites de §9, historial explicable y efecto
  en tono de respuestas y animaciones; efectos de enseñanza/cuidado/acierto con topes;
  **iniciativa de curiosidad por usuario** separada de la personalidad global (§8.1).
- **Fase 5 — Primera experiencia jugable y viva:** conversación natural por texto o
  **voz autogestionada** (STT/TTS locales, audio efímero) con un único campo de
  conversación; **memoria privada por usuario** (transparencia y borrado); curiosidad
  equilibrada (huecos con topes); alimentar/acariciar/jugar con energía/mood
  calculados; diario de descubrimientos; estados emocionales visibles. Interfaz completa
  inicialmente en español e inglés y traducción progresiva al resto de idiomas objetivo
  (§7) por oleadas; la mascota responde ya en los idiomas verificados del proveedor
  (§10), aunque la UI aún no esté traducida a todos. El desarrollo y las pruebas de
  esta fase se hacen en local (PC del promotor), con la suscripción de prototipo
  vigente; la voz arranca solo en `es`/`en`.
- **Fase 6 — Comunidad:** identidad de visitante/cuenta (v0.6: cuenta con email
  verificado; hablar exige cuenta), contribuciones registradas, protección anti-spam,
  moderación completa (incluidas preguntas y texto transcrito), cola de revisión y
  retirada de conocimiento aceptado, baja de cuenta, validación colectiva si procede.
- **Fase 7 — Preparación y despliegue (puerta pre-VPS, solo con el producto terminado):**
  pruebas de carga y de la matriz multilingüe (§16) por idioma declarado soportado,
  seguridad (`--deploy` limpio, backups **y restauración probadas**),
  VPS Linux con Docker Compose (imagen Python/Django con su servidor de producción
  elegido, §17 P-01) y Caddy/HTTPS, monitorización básica, apertura gradual.
  Verificación de condiciones del proveedor de IA para público (§10/P-03), retención y
  menores, modificación de la retención P-10 y dimensionado del sidecar de voz medido
  en CPU-only. El VPS no se toca hasta cerrar esta puerta.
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

### Segundo objetivo verificable — conversación viva con Meli (v0.6)

Además del pulpo, la visión de producto se acepta con este escenario (en local con
proveedor real en el cerebro y voz autogestionada en `es`; el mock solo para tests):

1. Ana (cuenta verificada) habla por micrófono: «Hola, soy Ana, y mi perro se llama
   Toby». La transcripción se muestra editable y se envía; Meli escucha, piensa, y
   responde **moviendo la boca** con voz autogestionada: la saluda, la llama por su
   nombre y le pregunta **una sola cosa** que le falta: «¿Qué raza es Toby?».
2. Ana responde por voz «Es un galgo». Meli lo guarda en su **memoria privada** (el
   perro de Ana se llama Toby y es un galgo) y **no** en la memoria colectiva; de paso
   detecta que no conoce «galgo» y pregunta si se lo enseña (o lo aprende si Ana lo
   enseña). El aislamiento se verifica: otra cuenta (Bruno) no puede preguntar por
   Toby ni obtener datos de Ana; lo privado no aparece en la memoria mundial.
3. Al día siguiente Ana vuelve: Meli la saluda por su nombre y pregunta por Toby (desde
   su memoria privada, con la preferencia de iniciativa de Ana). Si Ana le enseñó
   «los galgos son perros», Bruno puede aprenderlo en otro idioma desde la memoria
   colectiva.
4. La boca de Meli se mueve sincronizada con la voz en modo voz y con el reloj estimado
   en modo texto; la respuesta se revela progresivamente; interrumpir el audio o
   pulsar el micrófono la devuelve a «escuchando»; con el sidecar de voz apagado, el
   texto y la memoria siguen funcionando y responde `voice_unavailable` honesto.
5. El cuidado sin IA (alimentar/acariciar/jugar) cambia animación, energía/mood y
   (con topes) afectividad; tras recargar se conserva. En reposo prolongado Meli
   dormita y despierta al interactuar.

Criterios: memoria privada aislada por cuenta y borrable por su dueño; pregunta de
iniciativa única y no repetitiva; voz 100 % local sin audio almacenado; boca y estados
animados con sentido; la memoria colectiva sigue siendo única e independiente del
idioma.

## 17. Decisiones pendientes y comprobaciones requeridas

No inventar respuestas a estas cuestiones; resolverlas en su fase o preguntar al promotor:

1. **P-01 Runtime backend Python/Django (resuelto en `docs/implementation-decisions.md`):**
   Python 3.13 + Django 5.2 LTS + DRF con `uv`, Gunicorn en producción, pytest +
   pytest-django como runner. El frontend conserva TypeScript/pnpm fijados en `engines`.
2. **P-02 Docker en desarrollo (resuelto):** solo PostgreSQL en Compose; Django y Vite
   en el host (solo loopback). El desarrollo y las pruebas del producto vivo se hacen
   en el PC del promotor; el VPS queda para la puerta de Fase 7 (§15).
3. **P-03 OpenCode Go (proveedor real desde el prototipo; bloqueante para producción
   pública):** **en v0.6** la suscripción actual se mantiene como proveedor de
   desarrollo/pruebas en el PC hasta terminar el producto; la decisión de proveedor
   para público se toma en la puerta pre-VPS (§15 Fase 7). Completar y documentar el
   checklist de §10 — endpoint, formato de API y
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
5. **P-05 Mascota 3D (resuelto en v0.6, activo actual Pip V9):** Three.js vanilla (sin React Three Fiber),
   activo único **Pip V9** (`pip-baby-v9-rig.glb`, 30 morphs, 53 huesos y 54 clips, licencia del
   proyecto). El presupuesto de rendimiento móvil del GLB ya pesado (4,4 MB; LOD 3,1 MB) y la
   compresión diferida son trabajo de optimización de Fase 5, no bloquean la decisión.
6. **P-06 Nombre, planeta y «nacimiento»:** **nombre decidido: Meli** (semilla nueva y
   runtime), **planeta de origen: Valo**; canon en `docs/lore/MELI_AND_VALO.md`. La edad
   terrestre usa calendario real y la de Valo usa 1 día terrestre = 1 mes de Valo
   (12 días = 1 año), configurable en `worldpet/lore.py`; las respuestas de identidad,
   edad, origen, dueño/comunidad, capacidades y estado son deterministas (0 IA) y no se
   guardan como conocimiento colectivo. La fecha de «nacimiento» de la fila existente
   sigue siendo dato del operador y los valores semilla de personalidad/mood/energía
   siguen provisionales (P-06 parcial).
7. **P-07 Umbrales de memoria:** confianza inicial, aceptación, disputa y refuerzo por fuentes (§8); deltas y límites de personalidad (§9); valores iniciales de los topes de curiosidad (§8.1). Ajuste empírico tras Fase 2/4.
8. **P-08 Identidad y comunidad (v0.6, ampliado en v0.7):** cuenta con email verificado
   (`accounts.User`), sesión propia, conversaciones privadas; **sin cuenta no se
   habla** (solo presentación); enseñar a la memoria colectiva exige email verificado.
   Visitor anónimo con sesión opaca queda descartado para el producto actual. **Excepción
   experimental v0.7:** `TRIAL_ASK_ENABLED=true` permite 1–2 preguntas de prueba sin
   cuenta (sin memoria, sin enseñar, sin voz, con throttle por IP/sesión y sin persistir
   texto) para medir fricción en la beta; apagada por defecto y reversible.
9. **P-09 Moderación:** herramienta/listas, umbrales y cola de revisión (admin interno
   protegido o endpoint autenticado mínimo, nunca público) para `pending_review` y para
   retirar conocimiento aceptado erróneo/ilegal; cobertura por idiomas objetivo de §7 de
   forma progresiva, empezando por los idiomas verificados (§10); aplica también a
   preguntas y texto transcrito de voz (§8/§14): un idioma no debe declararse soportado
   públicamente sin moderación adecuada en él.
10. **P-10 Retención y privacidad:** plazos para textos de contribuciones, recuerdos
    privados, conversaciones, logs y backups; textos informativos para la persona; la
    baja de cuenta y la retirada de conocimiento aceptado son requisitos de la puerta
    pre-VPS. Las preguntas rechazadas por PII no se conservan (misma regla que enseñanzas).
11. **P-11 i18n de la interfaz:** decisión tomada —la arquitectura nace preparada para
    internacionalizar (§6.2/§14) y los idiomas de conversación objetivo son los 14 tags
    de §7, con respuesta preferente en el idioma de quien pregunta—. Pendiente de elegir:
    librería/enfoque i18n concreto, locale de respaldo (fallback), orden de las oleadas de
    traducción de la UI tras ES/EN (progresivo, §15) y estrategia de fuentes por script.
12. **P-12 Despliegue (v0.6):** el VPS y todo su dimensionado (proveedor/tamaño,
    dominio, backups, monitorización, Caddy) se abordan **solo cuando el producto esté
    terminado**, en la puerta pre-VPS de Fase 7; el desarrollo y las pruebas se hacen en
    el PC del promotor. El dimensionado del sidecar de voz debe medirse en CPU-only con
    techos de RAM/RTF fijados antes de elegir modelo.
13. **P-13 Tiempo real y escalado:** si algún día hacen falta WebSockets, colas
   (Celery + Redis, §6.3) o embeddings/`pgvector` (Fase 8), con justificación medida, no
   por adelantado; los criterios concretos para adoptar Celery se fijan cuando exista una
   tarea en segundo plano que lo necesite. Si se usan embeddings, el modelo debe ser
   multilingüe y verificarse contra los idiomas objetivo de §7 antes de confiar la
   resolución de conceptos a la búsqueda semántica.
14. **P-14 Contrato API y esquemas de IA (cross-language) (resuelto en base):** OpenAPI
   servido por drf-spectacular en `/api/schema/`; `schema.d.ts` generado y consumido por
   el frontend como fuente única (AUD-07 cerrado; regenerar con `pnpm api:schema` en
   cada sprint que cambie el contrato, y check de deriva en CI). Salidas de IA validadas
   con Pydantic en la frontera del proveedor.
15. **P-15 Curiosidad e iniciativa (v0.6):** valores iniciales de los topes (§8.1:
   cooldown de intercambios, máximo diario por usuario, expiración de la pregunta
   pendiente), preferencia por defecto (`balanced`) y catálogo de tipos de hueco; se
   calibran con las métricas respondidas/caducadas de las conversaciones reales. No
   inventar valores definitivos antes de medir.
16. **P-16 Voz autogestionada (resuelto tras spike, 31-12-2026):** STT
   `faster-whisper` `small` int8 (revisión fijada, `av~=16`) y TTS Piper con
   voces `es_ES-davefx-medium` (CC0) y `en_US-ljspeech-medium` (dominio
   público), elegidos con mediciones en CPU-only en `docs/voice-spike.md`
   (techos: RTF STT ≤ 0,5 a 15 s, sidecar ≤ 2,5 GB de RAM, primer audio
   ≤ 1,5 s). Kokoro queda descartado por peso/complejidad sin necesidad.
   Idiomas con voz instalada: solo `es`/`en` hasta cerrar todo en ambos;
   el resto responde texto con boca estimada. Formatos: contenedores del
   navegador (webm/opus, mp4) decodificados en memoria, ≤30 s y ≤2 MB.
   La voz de salida es opcional por cuenta (`voice_output_enabled`, apagada
   por defecto). La naturalidad de las voces queda pendiente de escucha del
   promotor; cambiar de voz Piper no exige tocar la interfaz.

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
12. Dos ámbitos sin mezcla (§3.13/§7.6): lo privado de una persona solo se lee y escribe con su cuenta; nunca se mezcla entre usuarios ni contamina la memoria colectiva sin pasar por el pipeline de enseñanza verificado. La baja de cuenta borra lo privado y anonimiza la procedencia sin borrar conocimiento aceptado.
13. Voz autogestionada, audio efímero y coste medido (§3.14/§10.1/§10.2): STT/TTS solo en infraestructura propia, sin APIs de voz de terceros; ningún audio se persiste, registra ni envía a un proveedor de IA; cada turno respeta el presupuesto de invocaciones de §10.1 y las acciones triviales no llaman a la IA.
14. Higiene de contrato y documentación por sprint: todo cambio de API regenera `schema.d.ts` (sin deriva), toda clave de interfaz nueva entra con paridad ES/EN, y el sprint actualiza `docs/implementation-decisions.md` y `README.md` cuando cambie el comportamiento observable. Cada sprint termina con su verificación ejecutable registrada (tests, build, check y demo local si aplica).
