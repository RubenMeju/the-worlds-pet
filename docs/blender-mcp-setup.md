# Blender MCP — configuración y verificación

Documento de setup **comprobado funcionalmente** en esta máquina y este proyecto.
Solo se afirma lo que se ejecutó y se observó (ver «Verificación realizada»).
No contiene secretos.

## Versiones e implementación

| Pieza | Valor verificado |
|---|---|
| Blender | **5.3.0**, instalación **flatpak de usuario** `org.blender.Blender` (stable). No existe `blender` en el `PATH`; se lanza con `flatpak run org.blender.Blender` |
| OpenCode | **v2.6.7** (`opencode --version`) |
| uv / uvx | 0.13.7 en `~/.local/bin` |
| Implementación MCP | **ahujasid/mcp-for-blender** (antes `blender-mcp`; el paquete PyPI pasó a llamarse `mcp-for-blender`, `uvx blender-mcp` sigue funcionando). Repo oficial: github.com/ahujasid/mcp-for-blender |
| Addon en Blender | `blender_mcp.py` **v2.9**, protocolo **22**, en `~/.var/app/org.blender.Blender/config/blender/5.3/scripts/addons/`, **habilitado** (confirmado vía `addon_utils.check('blender_mcp')` → True) |
| Servidor MCP | Paquete `mcp-for-blender` ejecutado con `uvx` (sin pin de versión). Al arrancar, el servidor actual espera protocolo **23** y avisa de que el addon 2.9 está por detrás (último addon: 2.12). **Aun así, todas las pruebas pasaron** (el servidor usa fallbacks sobre `execute_code`). Actualizar el addon es un paso pendiente que requiere autorización expresa (ver «Limitaciones») |

Arquitectura (documental del proyecto upstream): dos piezas locales unidas por
TCP en `localhost:9876` — el addon abre un servidor socket *dentro* de Blender
y el servidor MCP (proceso stdio que lanza OpenCode) traduce MCP ↔ ese socket.
Sin autenticación ni cifrado: **solo localhost, nunca exponer a la red**.

## Configuración aplicada

Antes del cambio **no** había servidor Blender: ni en la config global de
OpenCode (solo existía `mcp-video`) ni config de proyecto (`opencode.jsonc` /
`.opencode/` no existen en el repo). El addon de Blender sí estaba instalado y
habilitado, pero Blender no estaba en marcha (puerto 9876 cerrado).

Cambio realizado (con autorización), únicamente en la config **global**
`~/.config/opencode/opencode.jsonc`, dentro de `mcp.servers`, junto a
`mcp-video` (intacto). Backup previo:
`~/.config/opencode/backups/opencode.jsonc.pre-blender-20261230-003451.bak`

```jsonc
"blender": {
  "type": "local",
  "command": ["uvx", "mcp-for-blender"],
  "enabled": true,
  "environment": {
    "BLENDER_HOST": "localhost",
    "BLENDER_PORT": "9876",
    "DISABLE_TELEMETRY": "true"
  },
  "timeout": { "startup": 120000, "execution": 600000 }
}
```

Notas: el formato `mcp.servers.<nombre>` es el de OpenCode v2 (el README
upstream muestra el formato antiguo `mcp.<nombre>`, no válido aquí).
`startup: 120000` cubre la primera descarga del paquete por `uvx`.
`DISABLE_TELEMETRY=true` desactiva el registro de uso anónimo del servidor
(el addon además reportó `telemetry_consent: false`).

## Cómo trabajar desde este proyecto

1. Abrir Blender: `flatpak run org.blender.Blender` (o desde el escritorio).
2. El addon arranca su servidor al abrir Blender (verificado en log:
   `BlenderMCP server started on localhost:9876`). Si no, pulsar
   **N → MCP for Blender → Start MCP Server** en el viewport 3D.
3. Abrir OpenCode en este proyecto: el servidor `blender` se carga al iniciar
   la sesión (en la sesión en que se añadió la config apareció en caliente;
   si en otra instalación no aparece, cerrar y reabrir OpenCode).
4. Ejecutar **una sola** instancia del servidor MCP (no abrirlo también desde
   otro cliente a la vez).

