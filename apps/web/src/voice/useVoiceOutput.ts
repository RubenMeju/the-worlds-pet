import { useEffect, useRef, useState } from "react";

import type { SpeechAudioState } from "../pet3d/speech.js";
import {
  VoiceOutputController,
  type VoiceOutputCallbacks,
} from "./voiceOutput.js";

export interface UseVoiceOutputOptions {
  synthesize: (text: string, language: string, signal: AbortSignal) => Promise<Blob>;
}

/**
 * Salida de voz (S6): posee el controlador y el estado mutable que lee el
 * canvas por frame (`audioStateRef`), sin re-renders por nivel RMS.
 */
export function useVoiceOutput(options: UseVoiceOutputOptions) {
  const audioStateRef = useRef<SpeechAudioState>({ level: null, progress: null });
  const controllerRef = useRef<VoiceOutputController | null>(null);
  const optionsRef = useRef(options);
  optionsRef.current = options;
  const [canReplay, setCanReplay] = useState(false);

  function controller(): VoiceOutputController {
    if (!controllerRef.current) {
      controllerRef.current = new VoiceOutputController(audioStateRef.current, {
        synthesize: (text, language, signal) =>
          optionsRef.current.synthesize(text, language, signal),
      });
    }
    return controllerRef.current;
  }

  function play(text: string, language: string, callbacks: VoiceOutputCallbacks = {}) {
    void controller().play(text, language, {
      ...callbacks,
      onStart: () => {
        setCanReplay(controller().canReplay);
        callbacks.onStart?.();
      },
    });
  }

  /** Reusa los buffers de la última respuesta si el texto coincide. */
  function playSmart(text: string, language: string, callbacks: VoiceOutputCallbacks = {}) {
    const current = controller();
    if (current.canReplay && current.lastPlayText === text) {
      replay(callbacks);
      return;
    }
    play(text, language, callbacks);
  }

  function replay(callbacks: VoiceOutputCallbacks = {}): boolean {
    const played = controller().replay({
      ...callbacks,
      onStart: () => {
        setCanReplay(true);
        callbacks.onStart?.();
      },
    });
    if (played) setCanReplay(true);
    return played;
  }

  function stop() {
    controllerRef.current?.stop();
  }

  function clear() {
    controller().clear();
    setCanReplay(false);
  }

  useEffect(() => {
    return () => {
      controllerRef.current?.stop();
    };
  }, []);

  return { audioStateRef, play, playSmart, stop, clear, replay, canReplay };
}
