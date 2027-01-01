import { renderToStaticMarkup } from "react-dom/server";
import { describe, expect, it } from "vitest";
import {
  directionForLanguage,
  interpolate,
  isRtlLanguage,
  locales,
  matchSupportedLanguage,
  pluralCategory,
  resolveUiLocale,
  translate,
} from "./i18n/locales.js";
import { PetViewport } from "./pet3d/PetViewport.js";
import { EXPRESSION_FOR_ACTION, PIP_V9 } from "./pet3d/expressions.js";
import { WishStar } from "./world/WishStar.js";
import { StarFlight } from "./world/StarFlight.js";
import { EnergyDial } from "./components/EnergyDial.js";
import { SoundToggle } from "./components/SoundToggle.js";
import { AppleIcon, CaresIcon, PlayIcon } from "./components/icons.js";

describe("frontend (Fase 1 reconstruida)", () => {
  it("los diccionarios ES y EN tienen las mismas claves", () => {
    expect(Object.keys(locales.en).sort()).toEqual(Object.keys(locales.es).sort());
    expect(locales.es.aiDisclosure).toContain("inteligencia artificial");
    expect(locales.en.aiDisclosure).toContain("artificial intelligence");
  });

  it("PetViewport renderiza el placeholder con props del estado y la acción", () => {
    const html = renderToStaticMarkup(
      <PetViewport
        name="Mascota"
        mood="tranquila"
        energy={100}
        action="learn"
        placeholderNote="Representation provisional"
      />,
    );
    expect(html).toContain("Mascota");
    expect(html).toContain("tranquila");
    expect(html).toContain("100%");
    expect(html).toContain('data-action="learn"');
  });

  it("los locales incluyen los textos de enseñar y preguntar", () => {
    expect(locales.es.teachButton).toBeTruthy();
    expect(locales.en.askButton).toBeTruthy();
    expect(locales.es.outcomeAccepted).toBeTruthy();
  });
});

describe("mundo por fase del día (Sprint 1)", () => {
  it("PetViewport acepta fase y nota transitoria (estrella de deseo)", () => {
    const html = renderToStaticMarkup(
      <PetViewport
        name="Meli"
        mood="curiosa"
        energy={90}
        action="curious"
        phase="dusk"
        transientNote="¡Meli ha visto una estrella fugaz!"
        placeholderNote="Vista provisional"
      />,
    );
    expect(html).toContain("¡Meli ha visto una estrella fugaz!");
  });

  it("WishStar es un botón accesible con su estrella", () => {
    const html = renderToStaticMarkup(
      <WishStar label="Estrella fugaz de Meli" onClick={() => {}} />,
    );
    expect(html).toContain('class="wish-star"');
    expect(html).toContain('aria-label="Estrella fugaz de Meli"');
    expect(html).toContain("wish-star-icon");
  });

  it("los diccionarios incluyen saludos por fase y la estrella de deseo", () => {
    expect(locales.es.greetingDawn).toBeTruthy();
    expect(locales.en.greetingNight).toBeTruthy();
    expect(locales.es.wishStarNote).toBeTruthy();
    expect(locales.en.wishStarLabel).toBeTruthy();
  });

  it("al dormir, PetViewport muestra los Zzz y la píldora de descanso", () => {
    const sleepHtml = renderToStaticMarkup(
      <PetViewport
        name="Meli"
        mood="somnolienta"
        energy={80}
        action="sleep"
        phase="night"
        placeholderNote="Vista provisional"
        sleepingTitle="Estoy descansando…"
        sleepingBody="pero siempre aquí para ti"
      />,
    );
    expect(sleepHtml).toContain('class="pet-sleep-fx"');
    expect(sleepHtml).toContain("pet-zzz");
    expect(sleepHtml).toContain('class="pet-sleep-pill"');
    expect(sleepHtml).toContain("Estoy descansando…");
    expect(sleepHtml).toContain("pero siempre aquí para ti");
    expect(sleepHtml).toContain('class="pet-sleep-badge"');
    expect(sleepHtml).toContain('class="pet-sleep-heart"');
    const idleHtml = renderToStaticMarkup(
      <PetViewport
        name="Meli"
        mood="tranquila"
        energy={80}
        action="idle"
        placeholderNote="Vista provisional"
      />,
    );
    expect(idleHtml).not.toContain("pet-sleep-pill");
    expect(idleHtml).not.toContain("pet-sleep-fx");
  });

  it("los textos de descanso están traducidos en ES y EN", () => {
    expect(locales.es.sleepRestingTitle).toBe("Estoy descansando…");
    expect(locales.es.sleepRestingBody).toBe("pero siempre aquí para ti");
    expect(locales.en.sleepRestingTitle).toBe("I'm resting…");
    expect(locales.en.sleepRestingBody).toBe("but I'm always here for you");
  });
});

