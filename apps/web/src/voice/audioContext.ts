/**
 * Contexto WebAudio único para la app (voz + sonido del mundo).
 *
 * Los navegadores limitan el número de `AudioContext` y exigen un gesto
 * para crearlos en marcha: este módulo crea uno solo, perezoso, y lo
 * reanuda en cada gesto que lo necesite. Nada de esto corre en SSR.
 */

let sharedContext: AudioContext | null = null;

export function getSharedAudioContext(): AudioContext | null {
  if (typeof window === "undefined") return null;
  if (sharedContext) return sharedContext;
  const Ctor =
    window.AudioContext ??
    (window as unknown as { webkitAudioContext?: typeof AudioContext })
      .webkitAudioContext;
  if (!Ctor) return null;
  sharedContext = new Ctor();
  return sharedContext;
}

/** Reanuda el contexto compartido (llamar desde un gesto del usuario). */
export function resumeSharedAudioContext(): void {
  const ctx = getSharedAudioContext();
  if (ctx && ctx.state === "suspended") {
    void ctx.resume().catch(() => {});
  }
}
