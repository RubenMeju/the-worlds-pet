import { renderToStaticMarkup } from "react-dom/server";
import { describe, expect, it } from "vitest";
import { locales } from "./i18n/locales.js";
import { PetViewport } from "./pet3d/PetViewport.js";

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
});

import {
  ApiTimeoutError,
  ApiUnavailableError,
  TIMEOUT_MS,
  askPet,
  teachPet,
} from "./api/client.js";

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