describe("materiales de la UI (Sprint 2)", () => {
  it("EnergyDial muestra el valor exacto para lectores de pantalla", () => {
    const html = renderToStaticMarkup(<EnergyDial value={64} label="Energía: 64%" />);
    expect(html).toContain('aria-label="Energía: 64%"');
    expect(html).toContain("energy-dial");
    expect(html).toContain("energy-dial-value");
  });

  it("los cuidados son iconos dibujados, sin emoji del sistema", () => {
    const html = renderToStaticMarkup(
      <>
        <AppleIcon />
        <CaresIcon />
        <PlayIcon />
      </>,
    );
    expect(html).toContain("<svg");
    expect(html).not.toContain("🍎");
    expect(html).not.toContain("🤚");
    expect(html).not.toContain("🎾");
  });

  it("PetViewport enseña la energía con el dial (el % sigue accesible)", () => {
    const html = renderToStaticMarkup(
      <PetViewport
        name="Meli"
        mood="tranquila"
        energy={100}
        action="idle"
        placeholderNote="Vista provisional"
      />,
    );
    expect(html).toContain("energy-dial");
    expect(html).toContain("100%");
  });
});

describe("momentos de cine (Sprint 3)", () => {
  it("StarFlight renderiza la estrellita que viaja hasta Meli", () => {
    const html = renderToStaticMarkup(
      <StarFlight from={{ x: 0, y: 0 }} to={{ x: 100, y: 100 }} />,
    );
    expect(html).toContain('class="star-flight"');
    expect(html).toContain('aria-hidden="true"');
  });
});

describe("sonido del mundo (Sprint 4)", () => {
  it("SoundToggle es un botón con estado y etiqueta accesible", () => {
    const on = renderToStaticMarkup(
      <SoundToggle
        enabled={true}
        title="Silenciar el sonido del mundo"
        stateLabel="Sonido del mundo activado"
        onToggle={() => {}}
      />,
    );
    expect(on).toContain('aria-pressed="true"');
    expect(on).toContain("Sonido del mundo activado");

    const off = renderToStaticMarkup(
      <SoundToggle
        enabled={false}
        title="Activar el sonido del mundo"
        stateLabel="Sonido del mundo silenciado"
        onToggle={() => {}}
      />,
    );
    expect(off).toContain('aria-pressed="false"');
  });

  it("los diccionarios incluyen los textos del sonido", () => {
    expect(locales.es.soundMute).toBeTruthy();
    expect(locales.en.soundUnmute).toBeTruthy();
  });
});

import { AuthNotice } from "./components/AuthNotice.js";
import { ChatTranscript } from "./components/ChatTranscript.js";

