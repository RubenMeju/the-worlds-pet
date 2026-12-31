import { describe, expect, it } from "vitest";
import { PetDirector } from "./director.js";

describe("PetDirector (S4)", () => {
  it("prioriza eventos y respeta el dwell mínimo (sin parpadeo)", () => {
    const director = new PetDirector({ sleepAfterMs: 5_000, minDwellMs: 200 });
    expect(director.dispatch({ type: "focus" }, 0)).toBe("listening");
    // Al perder foco, un estado de menor prioridad espera el dwell mínimo.
    expect(director.dispatch({ type: "blur" }, 50)).toBe("listening");
    expect(director.tick(120)).toBe("listening");
    expect(director.tick(260)).toBe("idle");
  });

  it("send → thinking, response → speaking y speech_done → reacción transitoria", () => {
    const director = new PetDirector({ sleepAfterMs: 5_000, minDwellMs: 100 });
    expect(director.dispatch({ type: "send" }, 0)).toBe("thinking");
    expect(director.dispatch({ type: "response" }, 50)).toBe("speaking");
    expect(
      director.dispatch({ type: "speech_done", action: "learn" }, 100),
    ).toBe("learn");
    // La reacción aprende dura 2,4 s (clip learn_eureka) y luego vuelve a idle.
    expect(director.tick(1_000)).toBe("learn");
    expect(director.tick(2_000)).toBe("learn");
    expect(director.tick(2_500)).toBe("idle");
  });

  it("error tiene prioridad máxima y se limpia al interactuar", () => {
    const director = new PetDirector({ minDwellMs: 50 });
    director.dispatch({ type: "response" }, 0);
    expect(director.dispatch({ type: "error" }, 10)).toBe("error");
    expect(director.tick(5_000)).toBe("error");
    expect(director.dispatch({ type: "interact" }, 6_000)).toBe("idle");
  });

  it("cuidado mapea feed/pet/play a eat/affection/play y vuelve a reposo", () => {
    const director = new PetDirector({ minDwellMs: 50 });
    expect(director.dispatch({ type: "care", action: "feed" }, 0)).toBe("eat");
    expect(director.dispatch({ type: "care", action: "pet" }, 100)).toBe(
      "affection",
    );
    expect(director.dispatch({ type: "care", action: "play" }, 200)).toBe("play");
    expect(director.tick(1_500)).toBe("play");
    expect(director.tick(2_500)).toBe("play");
    expect(director.tick(2_900)).toBe("idle");
  });

  it("se duerme por inactividad y despierta con una interacción", () => {
    const director = new PetDirector({ sleepAfterMs: 1_000, minDwellMs: 100 });
    expect(director.tick(0)).toBe("idle");
    expect(director.tick(1_001)).toBe("sleep");
    expect(director.dispatch({ type: "interact" }, 1_100)).toBe("idle");
    expect(director.dispatch({ type: "idle_timeout" }, 1_200)).toBe("sleep");
  });

  it("cambiar el tiempo de sueño conserva el estado en curso", () => {
    const director = new PetDirector({ sleepAfterMs: 45_000, minDwellMs: 100 });
    expect(director.dispatch({ type: "send" }, 0)).toBe("thinking");
    expect(director.dispatch({ type: "response" }, 50)).toBe("speaking");
    director.setSleepAfterMs(22_000);
    expect(director.tick(100)).toBe("speaking");
    expect(director.tick(21_000)).toBe("speaking");
    director.dispatch({ type: "speech_done", action: "happy" }, 21_100);
    expect(director.tick(21_200)).toBe("happy");
    // El nuevo umbral se mide desde la última interacción, sin resetearla.
    expect(director.tick(22_600)).toBe("happy");
    expect(director.tick(22_800)).toBe("idle");
    expect(director.tick(43_000)).toBe("idle");
    expect(director.tick(43_200)).toBe("sleep");
  });

  it("micrófono/transcripción y cancel funcionan como estados de conversación", () => {
    const director = new PetDirector({ minDwellMs: 100 });
    expect(director.dispatch({ type: "mic_start" }, 0)).toBe("listening");
    expect(director.dispatch({ type: "mic_stop" }, 50)).toBe("listening");
    // Transcribir tiene mayor prioridad que escuchar: entra de inmediato.
    expect(director.dispatch({ type: "transcribing" }, 60)).toBe("thinking");
    expect(director.tick(200)).toBe("thinking");
    expect(director.dispatch({ type: "cancel" }, 300)).toBe("idle");
  });

  it("transcribe_done saca a Meli de pensar en cuanto acaba la transcripción", () => {
    const director = new PetDirector({ minDwellMs: 100 });
    expect(director.dispatch({ type: "mic_start" }, 0)).toBe("listening");
    expect(director.dispatch({ type: "transcribing" }, 50)).toBe("thinking");
    expect(director.dispatch({ type: "transcribe_done" }, 300)).toBe("idle");
    expect(director.tick(400)).toBe("idle");
  });
});
