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
import {
  CLAUDE_CREATURES,
  DEFAULT_CLAUDE_CREATURE_ID,
  EXPRESSION_FOR_ACTION,
  creatureById,
} from "./pet3d/expressions.js";

describe("frontend (Fase 1 reconstruida)", () => {
  it("los diccionarios ES y EN tienen las mismas claves", () => {
    expect(Object.keys(locales.en).sort()).toEqual(Object.keys(locales.es).sort());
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

  it("PetViewport incluye el selector temporal de gesto forzado", () => {
    const html = renderToStaticMarkup(
      <PetViewport
        name="Mascota"
        mood="tranquila"
        energy={100}
        action="idle"
        placeholderNote="nota"
        testGestureLabel="Probar gesto"
        gestureAutoLabel="Automático"
        gestureLabels={{ confused: "Confuso" }}
      />,
    );
    expect(html).toContain("Probar gesto");
    expect(html).toContain("Automático");
    expect(html).toContain('value="confused"');
    expect(html).toContain("Confuso");
  });

  it("PetViewport muestra saludo, selector de mascota con avatares y toggle 3D/2D", () => {
    const html = renderToStaticMarkup(
      <PetViewport
        name="Mascota"
        mood="tranquila"
        energy={100}
        action="idle"
        placeholderNote="nota"
        greetingTitle="¡Hola!"
        greetingBody="Soy Mascota y juntos vamos a descubrir un mundo increíble."
        choosePetLabel="Elige tu mascota"
        view3dLabel="Vista 3D"
        view2dLabel="Vista 2D"
      />,
    );
    expect(html).toContain("¡Hola!");
    expect(html).toContain("descubrir un mundo increíble");
    expect(html).toContain("Elige tu mascota");
    for (const file of ["pip-v4.png", "nimbo.png", "lumi.png", "mo.png"]) {
      expect(html).toContain(`/pet/avatars/${file}`);
    }
    expect(html).toContain("Vista 3D");
    expect(html).toContain("Vista 2D");
    expect(html).toContain("creature-picker");
  });

  it("PetViewport acepta el estado confused (duda, distinto de error técnico)", () => {
    const html = renderToStaticMarkup(
      <PetViewport
        name="Mascota"
        mood="tranquila"
        energy={100}
        action="confused"
        placeholderNote="nota"
      />,
    );
    expect(html).toContain('data-action="confused"');
    expect(html).not.toContain('data-action="error"');
  });

  it("PetViewport acepta el estado listening (interacción real de enfoque)", () => {
    const html = renderToStaticMarkup(
      <PetViewport
        name="Mascota"
        mood="tranquila"
        energy={100}
        action="listening"
        placeholderNote="nota"
      />,
    );
    expect(html).toContain('data-action="listening"');
    expect(html).toContain("pet-mouth");
  });

  it("prueba 3D temporal: Pip V4 por defecto, selector conservado y expresiones por acción", () => {
    expect(DEFAULT_CLAUDE_CREATURE_ID).toBe("pip-v4");
    expect(creatureById(DEFAULT_CLAUDE_CREATURE_ID).url).toContain("pip-baby-v4-rig.glb");
    expect(CLAUDE_CREATURES.map((c) => c.id)).toEqual([
      "pip-v4",
      "pip-v3",
      "pip-v2",
      "nimbo",
      "pip",
      "lumi",
      "mo",
    ]);
    expect(EXPRESSION_FOR_ACTION.learn.open_happy).toBe(1);
    expect(EXPRESSION_FOR_ACTION.error.frown).toBeGreaterThan(0);
    expect(EXPRESSION_FOR_ACTION.curious.o).toBeGreaterThan(0);
    expect(EXPRESSION_FOR_ACTION.idle.perk).toBeUndefined();
  });
});

import {
  ApiTimeoutError,
  ApiUnavailableError,
  TIMEOUT_MS,
  askPet,
  listConversations,
  loginAccount,
  registerAccount,
  sendMessage,
  teachPet,
} from "./api/client.js";
import { App } from "./App.js";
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

  it("el timeout del cliente (35 s) supera el timeout de IA configurable del backend (defecto 20 s; demo local 30 s)", () => {
    expect(TIMEOUT_MS).toBe(35_000);
  });

  it("un 503 ai_unavailable se expone con el mensaje del servidor, no como fallo de conexión", async () => {
    globalThis.fetch = (async () =>
      ({
        ok: false,
        status: 503,
        json: async () => ({
          error: "ai_unavailable",
          pet_text: "Ahora mismo no puedo pensar con claridad. Inténtalo de nuevo en un rato.",
        }),
      }) as unknown as Response) as typeof fetch;
    try {
      const error = await teachPet("http://127.0.0.1:8001", {
        text: "Los coches tienen 4 ruedas",
        language: "es",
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
    globalThis.fetch = ((_url: string, init?: RequestInit) =>
      new Promise((_resolve, reject) => {
        init?.signal?.addEventListener("abort", () =>
          reject(new DOMException("aborted", "AbortError")),
        );
      })) as unknown as typeof fetch;
    try {
      await expect(
        askPet("http://127.0.0.1:8001", { question: "¿Hola?", language: "es" }, 20),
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
        kind: "ask",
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