describe("ChatTranscript (Sprint 7)", () => {
  it("muestra mensajes de usuario y mascota con chips de estado", () => {
    const html = renderToStaticMarkup(
      <ChatTranscript
        label="Conversación"
        emptyText="Saluda a la mascota"
        messages={[
          { id: 1, role: "user", text: "¿Cuántos corazones tiene un pulpo?" },
          {
            id: 2,
            role: "pet",
            text: "Un pulpo tiene 3 corazones.",
            chip: "Lo recuerda",
          },
        ]}
      />,
    );
    expect(html).toContain("¿Cuántos corazones tiene un pulpo?");
    expect(html).toContain("Un pulpo tiene 3 corazones.");
    expect(html).toContain("Lo recuerda");
    expect(html).toContain('aria-live="polite"');
  });

  it("con la conversación vacía muestra el texto de ayuda, sin mensajes", () => {
    const html = renderToStaticMarkup(
      <ChatTranscript label="Conversación" emptyText="Saluda a la mascota" messages={[]} />,
    );
    expect(html).toContain("Saluda a la mascota");
    expect(html).not.toContain("msg-user");
  });

  it("con el chat vacío y onSuggestion muestra botones de sugerencia", () => {
    const html = renderToStaticMarkup(
      <ChatTranscript
        label="Conversación"
        emptyText="Saluda a la mascota"
        messages={[]}
        suggestionsLabel="Ideas para empezar"
        suggestions={[
          { label: "¿Cuántos corazones tiene un pulpo?", text: "¿Cuántos corazones tiene un pulpo?" },
          {
            label: "Los pulpos tienen tres corazones",
            text: "Hoy te voy a enseñar: los pulpos tienen tres corazones",
          },
        ]}
        onSuggestion={() => {}}
      />,
    );
    expect(html).toContain("transcript-suggestions");
    expect(html).toContain("Ideas para empezar");
    expect(html).toContain("¿Cuántos corazones tiene un pulpo?");
    expect(html).toContain("Los pulpos tienen tres corazones");
    expect(html.match(/<button/g)?.length).toBe(2);
  });

  it("con mensajes las sugerencias no aparecen aunque se pasen", () => {
    const html = renderToStaticMarkup(
      <ChatTranscript
        label="Conversación"
        emptyText="Saluda a la mascota"
        messages={[{ id: 1, role: "user", text: "Hola" }]}
        suggestions={[{ label: "Idea oculta", text: "Idea oculta" }]}
        onSuggestion={() => {}}
      />,
    );
    expect(html).toContain("Hola");
    expect(html).not.toContain("transcript-suggestions");
    expect(html).not.toContain("Idea oculta");
  });

  it("PetViewport es solo Meli: saludo, sin selector de criaturas ni evaluación", () => {
    const html = renderToStaticMarkup(
      <PetViewport
        name="Meli"
        mood="tranquila"
        energy={100}
        action="idle"
        placeholderNote="nota"
        greetingTitle="¡Hola!"
        greetingBody="Soy Meli y juntos vamos a descubrir un mundo increíble."
      />,
    );
    expect(html).toContain("¡Hola!");
    expect(html).toContain("Soy Meli");
    expect(html).not.toContain("creature-picker");
    expect(html).not.toContain("eval-details");
    expect(html).not.toContain("Elige tu mascota");
    expect(html).not.toContain("nimbo.png");
    expect(html).not.toContain("Probar gesto");
    expect(html).not.toContain("view-toggle");
  });

  it("PetViewport en carga muestra una sola mascota y prepara el fundido al 3D", () => {
    const html = renderToStaticMarkup(
      <PetViewport
        name="Meli"
        mood="tranquila"
        energy={100}
        action="idle"
        placeholderNote="Vista 2D de respaldo"
        pet3dLoading="Cargando la mascota 3D…"
      />,
    );
    expect(html).toContain("pet-frame");
    expect(html.match(/pet-body/g)?.length).toBe(1);
    expect(html).toContain("pet-canvas-wrap");
    expect(html).not.toContain("is-ready");
    expect(html).not.toContain("is-leaving");
    expect(html).not.toContain("pet-loading-art");
    expect(html).not.toContain("<img");
    expect(html).toContain("Cargando la mascota 3D…");
    expect(html).not.toContain("Vista 2D de respaldo");
  });

  it("PetViewport acepta el estado confused (duda, distinto de error técnico)", () => {
    const html = renderToStaticMarkup(
      <PetViewport
        name="Meli"
        mood="tranquila"
        energy={100}
        action="confused"
        placeholderNote="nota"
      />,
    );
    expect(html).toContain('data-action="confused"');
    expect(html).not.toContain('data-action="error"');
  });

  it("PetViewport acepta listening y speaking (boca que habla en modo texto)", () => {
    const listening = renderToStaticMarkup(
      <PetViewport
        name="Meli"
        mood="tranquila"
        energy={100}
        action="listening"
        placeholderNote="nota"
      />,
    );
    expect(listening).toContain('data-action="listening"');
    expect(listening).toContain("pet-mouth");

    const speaking = renderToStaticMarkup(
      <PetViewport
        name="Meli"
        mood="tranquila"
        energy={100}
        action="speaking"
        placeholderNote="nota"
      />,
    );
    expect(speaking).toContain('data-action="speaking"');
    expect(speaking).toContain("pet-mouth");
  });

  it("Meli (activo Pip V9) es la única criatura y las expresiones por acción se conservan", () => {
    expect(PIP_V9.id).toBe("pip-v9");
    expect(PIP_V9.label).toBe("Meli");
    expect(PIP_V9.url).toContain("pip-baby-v9-rig.glb");
    expect(PIP_V9.avatar).toContain("pip-v9.png");
    expect(PIP_V9.morphs).toContain("o");
    expect(PIP_V9.morphs).toContain("smile");
    expect(EXPRESSION_FOR_ACTION.learn.open_happy).toBeGreaterThanOrEqual(0.9);
    expect(EXPRESSION_FOR_ACTION.error.frown).toBeGreaterThan(0);
    expect(EXPRESSION_FOR_ACTION.curious.o).toBeGreaterThan(0);
    expect(EXPRESSION_FOR_ACTION.speaking.smile).toBeGreaterThan(0);
    expect(EXPRESSION_FOR_ACTION.idle.perk).toBeUndefined();
  });
});

describe("composer autoexpandible", () => {
  it("clampComposerHeight respeta la altura natural hasta el máximo", () => {
    expect(clampComposerHeight(44)).toBe(44);
    expect(clampComposerHeight(COMPOSER_MAX_HEIGHT_PX)).toBe(COMPOSER_MAX_HEIGHT_PX);
    expect(clampComposerHeight(10_000)).toBe(COMPOSER_MAX_HEIGHT_PX);
    expect(clampComposerHeight(0)).toBe(0);
    expect(clampComposerHeight(-5)).toBe(0);
    expect(clampComposerHeight(Number.NaN)).toBe(0);
    expect(clampComposerHeight(500, 200)).toBe(200);
  });
});

import {
  ApiTimeoutError,
  ApiUnavailableError,
  MESSAGE_TIMEOUT_MS,
  TIMEOUT_MS,
  askTrial,
  deleteAccount,
  deleteMyMemory,
  listConversations,
  listConstellation,
  listMyMemories,
  loginAccount,
  registerAccount,
  sendMessage,
} from "./api/client.js";
import {
  App,
  COMPOSER_MAX_HEIGHT_PX,
  clampComposerHeight,
  routeFromPath,
} from "./App.js";
import { AccountPage } from "./auth/AccountPage.js";
import { SupportPage } from "./billing/SupportPage.js";
import { DeleteAccountForm } from "./auth/DeleteAccountForm.js";
import {
  LoginForm,
  RegisterForm,
  ResetConfirmPage,
  VerifyEmailPage,
  resolveRouteToken,
  takeTokenFromUrl,
} from "./auth/AuthPages.js";

