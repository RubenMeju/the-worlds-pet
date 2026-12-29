# Verificación de proveedor — OpenCode Go + Muse Ember 1.1 (P-03)

**Estado: preparación + primera demostración manual local con llamadas reales
(29-12-2026).** Este documento recoge lo verificado en documentación/catálogo
públicos, lo preparado en código y la evidencia de la demo local del coche
(extracción y generación `ok` registradas en `ai_invocations`; ver §4). Nada
de lo siguiente afirma compatibilidad contractual para producción pública:
OpenCode Go sigue **experimental y no autorizado para uso público (P-03
abierto)**.

## 1. Modelo y endpoint (verificado en catálogo público)

Fuente: `GET https://opencode.ai/inference/go/v1/models` (sin autenticar) y
documentación oficial de Go, consultados el 29-12-2026.

| Campo | Valor |
|---|---|
| Nombre | Muse Ember 1.1 |
| `id` en Go | `muse-ember-1.1` |
| `canonical_id` | `meta/muse-ember-1.1` |
| Tipo | chat; structured_output: true |
| API recomendada | **responses** — base `https://opencode.ai/inference/go/openai/v1` |
| Contexto / salida máx. | 1.048.576 / 270.000 tokens |
| Precio de lista | entrada 0,07 USD/1M · salida 0,35 USD/1M (referencia, NO facturación de la suscripción) |
| Allowance mensual en Go | `go: 60` · `go-plus: 240` · `go-teams: 65` (unidades de uso del plan) |
| Entrenamiento con tus datos | false (en el metadata de Go) |
| ZDR | false |
| Regiones limitadas | true — sujeto a la Geographic Use Policy de Meta |
| Retención (tabla de privacidad) | 30 días; sin entrenamiento |

Notas honestas:

- `muse-spark-1.1` **no** aparece en la lista de modelos de Go (búsqueda
  sobre la respuesta completa: solo `muse-ember-1.1`). La decisión anterior
  de Spark fue un error de nombre, corregido por el propietario.
- Go está diseñado para coding agents: pide tráfico típico de agente,
  user-agent propio y header `x-opencode-session`. Nuestro adaptador envía
  UA propio y el header cuando `OPENCODE_SESSION_ID` está configurado.
- **Uso para atender público: NO verificado.** Go sigue clasificado como
  proveedor experimental (P-03 abierto). Nada aquí es una conclusión legal.

## 2. Qué está preparado en código (sin inferencia real)

- `OpenCodeGoProvider` soporta **Responses API** (`OPENCODE_API_FORMAT=responses`,
  defecto) y Chat Completions (`chat_completions`), mismo contrato
  `AIProvider`; transporte inyectable; errores tipados; `x-opencode-session`
  opcional. Base por defecto: `https://opencode.ai/inference/go/openai/v1`.
- Demostrado en local (29-12-2026): extracción y generación reales con
  `muse-ember-1.1` vía Responses quedaron registradas (`ok`, coste `unknown`)
  en la demo «coches/ruedas»; detalle en §4. Sigue sin afirmarse aptitud para
  público: la compatibilidad contractual de Go sigue sin verificar (P-03).
- Registro: cada llamada real pasada y futura por `invoke_and_record`
  (tokens reportados, latencia, estado, coste known/estimated/unknown).
  El precio de lista NO se convierte en coste facturado: la suscripción se
  mide por allowance (ver §3).
- Harness `worldpet/evaluation/` + `manage.py evaluate_ai`:
  simulado por defecto (transporte falso, sin red, sin escribir memoria);
  real solo con `--authorize-real` + credenciales + BD aislada
  (`test`/`eval` en el nombre) + baseline de uso leído antes de llamar.

## 3. Controles de consumo para la primera llamada real

- Presupuesto: máx. 40 llamadas; parada si allowance mensual +>10 puntos;
  parada tras 2 errores de cuota/rate-limit. Coste adicional autorizado: 0 USD.
- Allowance: `GET https://opencode.ai/inference/go/v1/usage` (rolling =
  20 % mensual/5 h, weekly = 50 %, monthly). El harness lee antes/después.
