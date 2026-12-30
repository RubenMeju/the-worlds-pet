# Estado de las traducciones de la documentación

El **español** es el idioma principal y canónico del proyecto (`README.md`,
`CONTRIBUTING.md`, `CODE_OF_CONDUCT.md`). Las traducciones son informativas: si
una traducción difiere de la versión española, prevalece la española (salvo en
los documentos legales, que siguen en inglés y cuya versión inglesa es la
autoritativa).

Los archivos traducidos se nombran con la etiqueta BCP 47 de `TARGET_LANGUAGES`
(`README.<locale>.md`, `CONTRIBUTING.<locale>.md`, `CODE_OF_CONDUCT.<locale>.md`).
Tener la documentación en un idioma **no** implica declarar ese idioma
soportado por la mascota: eso depende de la verificación descrita en
`PROJECT_SPEC.md` §16.

## Estado por idioma

| Locale | Idioma | README | CONTRIBUTING | CODE_OF_CONDUCT | Revisión nativa |
|---|---|---|---|---|---|
| `es` | Español (canónico) | `README.md` | `CONTRIBUTING.md` | `CODE_OF_CONDUCT.md` | — |
| `en` | English | `README.en.md` | `CONTRIBUTING.en.md` | `CODE_OF_CONDUCT.en.md` | Pendiente |
| `zh-Hans` | 简体中文 | `README.zh-Hans.md` | `CONTRIBUTING.zh-Hans.md` | `CODE_OF_CONDUCT.zh-Hans.md` | Pendiente |
| `zh-Hant` | 繁體中文 | `README.zh-Hant.md` | `CONTRIBUTING.zh-Hant.md` | `CODE_OF_CONDUCT.zh-Hant.md` | Pendiente |
| `hi` | हिन्दी | `README.hi.md` | `CONTRIBUTING.hi.md` | `CODE_OF_CONDUCT.hi.md` | Pendiente |
| `ar` | العربية (RTL) | `README.ar.md` | `CONTRIBUTING.ar.md` | `CODE_OF_CONDUCT.ar.md` | Pendiente |
| `fr` | Français | `README.fr.md` | `CONTRIBUTING.fr.md` | `CODE_OF_CONDUCT.fr.md` | Pendiente |
| `bn` | বাংলা | `README.bn.md` | `CONTRIBUTING.bn.md` | `CODE_OF_CONDUCT.bn.md` | Pendiente |
| `pt` | Português | `README.pt.md` | `CONTRIBUTING.pt.md` | `CODE_OF_CONDUCT.pt.md` | Pendiente |
| `ru` | Русский | `README.ru.md` | `CONTRIBUTING.ru.md` | `CODE_OF_CONDUCT.ru.md` | Pendiente |
| `ur` | اردو (RTL) | `README.ur.md` | `CONTRIBUTING.ur.md` | `CODE_OF_CONDUCT.ur.md` | Pendiente |
| `id` | Bahasa Indonesia | `README.id.md` | `CONTRIBUTING.id.md` | `CODE_OF_CONDUCT.id.md` | Pendiente |
| `de` | Deutsch | `README.de.md` | `CONTRIBUTING.de.md` | `CODE_OF_CONDUCT.de.md` | Pendiente |
| `ja` | 日本語 | `README.ja.md` | `CONTRIBUTING.ja.md` | `CODE_OF_CONDUCT.ja.md` | Pendiente |

Las traducciones iniciales son borradores asistidos por IA. Cuando una persona
hablante nativa revise un idioma, cambia «Pendiente» por el nombre o alias de
quien lo revisó y la fecha. Las traducciones del Código de Conducta adaptadas
del Contributor Covenant mantienen su atribución y licencia CC BY 4.0.

## Reglas para traducir y actualizar

1. La fuente de verdad son los tres archivos canónicos en español. Al cambiar
   cualquiera de ellos, actualiza las traducciones afectadas en el mismo PR o
   abre un issue de seguimiento claramente marcado.
2. Mantén intactos: bloques de código, comandos, rutas, identificadores
   técnicos, URLs, diagramas Mermaid (puedes traducir sus etiquetas visibles) y
   los nombres de documentos legales.
3. Mantén la barra de idiomas superior con los 14 enlaces y los nombres nativos
   de los idiomas.
4. En cada traducción enlaza a los archivos localizados de `CONTRIBUTING` y
   `CODE_OF_CONDUCT`; el resto de documentos enlazados permanecen en su versión
   canónica.
5. Añade la nota localizada indicando que el español es la versión canónica.
6. Ejecuta la comprobación antes de abrir el PR:

   ```bash
   python3 scripts/check_docs_i18n.py
   ```

## Glosario breve

- **LA MASCOTA DEL MUNDO / THE WORLD'S PET**: nombre del proyecto.
- **Meli**: nombre de la única mascota.
- **Valo**: mundo de origen de Meli (lore del proyecto).
- **Memoria colectiva**: conocimiento aceptado y compartido por toda la
  comunidad, independiente del idioma.
- **Memoria privada**: hechos que Meli recuerda de una cuenta concreta y que
  solo esa persona puede ver y borrar.
- **Cuidados**: acciones sin IA (alimentar, acariciar, jugar) que cambian
  energía, ánimo y afectividad.