describe("cliente API: errores diferenciados (diagnóstico Sprint 7)", () => {
  const originalFetch = globalThis.fetch;

  it("el timeout del cliente (35 s) supera el timeout de IA configurable del backend", () => {
    expect(TIMEOUT_MS).toBe(35_000);
  });

  it("los mensajes de conversación esperan más que el timeout de extracción de IA (60 s)", () => {
    expect(MESSAGE_TIMEOUT_MS).toBeGreaterThan(60_000);
  });

  it("un 503 ai_unavailable se expone con el mensaje del servidor, no como fallo de conexión", async () => {
    globalThis.fetch = (async (url: string) => {
      if (String(url).endsWith("/api/auth/csrf")) {
        return {
          ok: true,
          status: 200,
          json: async () => ({ csrf_token: "tok-503" }),
        } as unknown as Response;
      }
      return {
        ok: false,
        status: 503,
        json: async () => ({
          error: "ai_unavailable",
          pet_text: "Ahora mismo no puedo pensar con claridad. Inténtalo de nuevo en un rato.",
        }),
      } as unknown as Response;
    }) as typeof fetch;
    try {
      const error = await sendMessage("http://127.0.0.1:8001", "conv-1", {
        content: "Los coches tienen 4 ruedas",
        language: "es",
        idempotency_key: "k-503",
      }).catch((caught: unknown) => caught);
      expect(error).toBeInstanceOf(ApiUnavailableError);
      expect((error as ApiUnavailableError).serverMessage).toContain(
        "no puedo pensar",
      );
    } finally {
      globalThis.fetch = originalFetch;
    }
  });

  it("un aborto por timeout se distingue como ApiTimeoutError", async () => {
    globalThis.fetch = ((url: string, init?: RequestInit) => {
      if (String(url).endsWith("/api/auth/csrf")) {
        return Promise.resolve({
          ok: true,
          status: 200,
          json: async () => ({ csrf_token: "tok-timeout" }),
        } as unknown as Response);
      }
      return new Promise((_resolve, reject) => {
        init?.signal?.addEventListener("abort", () =>
          reject(new DOMException("aborted", "AbortError")),
        );
      });
    }) as unknown as typeof fetch;
    try {
      await expect(
        sendMessage(
          "http://127.0.0.1:8001",
          "conv-1",
          { content: "¿Hola?", language: "es", idempotency_key: "k-timeout" },
          20,
        ),
      ).rejects.toBeInstanceOf(ApiTimeoutError);
    } finally {
      globalThis.fetch = originalFetch;
    }
  });
});

describe("i18n Sprint 3: resolución de idioma de interfaz", () => {
  it("el perfil manda sobre la elección manual y el navegador", () => {
    expect(
      resolveUiLocale({
        profileLanguage: "en",
        manualLanguage: "es",
        browserLanguages: ["es-ES"],
      }),
    ).toBe("en");
  });

  it("sin perfil, la elección manual manda sobre el navegador", () => {
    expect(
      resolveUiLocale({
        profileLanguage: null,
        manualLanguage: "es",
        browserLanguages: ["en-US"],
      }),
    ).toBe("es");
  });

  it("el navegador se recorre en orden y cae a inglés si nada está soportado", () => {
    expect(resolveUiLocale({ browserLanguages: ["fr-FR", "es-MX"] })).toBe("es");
    expect(resolveUiLocale({ browserLanguages: ["fr", "de"] })).toBe("en");
    expect(resolveUiLocale({})).toBe("en");
  });

  it("un perfil no soportado se ignora y se sigue la cascada", () => {
    expect(
      resolveUiLocale({
        profileLanguage: "ja",
        manualLanguage: "es",
        browserLanguages: ["en"],
      }),
    ).toBe("es");
  });

  it("el chino se resuelve por script según la región", () => {
    const supported = ["zh-Hans", "zh-Hant", "en"];
    expect(matchSupportedLanguage("zh-TW", supported)).toBe("zh-Hant");
    expect(matchSupportedLanguage("zh-HK", supported)).toBe("zh-Hant");
    expect(matchSupportedLanguage("zh-SG", supported)).toBe("zh-Hans");
    expect(matchSupportedLanguage("zh", supported)).toBe("zh-Hans");
    expect(matchSupportedLanguage("ZH_hans", supported)).toBe("zh-Hans");
  });

  it("RTL queda preparado para ar/ur y LTR para el resto", () => {
    expect(isRtlLanguage("ar")).toBe(true);
    expect(isRtlLanguage("ur-PK")).toBe(true);
    expect(isRtlLanguage("es")).toBe(false);
    expect(directionForLanguage("ar-EG")).toBe("rtl");
    expect(directionForLanguage("ja")).toBe("ltr");
  });

  it("t() interpola variables y los plurales usan Intl.PluralRules", () => {
    expect(interpolate("Hola {name}, tienes {n}", { name: "pulpo", n: 3 })).toBe(
      "Hola pulpo, tienes 3",
    );
    expect(translate("en", "teachButton")).toBe(locales.en.teachButton);
    expect(pluralCategory("ru", 5)).toBe("many");
    expect(pluralCategory("ar", 2)).toBe("two");
    expect(pluralCategory("en", 1)).toBe("one");
  });
});