El addon **no funciona con `blender -b`** (background): se niega a arrancar
porque los comandos nunca se ejecutarían; exige GUI o display virtual
(Xvfb no está instalado en esta máquina).

## Herramientas disponibles (verificadas vía `tools/list`)

`get_addon_status`, `get_scene_info`, `execute_blender_code`, `look`,
`search_assets`, `import_asset`, `generate_3d`, `rig_model`,
`generate_gaussian_world`, `generate_image`, `generate_video`,
`render_cloud`, `disable_telemetry`, `record_trajectory_feedback`.

Estado reportado por `get_addon_status` en la verificación: Blender 5.3.0,
protocolo addon 22 / esperado 23, y **todo lo opcional apagado**
(Poly Haven, Sketchfab, Poly Pizza, generadores Tripo/Hunyuan/Hyper3D/Meshy,
World Labs, Nano Banana/MiniMax, RenderBoy). Esos servicios son de pago o
requieren claves API: no se usaron ni se necesitan para modelar la mascota.
Para nuestro flujo basta `get_scene_info` + `execute_blender_code` + `look`.

## Verificación realizada (30-12-2026, artefactos fuera del repo)

Artefactos en `~/.cache/worldpet-blender-mcp-test/` (no se tocó ningún archivo
del proyecto; la escena inicial de Blender quedó restaurada tras cada prueba):

1. **Headless (bpy directo, `blender -b`)**: crear cubo, cambiar
   dimensiones/posición/rotación, asignar material Principled, guardar
   `test_scene.blend`, exportar `test_scene.glb` (cabecera glTF válida,
   malla y material presentes), eliminar el cubo → escena restaurada.
2. **Socket del addon (GUI real)**: `ping` → pong; `get_scene_info` →
   Cube/Light/Camera; `execute_code` con el mismo ciclo
   crear/modificar/material/guardar `.blend`/exportar `.glb`/eliminar → OK.
3. **MCP completo desde OpenCode**: `get_addon_status` y `get_scene_info`
   respondieron en vivo; `execute_blender_code` ejecutó el ciclo completo
   guardando `mcp_scene.blend` y exportando `mcp_scene.glb` (válido,
   material `MCP_Proof_Material`), eliminó el objeto de prueba y la escena
   volvió a `['Camera', 'Cube', 'Light']`.

Tras cada prueba se cerró Blender dejando el puerto 9876 cerrado, como al inicio.

## Limitaciones y pendientes

- **Desajuste de protocolo 22 (addon 2.9) vs 23 (servidor actual)** — solo un
  aviso; el trabajo básico funciona. Para actualizar el addon:
  `uvx mcp-for-blender update` (o `install-addon`) y reiniciar Blender.
  No ejecutado: modifica la instalación de Blender y requiere OK previo.
- El servidor se lanza **sin pin** (`uvx mcp-for-blender`): puede cambiar de
  versión entre sesiones. Si se quiere reproducibilidad, fijar p.ej.
  `mcp-for-blender==<versión>` como hace la entrada de `mcp-video`.
- Sin `blender` en el PATH (flatpak): los scripts externos deben usar
  `flatpak run org.blender.Blender`.
- Sin Xvfb: no hay modo servidor desatendido; Blender debe abrirse con GUI.
- El socket 9876 no tiene autenticación: mantener en localhost; para acceso
  remoto, túnel SSH (nunca Bind Address público).

## Resolución de problemas

| Síntoma | Comprobación |
|---|---|
| Herramientas `blender` no aparecen en OpenCode | Revisar la entrada en `~/.config/opencode/opencode.jsonc` y reiniciar OpenCode; que `uvx` esté en el PATH del proceso |
| `get_scene_info` falla / timeout | ¿Está Blender abierto y el servidor del addon arrancado (N → MCP for Blender)? Comprobar `ss -ltn | grep 9876` |
| Puerto 9876 ocupado | Solo una instancia de Blender con el servidor; cerrar la otra |
| Aviso «protocol 22 is behind expected 23» | Esperado con addon 2.9; ayuda si algo falla: actualizar addon (arriba) |
| Se lanzó con `blender -b` y no responde | Limitación del addon: usar GUI (o Xvfb, no instalado) |
| Error `spawn uvx ENOENT` | Usar la ruta absoluta de uvx (`which uvx`) en `command` |
