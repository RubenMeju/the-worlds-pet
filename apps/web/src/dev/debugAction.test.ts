import { describe, expect, it } from "vitest";
import { PET_ACTIONS } from "../pet3d/actions.js";
import {
  PET_ACTION_LABELS,
  PET_ACTION_OPTIONS,
  debugActionEnabled,
  isPetAction,
  readForcedAction,
  writeForcedAction,
} from "./debugAction.js";

describe("selector de depuración de acciones", () => {
  it("cubre las 13 acciones de PetAction con etiqueta legible", () => {
    expect(PET_ACTIONS).toHaveLength(13);
    expect(PET_ACTION_OPTIONS.map((o) => o.value)).toEqual([...PET_ACTIONS]);
    for (const action of PET_ACTIONS) {
      expect(PET_ACTION_LABELS[action]).toContain(action);
    }
    expect(PET_ACTIONS).toContain("sleep");
  });

  it("se activa en desarrollo o con ?debugAction=1", () => {
    expect(debugActionEnabled(true, "")).toBe(true);
    expect(debugActionEnabled(false, "")).toBe(false);
    expect(debugActionEnabled(false, "?debugAction=1")).toBe(true);
    expect(debugActionEnabled(false, "?action=sleep")).toBe(false);
  });

  it("lee ?action= y rechaza valores desconocidos", () => {
    expect(readForcedAction("")).toBeNull();
    expect(readForcedAction("?action=sleep")).toBe("sleep");
    expect(readForcedAction("?debugAction=1&action=eat")).toBe("eat");
    expect(readForcedAction("?action=dormir")).toBeNull();
    expect(isPetAction("sleep")).toBe(true);
    expect(isPetAction("dormir")).toBe(false);
    expect(isPetAction(null)).toBe(false);
  });

  it("escribe y borra ?action= conservando el resto de parámetros", () => {
    expect(writeForcedAction("/", "", "sleep")).toBe("/?action=sleep");
    expect(writeForcedAction("/", "?debugAction=1", "sleep")).toBe(
      "/?debugAction=1&action=sleep",
    );
    expect(writeForcedAction("/", "?debugAction=1&action=sleep", null)).toBe(
      "/?debugAction=1",
    );
    expect(writeForcedAction("/", "?debugAction=1", null)).toBe("/?debugAction=1");
    // cambiar de acción no duplica el parámetro
    expect(writeForcedAction("/", "?action=sleep", "idle")).toBe("/?action=idle");
  });
});