describe("auth Sprint 4: pantallas, token y cliente", () => {
  const originalFetch = globalThis.fetch;

  it("takeTokenFromUrl extrae el token y limpia la URL", () => {
    const url = new URL("http://127.0.0.1:5173/verify-email?token=abc123&otro=1");
    const { token, cleanUrl } = takeTokenFromUrl(url);
    expect(token).toBe("abc123");
    expect(cleanUrl).toContain("/verify-email?otro=1");
    expect(cleanUrl).not.toContain("token=");
    expect(takeTokenFromUrl(new URL("http://x.test/login")).token).toBeNull();
  });

  it("resolveRouteToken conserva el token ante el doble efecto de StrictMode", () => {
    // 1ª pasada (dev): lee el token de la URL y la limpia.
    const first = takeTokenFromUrl(new URL("http://x.test/verify-email?token=abc123"));
    let stored = resolveRouteToken(null, first.token);
    expect(stored).toBe("abc123");
    // 2ª pasada (remontaje StrictMode): la URL ya está limpia (token null);
    // el token guardado no debe perderse.
    const second = takeTokenFromUrl(new URL(first.cleanUrl));
    stored = resolveRouteToken(stored, second.token);
    expect(stored).toBe("abc123");
    // Sin token en URL ni guardado, sigue null; un token nuevo en URL manda.
    expect(resolveRouteToken(null, null)).toBeNull();
    expect(resolveRouteToken("viejo", "nuevo")).toBe("nuevo");
  });

  it("sin token, verificar y reset avisan del enlace incompleto en vez de callar", () => {
    const verifyHtml = renderToStaticMarkup(
      <VerifyEmailPage
        apiUrl=""
        strings={locales.es}
        token={null}
        onNavigate={() => {}}
      />,
    );
    expect(verifyHtml).toContain(locales.es.tokenMissing);
    expect(verifyHtml).toContain("disabled");

    const resetHtml = renderToStaticMarkup(
      <ResetConfirmPage
        apiUrl=""
        strings={locales.es}
        token={null}
        onNavigate={() => {}}
      />,
    );
    expect(resetHtml).toContain(locales.es.tokenMissing);
  });

  it("la página de verificación no muestra el token ni lo consume al renderizar", () => {
    const html = renderToStaticMarkup(
      <VerifyEmailPage
        apiUrl="http://127.0.0.1:8001"
        strings={locales.en}
        token="TOKEN-SECRETO-NO-MOSTRAR"
        onNavigate={() => {}}
      />,
    );
    expect(html).toContain("Confirm verification");
    expect(html).not.toContain("TOKEN-SECRETO-NO-MOSTRAR");
  });

  it("registro y login tienen autocomplete correcto", () => {
    const registerHtml = renderToStaticMarkup(
      <RegisterForm
        apiUrl="http://127.0.0.1:8001"
        strings={locales.es}
        uiLanguage="es"
        onNavigate={() => {}}
      />,
    );
    expect(registerHtml).toContain('autoComplete="email"');
    expect(registerHtml).toContain('autoComplete="new-password"');
    expect(registerHtml).toContain('type="email"');
    expect(registerHtml).toContain('type="password"');

    const loginHtml = renderToStaticMarkup(
      <LoginForm
        apiUrl="http://127.0.0.1:8001"
        strings={locales.en}
        onNavigate={() => {}}
        onLoggedIn={() => {}}
      />,
    );
    expect(loginHtml).toContain('autoComplete="current-password"');
    expect(loginHtml).toContain("Forgot your password?");
  });

  it("el selector de idioma y los botones de acceso se renderizan sin esperar a la mascota", () => {
    const html = renderToStaticMarkup(<App />);
    expect(html).toContain("account-bar");
    // El locale inicial en Node depende del entorno: vale ES o EN.
    expect(html).toMatch(/Screen language|Idioma de la pantalla/);
    expect(html).toMatch(/Log in|Iniciar sesión/);
    expect(html).toMatch(/Create account|Crear cuenta/);
  });

  it("sin sesión, el aviso del composer es accionable (mensaje + botones, no solo texto)", () => {
    const html = renderToStaticMarkup(
      <AuthNotice
        message={locales.es.loginRequired}
        actions={[
          { label: locales.es.login, onClick: () => {} },
          { label: locales.es.register, onClick: () => {} },
        ]}
      />,
    );
    expect(html).toContain("auth-notice");
    expect(html).toContain('class="auth-notice-text"');
    expect(html).toContain(locales.es.loginRequired);
    expect(html).toContain("auth-notice-actions");
    expect(html).toContain(locales.es.login);
    expect(html).toContain(locales.es.register);
  });

  it("registerAccount pide CSRF y envía credenciales + cabecera", async () => {
    const seen: Array<{ url: string; init?: RequestInit }> = [];
    globalThis.fetch = (async (url: string, init?: RequestInit) => {
      seen.push({ url, init });
      const payload = String(url).endsWith("/api/auth/csrf")
        ? { csrf_token: "tok-csrf" }
        : { detail: "Registro recibido." };
      return {
        ok: true,
        status: String(url).endsWith("/api/auth/csrf") ? 200 : 202,
        json: async () => payload,
      };
    }) as unknown as typeof fetch;
    try {
      const response = await registerAccount("http://127.0.0.1:8001", {
        email: "nueva@example.com",
        password: "ClaveSegura123!",
        ui_language: "en",
      });
      expect(response.detail).toBe("Registro recibido.");
      expect(seen).toHaveLength(2);
      const postInit = seen[1].init as RequestInit & { credentials?: string; headers?: Record<string, string> };
      expect(postInit.credentials).toBe("include");
      expect(postInit.headers?.["X-CSRFToken"]).toBe("tok-csrf");
      expect(String(postInit.body)).not.toContain("tok-csrf");
    } finally {
      globalThis.fetch = originalFetch;
    }
  });

  it("loginAccount devuelve el perfil y pide CSRF primero", async () => {
    const seenUrls: string[] = [];
    globalThis.fetch = (async (url: string) => {
      seenUrls.push(String(url));
      const payload = String(url).endsWith("/api/auth/csrf")
        ? { csrf_token: "tok-2" }
        : {
            email: "a@example.com",
            email_verified_at: null,
            is_email_verified: false,
            ui_language: "es",
            preferred_content_language: null,
            date_joined: "2026-12-29T00:00:00Z",
          };
      return { ok: true, status: 200, json: async () => payload };
    }) as unknown as typeof fetch;
    try {
      const me = await loginAccount("http://127.0.0.1:8001", {
        email: "a@example.com",
        password: "ClaveSegura123!",
      });
      expect(me.email).toBe("a@example.com");
      expect(seenUrls[0]).toContain("/api/auth/csrf");
      expect(seenUrls[1]).toContain("/api/auth/login");
    } finally {
      globalThis.fetch = originalFetch;
    }
  });
});

