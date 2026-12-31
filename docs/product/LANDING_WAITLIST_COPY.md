# Landing + lista de espera — textos y dossier F0 — THE WORLD'S PET

**Versión:** v0.1
**Fecha:** 31 de diciembre de 2026
**Relación:** ejecuta §6 (landing) y §12 de [`SOCIAL_MEDIA_PLAN.md`](./SOCIAL_MEDIA_PLAN.md).
El contenido «Financiación» es el **dossier de F0** que exige
[`FUNDING_AND_LAUNCH_PLAN.md`](./FUNDING_AND_LAUNCH_PLAN.md) §2. Si hay
conflicto, mandan esos documentos.

---

## 0. Decisión previa (P-23): dónde vive

| Opción | Pros | Contras |
|---|---|---|
| **Tally** (o similar) | 10 minutos, lista + formularios gratis, exportable | Dominio de terceros, dependencia externa |
| **GitHub Pages** (página estática propia) | Gratis, en el repo, dominio propio después, sin terceros | Hay que montar/mantener la página; la lista necesita igualmente un form externo |

Recomendación v0.1: **Tally para la lista ya** (más rápido) y GitHub Pages
cuando toque; o directamente Pages + formulario embebido si se prefiere no
depender de nadie. La URL que va en el link-in-bio es la misma en ambos casos.

Privacidad de la lista (obligatorio): se pide **solo el correo electrónico**,
se dice para qué («avisarte cuando abra la beta por invitación»), no se cede a
terceros, y hay forma de borrarse en cada email. Sin tracking (MD-09).

---

## 1. Hero (elegir 1 de 3, coherente con el marco que mejor funcione en G1)

Las tres variantes corresponden a los marcos M1/M2/M3 de
`SOCIAL_MEDIA_PLAN.md` §9. La landing arranca con M1; se cambia solo con
datos.

### Variante M1 — crianza colectiva (recomendida para arrancar)

> **Un mundo. Una mascota.**
>
> Hay una sola criatura digital para toda la humanidad. Nadie la posee. Aprende
> lo que cada persona le enseña, en su idioma, y lo recuerda para todo el que
> se lo pregunte mañana.
>
> **[ Quiero criarla → apúntame a la lista ]**
>
> *Prototipo local en desarrollo · beta futura por invitación · sin spam: solo
> tu email*

### Variante M2 — ignorancia honesta

> **La única criatura digital que admite que no lo sabe.**
>
> Meli no finge ni inventa: si no tiene un conocimiento válido, dice «todavía
> no lo sé — ¿me lo enseñas?». Y lo que se le enseña, se comprueba y se queda
> para siempre en su memoria.

### Variante M3 — memoria global

> **Alguien le enseñó algo en español. Otro alguien se lo preguntó en inglés.
> Y respondió.**
>
> Una única memoria colectiva, independiente del idioma, que pertenece a la
> criatura — no a una empresa de IA.

## 2. Qué es (3 bloques)

**Una sola mascota.** No una por usuario: una identidad, una memoria y una
historia compartidas por todo el mundo. Meli viene de Valo y no tiene dueño:
la cría la comunidad.

**Aprende de verdad, con honestidad.** Le enseñas algo («los pulpos tienen
tres corazones»). Se valida, se comprueba y pasa a su memoria duradera. Al día
siguiente lo recuerda. Si no lo sabe, lo dice — y te lo pide.

**Su memoria no pertenece a una IA.** La IA ayuda a Meli a comprender y
expresarse; el conocimiento vive en la base de datos del proyecto y sobrevive
a cualquier cambio de proveedor o modelo. Nadie puede comprar sus recuerdos.

## 3. La idea en 30 segundos (con vídeo)

[EMBED: demo 60–90 s — enseñar → recargar → preguntar → «lo recuerdo»]

1. **Enséñale** algo que sepas: un dato, una palabra de tu idioma, una
   historia.
2. **Meli lo valida y lo guarda** en su memoria colectiva.
3. **Cualquier otra persona**, hoy o dentro de un año, en otro idioma, se lo
   puede preguntar. Y Meli responderá con lo que tú le enseñaste.

## 4. Estado honesto (sección obligatoria, sin eufemismos)

> **Dónde estamos de verdad:** esto es un **prototipo local** que se desarrolla
> en directo en Twitch. Funciona el ciclo completo: enseñar → validar →
> recordar → responder, en español e inglés, con memoria persistente,
> cuidados y curiosidad propias.
>
> **Todavía no es una beta pública.** Nadie puede usarla desde Internet
> todavía: falta moderación completa, seguridad de acceso y un servidor. No
> prometemos fechas — cuando esté, estará, y las personas de la lista entran
> primero.
>
> El código es público y auditable (source-available), con el estado real de
> cada pieza documentado en el README.

## 5. Por qué no es «otro chatbot»

| Otros | Meli |
|---|---|
| Una mascota/asistente por usuario | Una sola criatura para todos |
| Sabe todo (o lo finge) | Admite lo que no sabe y pide que se lo enseñes |
| La memoria vive en un proveedor de IA | La memoria vive en la base de datos del proyecto |
| Aislada por idioma | Lo enseñado en un idioma se puede preguntar en otro |
| Alguien la posee | Sin dueños: la cría la comunidad |

## 6. Cómo puedes ayudar hoy (sin esperar a la beta)