- Limitación: el transporte actual no captura cabeceras de respuesta
  (p. ej. el contador `opencode.allowance` que menciona la documentación);
  la medición prevista usa tokens de `usage` + delta de `%` del endpoint.
- El propietario debe confirmar «Use balance» desactivado en la consola Go
  para que un exceso no genere facturación pay-as-you-go.

## 4. Verificación con la primera demostración real (29-12-2026) y pendientes

Demostración manual local «coches/ruedas» (enseñar → recargar → preguntar),
con evidencia en los registros locales `ai_invocations` (metadatos; sin
credenciales):

| Operación | Hora (UTC) | Proveedor/modelo | Estado | Latencia | Tokens in/out | Coste |
|---|---|---|---|---|---|---|
| `extract_knowledge` («Los coches tienen 4 ruedas») | 2026-12-29 22:00:51 | `opencode-go` / `muse-ember-1.1` | `ok` | 5.068 ms | 297 / 1.619 | `unknown` |
| `generate_pet_response` («¿Cuántas ruedas tiene un coche?») | 2026-12-29 22:02:04 | `opencode-go` / `muse-ember-1.1` | `ok` | 2.004 ms | 187 / 376 | `unknown` |

Resultado persistido: concepto `car` aceptado (alias `coche` es / `car` en),
claim `has_quantity_wheel = 4`. La configuración local no secreta coincide
(`AI_PROVIDER=opencode-go`, modelos `muse-ember-1.1`, sesión de evaluación
presente); el coste es `unknown` porque la suscripción se mide por allowance,
no por USD por llamada.

Estado de los puntos pendientes originales:

1. ✅ **Verificado en la demo:** el endpoint Responses acepta el cuerpo del
   adaptador y devuelve texto utilizable, en extracción y en generación.
2. ⏳ **No necesario/no probado:** el fallback `chat_completions` no se usó.
3. ✅ **Verificado en la demo:** entitlement real de la suscripción para
   `muse-ember-1.1` vía API (llamadas `ok`, sin 403). No extensible a otros
   planes/tiempos sin nueva medición.
4. 🟡 **Parcial:** latencia/tokens medidos en esta única demo (tabla arriba);
   delta de allowance por llamada sin medir en esta sesión. La matriz
   sistemática ES/EN (y el resto de idiomas del spec §16) con proveedor real
   sigue **NOT TESTED** hasta ejecutar la batería autorizada con
   antes/después de allowance.

## 5. Timeout y esfuerzo de razonamiento (Sprint 5, sin medir)

La batería mostró latencias de extracción de 2,8–13,5 s y un timeout a los
20 s (`AI_TIMEOUT_MS`). El adaptador NO envía nivel de esfuerzo de
razonamiento (el metadata de Ember admite minimal→max): la salida/Zona de
razonamiento domina el consumo (1.306–4.335 tokens por extracción trivial);
la demo del coche consumió 1.619 tokens de salida en una extracción trivial
de 5.068 ms.

**Resolución local posterior (sin cambio de código):** el entorno local de la
demo tenía `AI_TIMEOUT_MS=30000` en el `.env` (opción (a) aplicada solo en
local). Valores efectivos hoy:

| Ámbito | Timeout de IA | Timeout del cliente web |
|---|---|---|
| Defecto del repositorio (`settings.py` + `.env.example`) | 20.000 ms | 35.000 ms |
| Demo local verificada (`.env` local, no versionado) | 30.000 ms | 35.000 ms |

Es decir: el comentario original del cliente («por encima del timeout del
backend (30 s)») solo era cierto con el `.env` local; ya se corrigió para
declarar ambos valores sin cambiar el comportamiento (35 s cubre los dos).
Queda **pendiente de decisión del propietario** formalizar el defecto:
recomendado, subir el defecto del repo a 30.000 ms (settings +
`.env.example`) para que la configuración verificada sea reproducible desde
el repositorio — es un cambio de configuración de ejecución que requiere su
autorización expresa y no se ha aplicado en esta preparación. La opción (b)
(esfuerzo de razonamiento bajo en extracción) sigue sin aplicar ni medir.