describe("conversaciones Sprint 5: cliente y transcript", () => {
  const originalFetch = globalThis.fetch;

  it("sendMessage pide CSRF, envía la clave de idempotencia y credenciales", async () => {
    const seen: Array<{ url: string; init?: RequestInit }> = [];
    globalThis.fetch = (async (url: string, init?: RequestInit) => {
      seen.push({ url: String(url), init });
      const payload = String(url).endsWith("/api/auth/csrf")
        ? { csrf_token: "tok-5" }
        : {
            conversation: {
              id: "conv-1",
              title: "Hola",
              content_language: "es",
              created_at: "2026-12-29T00:00:00Z",
              updated_at: "2026-12-29T00:00:00Z",
              archived_at: null,
            },
            user_message: {
              id: "m1",
              role: "user",
              kind: "ask",
              content: "¿Hola?",
              language: "es",
              outcome: null,
              concept_term: null,
              learned_from_language: null,
              created_at: "2026-12-29T00:00:00Z",
            },
            assistant_message: {
              id: "m2",
              role: "assistant",
              kind: "response",
              content: "No sé qué es eso todavía. ¿Me lo enseñas?",
              language: "es",
              outcome: "unknown",
              concept_term: null,
              learned_from_language: null,
              created_at: "2026-12-29T00:00:00Z",
            },
            replayed: false,
          };
      return { ok: true, status: 200, json: async () => payload };
    }) as unknown as typeof fetch;
    try {
      const result = await sendMessage("http://127.0.0.1:8001", "conv-1", {
        content: "¿Hola?",
        language: "es",
        idempotency_key: "clave-1",
      });
      expect(result.assistant_message.outcome).toBe("unknown");
      const post = seen[1];
      expect(post.url).toContain("/api/conversations/conv-1/messages");
      const init = post.init as RequestInit & { credentials?: string; headers?: Record<string, string> };
      expect(init.credentials).toBe("include");
      expect(init.headers?.["X-CSRFToken"]).toBe("tok-5");
      expect(String(init.body)).toContain('"idempotency_key":"clave-1"');
      // S2b: el composer único no envía `kind`; el backend clasifica la intención.
      expect(String(init.body)).not.toContain('"kind"');
    } finally {
      globalThis.fetch = originalFetch;
    }
  });

  it("askTrial llama a /api/trial/ask con POST y sin CSRF", async () => {
    const seen: Array<{ url: string; init?: RequestInit }> = [];
    globalThis.fetch = (async (url: string, init?: RequestInit) => {
      seen.push({ url: String(url), init });
      return {
        ok: true,
        status: 200,
        json: async () => ({
          status: "unknown",
          pet_text: "No sé todavía.",
          language: "es",
          ai_used: false,
          concept_term: null,
          trial_remaining: 1,
        }),
      };
    }) as unknown as typeof fetch;
    try {
      const result = await askTrial("", {
        question: "¿Qué es un avión?",
        language: "es",
      });
      expect(result.trial_remaining).toBe(1);
      expect(seen[0].url).toBe("/api/trial/ask");
      const init = seen[0].init as RequestInit;
      expect(init.method).toBe("POST");
      expect(init.credentials).toBe("include");
      expect(String(init.body)).toContain("¿Qué es un avión?");
    } finally {
      globalThis.fetch = originalFetch;
    }
  });

  it("listConversations construye la ruta paginada", async () => {
    globalThis.fetch = (async (url: string) => {
      expect(String(url)).toContain("/api/conversations?limit=50&offset=0");
      return { ok: true, status: 200, json: async () => [] };
    }) as unknown as typeof fetch;
    try {
      await expect(listConversations("http://127.0.0.1:8001")).resolves.toEqual([]);
    } finally {
      globalThis.fetch = originalFetch;
    }
  });

  it("listConstellation pide el cielo con idioma y límite (Sprint 5)", async () => {
    globalThis.fetch = (async (url: string) => {
      expect(String(url)).toContain("/api/constellation?limit=300&lang=es");
      return {
        ok: true,
        status: 200,
        json: async () => ({ count: 1, limit: 300, lang: "es", stars: [] }),
      };
    }) as unknown as typeof fetch;
    try {
      const sky = await listConstellation("http://127.0.0.1:8001", "es");
      expect(sky.count).toBe(1);
    } finally {
      globalThis.fetch = originalFetch;
    }
  });

  it("el transcript renderiza mensajes del servidor (ids string, dir auto)", () => {
    const html = renderToStaticMarkup(
      <ChatTranscript
        label="Conversación"
        emptyText="vacío"
        messages={[
          { id: "srv-1", role: "user", text: "Los coches tienen cuatro ruedas" },
          { id: "srv-2", role: "pet", text: "A car has four wheels.", chip: "Lo recuerda" },
        ]}
      />,
    );
    expect(html).toContain("Los coches tienen cuatro ruedas");
    expect(html).toContain('dir="auto"');
    expect(html).toContain("A car has four wheels.");
  });
});