1. **Enséñale algo ya:** en los comentarios de los vídeos y en el directo de
   los viernes («La chat cría a Meli») — lo mejor del chat se le enseña en
   vivo y queda en su memoria con la historia de quién lo enseñó.
2. **Construye con nosotros:** código, traducciones a los 14 idiomas
   objetivo, ideas y debate sobre cómo debe aprender y crecer. Todo en
   GitHub.
3. **Cuéntalo:** la mascota del mundo solo existe si el mundo se entera.

[GitHub] [Twitch] [X/Twitter]

## 7. Financiación transparente (dossier F0)

> **El plan es simple: financiación → beta cerrada → coste medido → apertura
> gradual.** Nada se abre a Internet sin fondo para sostenerlo con seguridad,
> y **nunca** se financia con deuda ni ahorros personales.

**Qué financiaría exactamente la primera ronda (3 meses de beta cerrada de
10–30 personas) — escenario A del presupuesto F0, precios verificados el
31-12-2026, sin IVA (detalle y fuentes en
[`FUNDING_AND_LAUNCH_PLAN.md`](./FUNDING_AND_LAUNCH_PLAN.md) §2):**

| Concepto | Mensual estimado | Notas |
|---|---|---|
| Servidor/VPS | 9–19 € | 4 vCPU/8 GB con margen para voz local en CPU |
| Dominio y correo (SMTP) | 1 € | .com al año + SMTP gratuito (3.000 correos/mes) |
| Backups y monitorización | 5 € | Snapshot automático + copia externa de 1 TB; monitorización gratis |
| Proveedor de IA | 3–5 € | Modelo «Flash-Lite» con cupo por cuenta y tope global de gasto |
| Colchón (15–20 %) | 3–6 € | Sobre el subtotal |
| **Total 3 meses** | **63–108 € netos** | **Objetivo de la ronda: 150 €** (peor caso con IVA + margen) |

**Qué NO se promete:** no se vende nada hoy; no hay preventa de suscripciones
ni ventajas de por vida; donar no da influencia alguna sobre lo que Meli
aprende, recuerda o decide (siempre una cuenta = una fuente). Los donativos
se abrirán tras la revisión administrativa correspondiente, con el presupuesto
arriba publicado y actualizado.

*La lista de espera es gratuita y no implica pago alguno: beta cerrada futura
por invitación, y las personas de la lista entran primero.*

## 8. FAQ

**¿Cuándo podré usarla?** Cuando exista la beta cerrada por invitación. La
lista de espera es la puerta. No damos fechas: damos estado real, en directo,
cada semana.

**¿Es un chatbot con piel de animal?** No. Un chatbot ya lo sabe todo (o lo
finge). Meli parte de no saber casi nada y solo aprende lo que la comunidad le
enseña y se valida. Su ignorancia honesta es la razón de que valga la pena
enseñarle.

**¿Quién es el dueño de Meli?** Nadie. La cría la comunidad; la memoria
colectiva no tiene propietario y no se puede comprar. En el código, el
proyecto es source-available con términos de uso propios.

**¿Qué pasa con mis datos?** La lista pide solo tu email. La aplicación
tiene memoria privada por usuario con transparencia y borrado. Los datos de
usuario no se publican en GitHub ni se ceden a terceros. Sin tracking ni
publicidad.

**¿Pueden venir menores?** El proyecto se diseña apto para público general,
con moderación y privacidad por delante de la velocidad. La lista no recoge
datos de menores.

**¿Puedo contribuir sin saber programar?** Sí: enseñanzas, traducciones,
ideas sobre su personalidad y su crianza. Los PRs son solo una de las tres
formas de contribuir.

## 9. Versión EN (hero + CTA + una línea por sección)

> **One world. One pet.**
>
> There is exactly one digital creature for all of humanity. Nobody owns her.
> She learns what each person teaches her, in their language — and remembers
> it for whoever asks tomorrow, in any other language.
>
> **[ I want to help raise her → join the list ]**
>
> *Local prototype in development · future invite-only beta · no spam: email only*

One creature for everyone · Honest ignorance: «I don't know yet — will you
teach me?» · Her memory lives in the project's own database, not in an AI
vendor · Teach her today in the comments and on Friday streams · Transparent
funding: 3 months of closed beta, published budget, no pre-sales, donations
buy zero influence.

*(Traducción completa de la landing: candidato ideal para la comunidad de
traducción del repo — ver `docs/i18n/TRANSLATION_STATUS.md`.)*

## 10. Checklist de implementación

- [ ] Decidir plataforma (P-23) y crear la página con estos textos.
- [ ] Subir la demo 60–90 s (vertical para móvil, horizontal para embed).
- [ ] Formulario de lista: solo email + checkbox de consentimiento + aviso de
      baja. Sin campos extra.
- [ ] Imagen social (OG): reutilizar `docs/visual/readme-cover.png`.
- [ ] Enlaces: GitHub · Twitch · X (y redes según se vayan abriendo).
- [ ] Revisar que la sección «Financiación» cuadre con la tabla rellenada del
      `FUNDING_AND_LAUNCH_PLAN.md` antes de publicar nada.
- [ ] URL corta y legible para el link-in-bio.
- [ ] Añadir la URL de la landing al README (bloque «Síguenos») cuando exista
      el handle definitivo (P-24).
