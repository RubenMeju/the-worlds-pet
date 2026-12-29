import { renderToStaticMarkup } from "react-dom/server";
import { describe, expect, it } from "vitest";
import { locales } from "./i18n/locales.js";
import { PetViewport } from "./pet3d/PetViewport.js";

describe("frontend (Fase 1 reconstruida)", () => {
  it("los diccionarios ES y EN tienen las mismas claves", () => {
    expect(Object.keys(locales.en).sort()).toEqual(Object.keys(locales.es).sort());
  });

  it("PetViewport renderiza el placeholder con props del estado", () => {
    const html = renderToStaticMarkup(
      <PetViewport
        name="Mascota"
        mood="neutral"
        energy={100}
        placeholderNote="Representation provisional"
      />,
    );
    expect(html).toContain("Mascota");
    expect(html).toContain("neutral");
    expect(html).toContain("100%");
  });
});