describe("S2a: memoria privada y baja de cuenta (cliente/UI)", () => {
  const originalFetch = globalThis.fetch;

  it("listMyMemories lee lo propio y deleteMyMemory borra con CSRF", async () => {
    const seen: Array<{ url: string; init?: RequestInit }> = [];
    globalThis.fetch = (async (url: string, init?: RequestInit) => {
      seen.push({ url: String(url), init });
      if (String(url).endsWith("/api/auth/csrf")) {
        return { ok: true, status: 200, json: async () => ({ csrf_token: "tok-mem" }) };
      }
      if (init?.method === "DELETE") {
        return { ok: true, status: 204, json: async () => ({}) };
      }
      return {
        ok: true,
        status: 200,
        json: async () => [
          {
            id: "m1",
            entity_key: "pet",
            fact_type: "user.pet.name",
            value_text: "Toby",
            value_language: "es",
            confidence: 0.8,
            created_at: "2026-12-30T00:00:00Z",
            updated_at: "2026-12-30T00:00:00Z",
          },
        ],
      };
    }) as unknown as typeof fetch;
    try {
      const list = await listMyMemories("http://127.0.0.1:8001");
      expect(list[0].value_text).toBe("Toby");
      await deleteMyMemory("http://127.0.0.1:8001", "m1");
      const del = seen.find((entry) => entry.init?.method === "DELETE");
      expect(del?.url).toContain("/api/me/memories/m1");
      expect((del?.init?.headers as Record<string, string>)["X-CSRFToken"]).toBe(
        "tok-mem",
      );
    } finally {
      globalThis.fetch = originalFetch;
    }
  });

  it("deleteAccount envía la contraseña con CSRF a la ruta de baja", async () => {
    const seen: Array<{ url: string; init?: RequestInit }> = [];
    globalThis.fetch = (async (url: string, init?: RequestInit) => {
      seen.push({ url: String(url), init });
      if (String(url).endsWith("/api/auth/csrf")) {
        return { ok: true, status: 200, json: async () => ({ csrf_token: "tok-del" }) };
      }
      return { ok: true, status: 204, json: async () => ({}) };
    }) as unknown as typeof fetch;
    try {
      await deleteAccount("http://127.0.0.1:8001", "ClaveSegura123!");
      const post = seen.find((entry) => entry.url.endsWith("/api/auth/delete-account"));
      expect(post).toBeDefined();
      expect(post?.init?.method).toBe("POST");
      expect(String(post?.init?.body)).toContain("ClaveSegura123!");
      expect((post?.init?.headers as Record<string, string>)["X-CSRFToken"]).toBe(
        "tok-del",
      );
    } finally {
      globalThis.fetch = originalFetch;
    }
  });

  it("DeleteAccountForm pide contraseña y avisa antes de borrar", () => {
    const html = renderToStaticMarkup(
      <DeleteAccountForm
        apiUrl="http://127.0.0.1:8001"
        strings={locales.es}
        onDeleted={() => {}}
      />,
    );
    expect(html).toContain(locales.es.deleteAccountWarning);
    expect(html).toContain('type="password"');
    expect(html).toContain(locales.es.deleteAccountButton);
    expect(html).toContain("disabled");
  });
});

