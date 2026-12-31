import { useEffect, useRef, useState } from "react";

import type { DirectorEvent } from "../pet3d/director.js";
import { VoiceApiError } from "../api/client.js";
import { VoiceRecorder, browserVoiceSupported } from "./micController.js";

export type VoiceInputState = "idle" | "recording" | "transcribing";

export type VoiceNoticeCode =
  | "voiceBusy"
  | "voiceUnavailable"
  | "voiceUnsupported"
  | "voiceDenied"
  | "voiceNoMicrophone"
  | "voiceTooLong"
  | "voiceEmpty";

const MAX_RECORDING_MS = 30_000;
const LEVEL_INTERVAL_MS = 100;

export interface UseVoiceInputOptions {
  language: string;
  /** Transcribir el blob (inyectado: el cliente API vive en App). */
  transcribe: (audio: Blob, language: string) => Promise<{ text: string }>;
  onTranscript: (text: string) => void;
  onNotice: (code: VoiceNoticeCode) => void;
  dispatch?: (event: DirectorEvent) => void;
}

function noticeForError(error: unknown): VoiceNoticeCode {
  if (error instanceof VoiceApiError) {
    if (error.code === "voice_busy") return "voiceBusy";
    if (error.code === "voice_unsupported") return "voiceUnsupported";
    if (error.code === "audio_too_long" || error.code === "audio_too_large") {
      return "voiceTooLong";
    }
    return "voiceUnavailable";
  }
  if (error instanceof DOMException) {
    if (error.name === "NotAllowedError") return "voiceDenied";
    if (error.name === "NotFoundError" || error.name === "OverconstrainedError") {
      return "voiceNoMicrophone";
    }
  }
  return "voiceUnavailable";
}

/**
 * Push-to-talk: mantener para grabar (máx. 30 s), soltar para transcribir.
 * La transcripción se entrega editable al composer; nada se envía solo.
 */
export function useVoiceInput(options: UseVoiceInputOptions) {
  const [state, setState] = useState<VoiceInputState>("idle");
  const [supported] = useState(() => browserVoiceSupported());
  const recorderRef = useRef<VoiceRecorder | null>(null);
  const stateRef = useRef<VoiceInputState>("idle");
  const levelTimerRef = useRef<number | null>(null);
  const maxTimerRef = useRef<number | null>(null);
  const optionsRef = useRef(options);
  optionsRef.current = options;

  function setVoiceState(next: VoiceInputState) {
    stateRef.current = next;
    setState(next);
  }

  function clearTimers() {
    if (levelTimerRef.current !== null) {
      window.clearInterval(levelTimerRef.current);
      levelTimerRef.current = null;
    }
    if (maxTimerRef.current !== null) {
      window.clearTimeout(maxTimerRef.current);
      maxTimerRef.current = null;
    }
  }

  async function finish() {
    const recorder = recorderRef.current;
    if (!recorder || stateRef.current !== "recording") return;
    clearTimers();
    const opts = optionsRef.current;
    opts.dispatch?.({ type: "mic_stop" });
    opts.dispatch?.({ type: "transcribing" });
    setVoiceState("transcribing");
    try {
      const blob = await recorder.stop();
      recorderRef.current = null;
      if (blob.size === 0) {
        opts.onNotice("voiceEmpty");
        opts.dispatch?.({ type: "error" });
      } else {
        const result = await opts.transcribe(blob, opts.language);
        const text = result.text.trim();
        if (!text) {
          opts.onNotice("voiceEmpty");
          opts.dispatch?.({ type: "error" });
        } else {
          opts.onTranscript(text);
        }
      }
    } catch (error) {
      recorderRef.current = null;
      opts.onNotice(noticeForError(error));
      opts.dispatch?.({ type: "error" });
    } finally {
      setVoiceState("idle");
    }
  }

  async function start() {
    if (stateRef.current !== "idle" || !browserVoiceSupported()) return;
    const opts = optionsRef.current;
    const recorder = new VoiceRecorder();
    recorderRef.current = recorder;
    try {
      await recorder.start();
    } catch (error) {
      recorderRef.current = null;
      opts.onNotice(noticeForError(error));
      return;
    }
    setVoiceState("recording");
    opts.dispatch?.({ type: "mic_start" });
    levelTimerRef.current = window.setInterval(() => {
      opts.dispatch?.({ type: "mic_level", level: recorder.sampleLevel() });
    }, LEVEL_INTERVAL_MS);
    maxTimerRef.current = window.setTimeout(() => {
      void finish();
    }, MAX_RECORDING_MS);
  }

  function cancel() {
    clearTimers();
    recorderRef.current?.cancel();
    recorderRef.current = null;
    if (stateRef.current !== "idle") {
      optionsRef.current.dispatch?.({ type: "mic_stop" });
      setVoiceState("idle");
    }
  }

  useEffect(() => {
    return () => {
      clearTimers();
      recorderRef.current?.cancel();
      recorderRef.current = null;
    };
    // Solo al desmontar: los timers se limpian en start/finish/cancel.
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, []);

  return { state, supported, start, finish, cancel };
}