describe("página de cuenta (/account)", () => {
  const profile = {
    email: "meli@example.com",
    email_verified_at: "2026-12-29T00:00:00Z",
    is_email_verified: true,
    ui_language: "es",
    preferred_content_language: "es",
    initiative_level: "balanced",
    date_joined: "2026-12-29T00:00:00Z",
  };
  const baseProps = {
    apiUrl: "http://127.0.0.1:8001",
    strings: locales.es,
    onNavigate: () => {},
    onProfileUpdated: () => {},
    onLogout: () => {},
    onDeleted: () => {},
  };

  it("resuelve /account como ruta propia", () => {
    expect(routeFromPath("/account")).toBe("account");
    expect(routeFromPath("/")).toBe("home");
  });

  it("con sesión muestra la gestión de cuenta y privacidad", () => {
    const html = renderToStaticMarkup(<AccountPage {...baseProps} me={profile} />);
    expect(html).toContain("meli@example.com");
    expect(html).toContain(locales.es.changePasswordTitle);
    expect(html).toContain(locales.es.deleteAccountWarning);
    expect(html).toContain(locales.es.privateMemoriesTitle);
    expect(html).toContain(locales.es.initiativeLabel);
    expect(html).toContain(locales.es.logout);
  });

  it("sin sesión pide iniciar sesión y no muestra los formularios privados", () => {
    const html = renderToStaticMarkup(<AccountPage {...baseProps} me={null} />);
    expect(html).toContain(locales.es.accountLoginRequired);
    expect(html).toContain(locales.es.login);
    expect(html).not.toContain(locales.es.deleteAccountWarning);
    expect(html).not.toContain(locales.es.changePasswordTitle);
    expect(html).not.toContain(locales.es.privateMemoriesTitle);
  });

  it("mientras se resuelve la sesión avisa de que la está comprobando", () => {
    const html = renderToStaticMarkup(
      <AccountPage {...baseProps} me={null} sessionResolving />,
    );
    expect(html).toContain(locales.es.accountCheckingSession);
    expect(html).not.toContain(locales.es.accountLoginRequired);
  });
});

describe("apoyo / monetización F0 (/support)", () => {
  it("resuelve /support como ruta propia", () => {
    expect(routeFromPath("/support")).toBe("support");
  });

  it("explica qué es Meli y muestra los tres niveles sin checkout real", () => {
    const html = renderToStaticMarkup(
      <SupportPage
        strings={locales.es}
        isAuthenticated={false}
        onNavigate={() => {}}
      />,
    );
    expect(html).toContain(locales.es.supportTitle);
    expect(html).toContain(locales.es.supportWhatIsTitle);
    expect(html).toContain(locales.es.supportWhatIsMeli);
    expect(html).toContain(locales.es.supportWhatIsLearn);
    expect(html).toContain(locales.es.supportAvatarAlt);
    expect(html).toContain(locales.es.supportFreeTitle);
    expect(html).toContain(locales.es.supportPatronTitle);
    expect(html).toContain(locales.es.supportFriendTitle);
    expect(html).toContain(locales.es.supportFreeMemory);
    expect(html).toContain(locales.es.supportComingSoonHint);
    expect(html).toContain(locales.es.supportFaqFreeQ);
    expect(html).toContain(locales.es.supportFaqInfluenceQ);
    expect(html).toContain(locales.es.supportFaqWhenQ);
    // Sin checkout real: Mecenas y Amigo son badges «Próximamente», no
    // botones de compra; no hay pasarela ni formulario de pago en el HTML.
    expect(html).toContain("support-soon-badge");
    expect(html).not.toContain("disabled");
    expect(html).not.toContain("stripe");
    expect(html).not.toContain("<form");
  });
});

describe("chat: burbuja de pensando y error con reintento", () => {
  it("muestra la burbuja de Meli escribiendo con puntos y etiqueta", () => {
    const html = renderToStaticMarkup(
      <ChatTranscript
        messages={[{ id: "u1", role: "user", text: "Hola" }]}
        emptyText="vacío"
        label="Conversación"
        pending
        pendingLabel={locales.es.meliThinking}
      />,
    );
    expect(html).toContain("msg-pending");
    expect(html).toContain('role="status"');
    expect(html).toContain(locales.es.meliThinking);
    expect(html).toContain("typing-dots");
  });

  it("pinta la burbuja de error con el botón de reintentar dentro", () => {
    const html = renderToStaticMarkup(
      <ChatTranscript
        messages={[
          { id: "u1", role: "user", text: "Hola" },
          { id: "error-1", role: "pet", text: locales.es.replyFailed, error: true },
        ]}
        emptyText="vacío"
        label="Conversación"
        retryLabel={locales.es.retryInline}
        onRetry={() => {}}
      />,
    );
    expect(html).toContain("msg-error");
    expect(html).toContain(locales.es.replyFailed);
    expect(html).toContain("msg-retry");
    expect(html).toContain(locales.es.retryInline);
  });
});
