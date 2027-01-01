import { useEffect, useLayoutEffect, useRef, useState } from "react";
import type { FormEvent } from "react";
import {
  archiveConversation,
  askTrial,
  carePet,
  createConversation,
  deleteConversation,
  fetchHealth,
  fetchMe,
  fetchPet,
  listConversations,
  listMessages,
  logoutAccount,
  sendMessage,
  synthesizeSpeech,
  transcribeAudio,
  updateConversationTitle,
  updateMe,
  ApiRequestError,
} from "./api/client.js";
import type {
  ConversationResponse,
  HealthResponse,
  MeResponse,
  MessageResponse,
  PetState,
} from "./api/types.js";
import {
  LoginForm,
  RegisterForm,
  ResetConfirmPage,
  ResetRequestForm,
  VerifyEmailPage,
  resolveRouteToken,
  takeTokenFromUrl,
} from "./auth/AuthPages.js";
import { AccountPage } from "./auth/AccountPage.js";
import { SupportPage } from "./billing/SupportPage.js";
import { AuthNotice } from "./components/AuthNotice.js";
import { Logo } from "./components/Logo.js";
import { NightSky } from "./components/NightSky.js";
import { AppleIcon, CaresIcon, PlayIcon } from "./components/icons.js";
import { ChatTranscript, type ChatMessage } from "./components/ChatTranscript.js";
import { WishStar } from "./world/WishStar.js";
import {
  useVoiceInput,
  type VoiceNoticeCode,
} from "./voice/useVoiceInput.js";
import { useVoiceOutput } from "./voice/useVoiceOutput.js";
import { StarFlight, type FlightPoint } from "./world/StarFlight.js";
import { usePointerParallax } from "./world/parallax.js";
import { greetingKeyForPhase, useTimeOfDay } from "./world/useTimeOfDay.js";
import { useIntro } from "./world/useIntro.js";
import { ConstellationLayer } from "./world/ConstellationLayer.js";
import { SoundToggle } from "./components/SoundToggle.js";
import {
  readSoundEnabled,
  worldAudio,
  writeSoundEnabled,
} from "./audio/worldAudio.js";
import {
  detectBrowserLanguages,
  directionForLanguage,
  LANGUAGE_NAMES,
  locales,
  readContentLanguage,
  readManualUiLanguage,
  resolveUiLocale,
  SUPPORTED_CONTENT_LANGUAGES,
  SUPPORTED_UI_LANGUAGES,
  writeContentLanguage,
  writeManualUiLanguage,
  type ContentLanguage,
  type UiLocale,
} from "./i18n/locales.js";
import { PetViewport, type PetAction } from "./pet3d/PetViewport.js";
import {
  PET_ACTION_OPTIONS,
  debugActionEnabled,
  isPetAction,
  readForcedAction,
  writeForcedAction,
} from "./dev/debugAction.js";
import { PetDirector, type DirectorEvent } from "./pet3d/director.js";
import { actionForOutcome, personalityBands } from "./pet3d/expressions.js";
import { speechProgress, visibleText } from "./pet3d/speech.js";

// Vacío por defecto = mismo origen (proxy de Vite en dev, reverse proxy en
// prod). Solo se rellena si el frontend se despliega separado de la API.
const API_URL = import.meta.env.VITE_API_URL ?? "";

// Monetización F0: la vista /support es informativa (sin cobro). Visible si
// VITE_MONETIZATION_VIEW_ENABLED=true; sin definir, visible en desarrollo y
// oculta en producción (ver docs/product/MONETIZATION_SPEC.md §6).
const monetizationFlag = import.meta.env.VITE_MONETIZATION_VIEW_ENABLED;
export const MONETIZATION_VIEW_ENABLED =
  monetizationFlag === "true" ||
  (import.meta.env.DEV && monetizationFlag !== "false");

// Laboratorio de voz (provisional, solo desarrollo): permite escuchar los
// presets `apps/voice/voices/lab/` desde la cabecera. No se publica.
const VOICE_LAB_ENABLED = import.meta.env.DEV;
const VOICE_LAB_STORAGE_KEY = "worldspet.voiceLabPreset";
const VOICE_LAB_PRESETS = [
  { id: "meli-v1", label: "Actual (meli-v1)" },
  { id: "Z1_peluche", label: "Z1 Peluche (ref)" },
  { id: "Z1b_suave", label: "Z1b Suave" },
  { id: "Z1c_mezcla", label: "Z1c Mezcla" },
  { id: "Z1d_castellano", label: "Z1d Castellano" },
] as const;
const VOICE_LAB_SAMPLES: Record<ContentLanguage, string> = {
  es: "¡Hola! Soy Meli. Así suena mi voz ahora. ¿Te gusta?",
  en: "Hi! I am Meli. This is how my voice sounds now. Do you like it?",
};

const TRAIT_KEYS = [
  "curiosity",
  "sociability",
  "humor",
  "courage",
  "affection",
  "patience",
] as const;

type MoodKey = "moodNeutral" | "moodHappy" | "moodCurious" | "moodSleepy" | "moodSad";

const MOOD_KEYS: Record<string, MoodKey> = {
  neutral: "moodNeutral",
  happy: "moodHappy",
  curious: "moodCurious",
  sleepy: "moodSleepy",
  sad: "moodSad",
};

// useLayoutEffect avisa en render estático (los tests usan
// renderToStaticMarkup): alias isomórfico para lo que debe pintar antes
// del primer frame, como la fase del día en <html>.
const useIsoLayoutEffect = typeof window !== "undefined" ? useLayoutEffect : useEffect;

function asContentLanguage(value: string | null | undefined): ContentLanguage | null {
  return value && (SUPPORTED_CONTENT_LANGUAGES as readonly string[]).includes(value)
    ? (value as ContentLanguage)
    : null;
}

// Ruta por pathname (sin router nuevo): home | account | support | login |
// register | verify | reset-request | reset-confirm.
export type RouteName =
  | "home"
  | "account"
  | "support"
  | "login"
  | "register"
  | "verify"
  | "reset-request"
  | "reset-confirm";

export function routeFromPath(pathname: string): RouteName {
  if (pathname === "/account") return "account";
  if (pathname === "/support") return "support";
  if (pathname === "/login") return "login";
  if (pathname === "/register") return "register";
  if (pathname === "/verify-email") return "verify";
  if (pathname === "/password-reset") return "reset-request";
  if (pathname === "/reset-password") return "reset-confirm";
  return "home";
}

// Pantallas de acceso de una sola tarjeta: su layout (centrado vertical bajo
// el header) lo marca la clase `app-auth` en el <main>.
function isAuthRoute(route: RouteName): boolean {
  return (
    route === "login" ||
    route === "register" ||
    route === "verify" ||
    route === "reset-request" ||
    route === "reset-confirm"
  );
}

/** Alto máximo del composer autoexpandible (9rem en CSS: 144px a 16px raíz). */
export const COMPOSER_MAX_HEIGHT_PX = 144;

/** Altura en px para el textarea: la natural, recortada al máximo. */
export function clampComposerHeight(
  scrollHeight: number,
  max: number = COMPOSER_MAX_HEIGHT_PX,
): number {
  if (!Number.isFinite(scrollHeight) || scrollHeight <= 0) return 0;
  return Math.min(scrollHeight, max);
}

export function App() {
  // Idioma de interfaz: perfil (si hay sesión) > manual guardado > navegador
  // > inglés. El estado inicial es la rama anónima; el perfil se aplica al
  // resolver /me en el efecto de montaje (Sprint 3).
  const [locale, setLocale] = useState<UiLocale>(() =>
    resolveUiLocale({
      manualLanguage: readManualUiLanguage(),
      browserLanguages: detectBrowserLanguages(),
    }),
  );
  const strings = locales[locale];
  // Idioma de contenido (enseñar/preguntar): independiente del de interfaz.
  // Arranca del último usado en este navegador o del de interfaz, y solo lo
  // sigue si la persona no lo ha elegido a mano en esta sesión.
  const [contentLanguage, setContentLanguage] = useState<ContentLanguage>(
    () => asContentLanguage(readContentLanguage()) ?? locale,
  );
  const contentTouchedRef = useRef(false);
  const [me, setMe] = useState<MeResponse | null>(null);
  const [sessionResolving, setSessionResolving] = useState(true);
  const isAuthenticated = me !== null;

  // Ruta por pathname. El token de URL se lee una vez al montar y se limpia
  // de la barra de direcciones (vive solo en memoria).
  const [route, setRoute] = useState<RouteName>(() =>
    typeof window === "undefined" ? "home" : routeFromPath(window.location.pathname),
  );
  const [routeToken, setRouteToken] = useState<string | null>(null);

  function navigate(path: string) {
    if (typeof window !== "undefined") window.history.pushState({}, "", path);
    setRoute(routeFromPath(path));
    if (!path.startsWith("/verify-email") && !path.startsWith("/reset-password")) {
      setRouteToken(null);
    }
  }
  const [health, setHealth] = useState<HealthResponse | null>(null);
  const [pet, setPet] = useState<PetState | null>(null);
  const [failed, setFailed] = useState(false);
  const [action, setAction] = useState<PetAction>("idle");
  // Depuración (solo dev o `?debugAction=1`): fuerza una acción visible sin
  // esperar al director y la refleja en `?action=` para recargar cómodo.
  const debugActionsEnabled =
    typeof window !== "undefined" &&
    debugActionEnabled(import.meta.env.DEV, window.location.search);
  const [debugAction, setDebugAction] = useState<PetAction | null>(() => {
    if (typeof window === "undefined") return null;
    return debugActionEnabled(import.meta.env.DEV, window.location.search)
      ? readForcedAction(window.location.search)
      : null;
  });
  const shownAction = debugAction ?? action;
  const [composerText, setComposerText] = useState("");
  const composerRef = useRef<HTMLTextAreaElement | null>(null);
  const [busy, setBusy] = useState(false);
  const [messages, setMessages] = useState<ChatMessage[]>([]);
  // S1: habla estimada de la respuesta recién recibida (modo texto).
  // Mientras `speaking` está activo, la boca de Meli se mueve, el texto del
  // mensaje se revela progresivamente y al terminar pasa al gesto del outcome.
  const [speaking, setSpeaking] = useState<{
    id: string | number;
    text: string;
    outcome: string | null;
    voice: boolean;
    language: string;
  } | null>(null);
  const [revealed, setRevealed] = useState<number | null>(null);
  // Historial privado (Sprint 5): la autoridad es el servidor; localStorage
  // solo recuerda qué conversación estaba activa (nunca mensajes).
  const [conversations, setConversations] = useState<ConversationResponse[]>([]);
  const [activeConversationId, setActiveConversationId] = useState<string | null>(null);
  const [hasOlderMessages, setHasOlderMessages] = useState(false);
  type SendAttempt = {
    key: string;
    conversationId: string | null;
    content: string;
    language: ContentLanguage;
  };
  const [pendingAttempt, setPendingAttempt] = useState<SendAttempt | null>(null);
  // Prueba sin cuenta (v0.7): solo si el backend la habilita y no se agotó.
  const [trialExhausted, setTrialExhausted] = useState(false);
  const trialEnabled = me === null && pet?.trial_ask_enabled === true;
  const canWrite = me !== null || (trialEnabled && !trialExhausted);
  const [careBusy, setCareBusy] = useState(false);
  const [voiceNoticeCode, setVoiceNoticeCode] = useState<VoiceNoticeCode | null>(null);
  // Voz S5: push-to-talk → transcripción editable en el borrador (sin autoenvío).
  const voiceInput = useVoiceInput({
    language: contentLanguage,
    transcribe: (audio, language, signal) =>
      transcribeAudio(API_URL, audio, language, signal),
    onTranscript: (text) => {
      setVoiceNoticeCode(null);
      setComposerText((current) =>
        current.trim() ? `${current.replace(/\s+$/u, "")} ${text}` : text,
      );
      requestAnimationFrame(() => composerRef.current?.focus());
    },
    onNotice: (code) => setVoiceNoticeCode(code),
    dispatch: (event) => dispatchDirector(event),
  });
  // Voz S6: salida TTS por cuenta (apagada por defecto; viene en /me).
  const [voiceEnabled, setVoiceEnabled] = useState(false);
  // Selector de voz de laboratorio (provisional): persistencia local.
  const [voiceLabPreset, setVoiceLabPreset] = useState<string>(() => {
    if (!VOICE_LAB_ENABLED || typeof window === "undefined") return "meli-v1";
    try {
      const saved = window.localStorage.getItem(VOICE_LAB_STORAGE_KEY);
      return VOICE_LAB_PRESETS.some((preset) => preset.id === saved)
        ? (saved as string)
        : "meli-v1";
    } catch {
      return "meli-v1";
    }
  });
  const voiceLabAudioRef = useRef<HTMLAudioElement | null>(null);
  const [lastSpoken, setLastSpoken] = useState<{
    id: string | number;
    text: string;
    outcome: string | null;
    language: string;
  } | null>(null);
  const voiceOutput = useVoiceOutput({
    synthesize: (text, language, signal) =>
      synthesizeSpeech(
        API_URL,
        text,
        language,
        signal,
        VOICE_LAB_ENABLED && voiceLabPreset !== "meli-v1"
          ? voiceLabPreset
          : undefined,
      ),
  });
  useEffect(() => {
    setVoiceEnabled(Boolean(me?.voice_output_enabled));
  }, [me?.email, me?.voice_output_enabled]);

  function handleVoiceLabPresetChange(next: string) {
    setVoiceLabPreset(next);
    voiceLabAudioRef.current?.pause();
    voiceLabAudioRef.current = null;
    try {
      window.localStorage.setItem(VOICE_LAB_STORAGE_KEY, next);
    } catch {
      // Sin almacenamiento local: el preset dura solo la sesión.
    }
    voiceOutput.clear();
  }

  async function handleVoiceLabPreview() {
    if (!VOICE_LAB_ENABLED) return;
    voiceLabAudioRef.current?.pause();
    voiceLabAudioRef.current = null;
    voiceOutput.stop();
    try {
      const preset = voiceLabPreset === "meli-v1" ? undefined : voiceLabPreset;
      const blob = await synthesizeSpeech(
        API_URL,
        VOICE_LAB_SAMPLES[contentLanguage],
        contentLanguage,
        undefined,
        preset,
      );
      const url = URL.createObjectURL(blob);
      const audio = new Audio(url);
      voiceLabAudioRef.current = audio;
      const cleanup = () => URL.revokeObjectURL(url);
      audio.addEventListener("ended", cleanup, { once: true });
      audio.addEventListener("error", cleanup, { once: true });
      await audio.play();
    } catch {
      setVoiceNoticeCode("voiceUnavailable");
    }
  }

  function startPushToTalk() {
    if (speaking) return;
    void voiceInput.start();
  }

  async function handleVoiceOutputToggle() {
    if (!me) return;
    const next = !voiceEnabled;
    setVoiceEnabled(next);
    try {
      const updated = await updateMe(API_URL, { voice_output_enabled: next });
      setMe(updated);
      setVoiceEnabled(Boolean(updated.voice_output_enabled));
    } catch {
      setVoiceEnabled(!next);
      setVoiceNoticeCode("voiceUnavailable");
    }
  }
  const directorRef = useRef<PetDirector | null>(null);
  if (!directorRef.current) {
    directorRef.current = new PetDirector({ sleepAfterMs: 45_000, minDwellMs: 250 });
  }

  // Guion de luz del mundo (Sprint 1): la fase del día vive en
  // <html data-phase> y la consumen el cielo (CSS), el rig de luces del
  // canvas y los comportamientos por fase. De noche Meli se duerme antes
  // si la dejas sola (nunca bloquea la interacción).
  const phase = useTimeOfDay();
  usePointerParallax();
  useIsoLayoutEffect(() => {
    document.documentElement.dataset.phase = phase;
  }, [phase]);
  useEffect(() => {
    directorRef.current?.setSleepAfterMs(phase === "night" ? 22_000 : 45_000);
  }, [phase]);

  // Estrella de deseo (Sprint 1): clic → curiosidad de Meli + nota breve.
  const [wishNote, setWishNote] = useState<string | null>(null);
  const wishNoteTimer = useRef<number | null>(null);

  // Plano de establecimiento (Sprint 3): la stage vive en <html data-intro>
  // y la coreografía completa es CSS (velo → cielo → Meli → paneles).
  const intro = useIntro();
  useIsoLayoutEffect(() => {
    const root = document.documentElement;
    if (intro.stage === "done") delete root.dataset.intro;
    else root.dataset.intro = intro.stage;
  }, [intro.stage]);

  // Vuelo del mensaje (Sprint 3): estrellita del compositor a Meli.
  const sendButtonRef = useRef<HTMLButtonElement>(null);
  const [starFlight, setStarFlight] = useState<{
    key: string;
    from: FlightPoint;
    to: FlightPoint;
  } | null>(null);

  // Sonido del mundo (Sprint 4): off por defecto; el primer clic (gesto)
  // habilita el AudioContext. Los grillos siguen la fase del día.
  const [soundOn, setSoundOn] = useState<boolean>(readSoundEnabled);
  useEffect(() => {
    worldAudio.setPhase(phase);
  }, [phase]);
  useEffect(() => {
    if (soundOn) worldAudio.enable();
    else worldAudio.disable();
  }, [soundOn]);

  function handleSoundToggle() {
    const next = !soundOn;
    setSoundOn(next);
    writeSoundEnabled(next);
  }

  function launchStarFlight() {
    if (typeof window === "undefined") return;
    if (window.matchMedia("(prefers-reduced-motion: reduce)").matches) return;
    const send = sendButtonRef.current?.getBoundingClientRect();
    const pet =
      document.querySelector<HTMLElement>(".pet-roam-actor")?.getBoundingClientRect() ??
      document.querySelector<HTMLElement>(".pet-home-anchor")?.getBoundingClientRect();
    if (!send || !pet) return;
    setStarFlight({
      key: `flight-${Date.now()}`,
      from: { x: send.left + send.width / 2, y: send.top + send.height / 2 },
      to: { x: pet.left + pet.width / 2, y: pet.top + pet.height * 0.45 },
    });
  }

  function handleWishStar() {
    dispatchDirector({ type: "interact" });
    dispatchDirector({ type: "reaction", action: "curious" });
    setWishNote(strings.wishStarNote);
    if (wishNoteTimer.current != null) window.clearTimeout(wishNoteTimer.current);
    wishNoteTimer.current = window.setTimeout(() => setWishNote(null), 2800);
  }

  useEffect(
    () => () => {
      if (wishNoteTimer.current != null) window.clearTimeout(wishNoteTimer.current);
    },
    [],
  );

  function dispatchDirector(event: DirectorEvent) {
    const director = directorRef.current;
    if (!director) return;
    const now = typeof performance !== "undefined" ? performance.now() : Date.now();
    setAction(director.dispatch(event, now));
  }

  function handleDebugActionChange(value: string) {
    const next = isPetAction(value) ? value : null;
    setDebugAction(next);
    if (typeof window !== "undefined") {
      const url = writeForcedAction(window.location.pathname, window.location.search, next);
      window.history.replaceState(window.history.state, "", url);
    }
  }

  useEffect(() => {
    const id = window.setInterval(() => {
      const director = directorRef.current;
      if (!director) return;
      const now = typeof performance !== "undefined" ? performance.now() : Date.now();
      const next = director.tick(now);
      setAction((current) => (current === next ? current : next));
    }, 250);
    return () => window.clearInterval(id);
  }, []);

  useEffect(() => {
    const wake = () => dispatchDirector({ type: "interact" });
    window.addEventListener("pointerdown", wake, { passive: true });
    window.addEventListener("keydown", wake);
    return () => {
      window.removeEventListener("pointerdown", wake);
      window.removeEventListener("keydown", wake);
    };
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, []);

  // Composer autoexpandible: la altura sigue al contenido hasta el máximo,
  // a partir del cual el textarea hace su propio scroll vertical.
  useEffect(() => {
    const el = composerRef.current;
    if (!el) return;
    el.style.height = "auto";
    const natural = el.scrollHeight;
    el.style.height = `${clampComposerHeight(natural)}px`;
    el.style.overflowY = natural > COMPOSER_MAX_HEIGHT_PX ? "auto" : "hidden";
  }, [composerText]);

  function applySuggestion(text: string) {
    setComposerText(text);
    const el = composerRef.current;
    if (!el) return;
    el.focus();
    if (typeof requestAnimationFrame === "function") {
      requestAnimationFrame(() => {
        try {
          el.setSelectionRange(text.length, text.length);
        } catch {
          // Textarea desmontado o sin selección soportada: basta el foco.
        }
      });
    }
  }

  useEffect(() => {
    document.documentElement.lang = locale;
    document.documentElement.dir = directionForLanguage(locale);
  }, [locale]);

  /**
   * Aplica la resolución de idioma desde un perfil (montaje y tras login):
   * perfil > manual de este navegador > detección; si el perfil no tenía
   * idioma, el resuelto se guarda en el perfil (promoción).
   */
  function applyProfileResolution(profile: MeResponse) {
    setMe(profile);
    const resolved = resolveUiLocale({
      profileLanguage: profile.ui_language,
      manualLanguage: readManualUiLanguage(),
      browserLanguages: detectBrowserLanguages(),
    });
    setLocale(resolved);
    const preferredContent = asContentLanguage(profile.preferred_content_language);
    if (preferredContent) {
      setContentLanguage(preferredContent);
      contentTouchedRef.current = true;
    } else if (!contentTouchedRef.current) {
      setContentLanguage(resolved);
    }
    if (!profile.ui_language) {
      void updateMe(API_URL, { ui_language: resolved }).catch(() => {});
    }
  }

  useEffect(() => {
    let cancelled = false;
    void (async () => {
      try {
        const profile = await fetchMe(API_URL);
        if (!cancelled) applyProfileResolution(profile);
      } catch {
        // Anónimo (403) o sin conexión con auth: manda lo resuelto en local.
      } finally {
        if (!cancelled) setSessionResolving(false);
      }
    })();
    return () => {
      cancelled = true;
    };
    // Solo al montar: applyProfileResolution lee el estado inicial.
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, []);

  useEffect(() => {
    // /support oculta por feature flag: vuelve a la home sin dejar URL muerta.
    if (route === "support" && !MONETIZATION_VIEW_ENABLED) navigate("/");
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [route]);

  useEffect(() => {
    if (route !== "verify" && route !== "reset-confirm") return;
    if (typeof window === "undefined") return;
    const { token, cleanUrl } = takeTokenFromUrl(new URL(window.location.href));
    // Idempotente ante StrictMode (doble efecto en dev): la primera pasada
    // limpia el token de la URL; la segunda no debe borrar el guardado.
    setRouteToken((stored) => resolveRouteToken(stored, token));
    if (cleanUrl !== window.location.href) {
      window.history.replaceState({}, "", cleanUrl);
    }
  }, [route]);

  useEffect(() => {
    function onPop() {
      setRoute(routeFromPath(window.location.pathname));
    }
    window.addEventListener("popstate", onPop);
    return () => window.removeEventListener("popstate", onPop);
  }, []);

  function clearAccountState() {
    voiceInput.cancel();
    setVoiceNoticeCode(null);
    setMe(null);
    setConversations([]);
    setActiveConversationId(null);
    setMessages([]);
    stopSpeaking();
    setPendingAttempt(null);
    setTrialExhausted(false);
    if (typeof window !== "undefined") {
      window.localStorage.removeItem("worldpet.active-conversation");
    }
    contentTouchedRef.current = false;
    const storedContent = asContentLanguage(readContentLanguage());
    const resolved = resolveUiLocale({
      manualLanguage: readManualUiLanguage(),
      browserLanguages: detectBrowserLanguages(),
    });
    setLocale(resolved);
    setContentLanguage(storedContent ?? resolved);
    navigate("/");
  }

  async function handleLogout() {
    try {
      await logoutAccount(API_URL);
    } catch {
      // Aunque falle la llamada, la UI vuelve a anónima en este navegador.
    }
    clearAccountState();
  }

  function handleUiLanguageChange(next: UiLocale) {
    setLocale(next);
    if (!contentTouchedRef.current) setContentLanguage(next);
    if (isAuthenticated) {
      // No se escribe la preferencia manual anónima: el perfil es la verdad
      // de esta cuenta y no debe contaminar al próximo visitante anónimo.
      void updateMe(API_URL, { ui_language: next }).catch(() => {});
    } else {
      writeManualUiLanguage(next);
    }
  }

  function handleContentLanguageChange(next: ContentLanguage) {
    contentTouchedRef.current = true;
    setContentLanguage(next);
    writeContentLanguage(next);
    if (isAuthenticated) {
      void updateMe(API_URL, { preferred_content_language: next }).catch(() => {});
    }
  }

  useEffect(() => {
    let cancelled = false;
    async function load() {
      try {
        const [healthJson, petJson] = await Promise.all([
          fetchHealth(API_URL),
          fetchPet(API_URL),
        ]);
        if (cancelled) return;
        setHealth(healthJson);
        setPet(petJson);
      } catch {
        if (!cancelled) setFailed(true);
      }
    }
    void load();
    return () => {
      cancelled = true;
    };
  }, []);

  function stopSpeaking() {
    voiceOutput.stop();
    setSpeaking(null);
    setRevealed(null);
    dispatchDirector({ type: "cancel" });
  }

  function startSpeaking(
    messageId: string | number,
    text: string,
    outcome: string | null,
    voice = false,
    language = "es",
  ) {
    const total = Array.from(text).length;
    setLastSpoken({ id: messageId, text, outcome, language });
    const reducedMotion =
      typeof window !== "undefined" &&
      typeof window.matchMedia === "function" &&
      window.matchMedia("(prefers-reduced-motion: reduce)").matches;
    if (total === 0) {
      stopSpeaking();
      dispatchDirector({ type: "response" });
      dispatchDirector({ type: "speech_done", action: actionForOutcome(outcome) });
      return;
    }
    if (reducedMotion && !voice) {
      // Movimiento reducido: sin boca animada ni revelado lento; gesto directo.
      stopSpeaking();
      dispatchDirector({ type: "response" });
      dispatchDirector({ type: "speech_done", action: actionForOutcome(outcome) });
      return;
    }
    setRevealed(0);
    setSpeaking({ id: messageId, text, outcome, voice, language });
    dispatchDirector({ type: "response" });
  }

  useEffect(() => {
    if (!speaking) return;
    if (speaking.voice) {
      // Con audio real manda el progreso del reproductor; sin él, el efecto
      // de abajo (reloj estimado) vuelve al degradar `voice` a false.
      let cancelled = false;
      const total = Math.max(1, Array.from(speaking.text).length);
      voiceOutput.playSmart(speaking.text, speaking.language, {
        onStart: () => {
          if (!cancelled) dispatchDirector({ type: "audio_start" });
        },
        onProgress: (progress) => {
          if (!cancelled) setRevealed(Math.floor(progress * total));
        },
        onEnd: () => {
          if (cancelled) return;
          setSpeaking(null);
          setRevealed(null);
          dispatchDirector({
            type: "speech_done",
            action: actionForOutcome(speaking.outcome),
          });
        },
        onError: () => {
          if (cancelled) return;
          setVoiceNoticeCode("voiceUnavailable");
          setSpeaking({ ...speaking, voice: false });
        },
      });
      return () => {
        cancelled = true;
        voiceOutput.stop();
      };
    }
    let raf = 0;
    const startedAt = performance.now();
    const tick = (now: number) => {
      const progress = speechProgress(speaking.text, now - startedAt);
      setRevealed(progress.revealed);
      if (progress.done) {
        setSpeaking(null);
        setRevealed(null);
        dispatchDirector({
          type: "speech_done",
          action: actionForOutcome(speaking.outcome),
        });
        return;
      }
      raf = requestAnimationFrame(tick);
    };
    raf = requestAnimationFrame(tick);
    return () => cancelAnimationFrame(raf);
  }, [speaking]);

  function chipForOutcome(_outcome: string | null | undefined): string | undefined {
    // La conversación no muestra etiquetas técnicas de estado: Meli responde
    // como una criatura; los estados siguen disponibles en la API/memoria.
    return undefined;
  }

  function messageDisplayText(message: MessageResponse): string {
    const followUp = message.follow_up_question?.trim();
    return followUp ? `${message.content}\n\n${followUp}` : message.content;
  }

  function toChatMessage(message: MessageResponse): ChatMessage {
    return {
      id: message.id,
      role: message.role === "user" ? "user" : "pet",
      text: messageDisplayText(message),
      chip: chipForOutcome(message.outcome),
    };
  }

  async function loadMessages(conversationId: string, offset = 0) {
    const page = await listMessages(API_URL, conversationId, 100, offset);
    setHasOlderMessages(page.length === 100);
    setMessages((current) =>
      offset === 0 ? page.map(toChatMessage) : [...page.map(toChatMessage), ...current],
    );
    return page;
  }

  async function refreshConversations(preferredId?: string | null) {
    const list = await listConversations(API_URL);
    setConversations(list);
    const stored =
      typeof window !== "undefined"
        ? window.localStorage.getItem("worldpet.active-conversation")
        : null;
    const desired = preferredId ?? stored ?? undefined;
    const chosen =
      list.find((c) => c.id === desired)?.id ?? list[0]?.id ?? null;
    setActiveConversationId(chosen);
    if (typeof window !== "undefined") {
      if (chosen) window.localStorage.setItem("worldpet.active-conversation", chosen);
      else window.localStorage.removeItem("worldpet.active-conversation");
    }
    setMessages([]);
    setHasOlderMessages(false);
    stopSpeaking();
    setPendingAttempt(null);
    if (chosen) await loadMessages(chosen, 0);
    return chosen;
  }

  useEffect(() => {
    if (!me) return;
    void refreshConversations().catch(() => {});
    // Solo al cambiar de cuenta (login/montaje con sesión).
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [me?.email]);

  async function selectConversation(id: string) {
    voiceInput.cancel();
    setActiveConversationId(id);
    stopSpeaking();
    setPendingAttempt(null);
    if (typeof window !== "undefined") {
      window.localStorage.setItem("worldpet.active-conversation", id);
    }
    try {
      await loadMessages(id, 0);
    } catch {
      setMessages([]);
    }
  }

  async function handleNewConversation() {
    try {
      const created = await createConversation(API_URL, {});
      setConversations((current) => [created, ...current]);
      setActiveConversationId(created.id);
      setMessages([]);
      setHasOlderMessages(false);
      stopSpeaking();
      setPendingAttempt(null);
      if (typeof window !== "undefined") {
        window.localStorage.setItem("worldpet.active-conversation", created.id);
      }
    } catch {
    }
  }

  async function activateRemainingConversation(next: string | null) {
    voiceInput.cancel();
    setActiveConversationId(next);
    setMessages([]);
    setHasOlderMessages(false);
    stopSpeaking();
    setPendingAttempt(null);
    if (typeof window !== "undefined") {
      if (next) window.localStorage.setItem("worldpet.active-conversation", next);
      else window.localStorage.removeItem("worldpet.active-conversation");
    }
    if (next) {
      try {
        await loadMessages(next, 0);
      } catch {
        setMessages([]);
      }
    }
  }

  async function handleDeleteConversation() {
    if (!activeConversationId) return;
    if (typeof window !== "undefined" && !window.confirm(strings.deleteConversationWarning)) return;
    try {
      await deleteConversation(API_URL, activeConversationId);
    } catch {
      return;
    }
    const remaining = conversations.filter((c) => c.id !== activeConversationId);
    setConversations(remaining);
    await activateRemainingConversation(remaining[0]?.id ?? null);
  }

  async function handleArchiveConversation() {
    if (!activeConversationId) return;
    try {
      await archiveConversation(API_URL, activeConversationId);
    } catch {
      return;
    }
    const remaining = conversations.filter((c) => c.id !== activeConversationId);
    setConversations(remaining);
    await activateRemainingConversation(remaining[0]?.id ?? null);
  }

  async function handleRenameConversation() {
    if (!activeConversationId || typeof window === "undefined") return;
    const current = conversations.find((c) => c.id === activeConversationId);
    const next = window.prompt(strings.editTitle, current?.title ?? "");
    if (next === null) return;
    try {
      const updated = await updateConversationTitle(API_URL, activeConversationId, next);
      setConversations((items) =>
        items.map((c) => (c.id === updated.id ? updated : c)),
      );
    } catch {
      // Se conserva el título anterior en la UI.
    }
  }

  const tempMessageId = (key: string) => `temp-${key}`;
  const errorMessageId = (key: string) => `error-${key}`;

  async function performSend(attempt: SendAttempt) {
    if (speaking || busy) return;
    stopSpeaking();
    setBusy(true);
    setPendingAttempt(attempt);
    setMessages((current) =>
      current.filter((m) => m.id !== errorMessageId(attempt.key)),
    );
    dispatchDirector({ type: "send" });
    try {
      let conversationId = attempt.conversationId;
      if (!conversationId) {
        const created = await createConversation(API_URL, {});
        conversationId = created.id;
        attempt = { ...attempt, conversationId };
        setPendingAttempt(attempt);
        setConversations((current) => [created, ...current]);
        setActiveConversationId(conversationId);
        if (typeof window !== "undefined") {
          window.localStorage.setItem("worldpet.active-conversation", conversationId);
        }
      }
      const result = await sendMessage(API_URL, conversationId, {
        content: attempt.content,
        language: attempt.language,
        idempotency_key: attempt.key,
      });
      setMessages((current) => [
        ...current.filter(
          (m) =>
            m.id !== tempMessageId(attempt.key) &&
            m.id !== errorMessageId(attempt.key),
        ),
        ...(result.user_message ? [toChatMessage(result.user_message)] : []),
        toChatMessage(result.assistant_message),
      ]);
      setConversationTitleFromResult(result.conversation);
      setPendingAttempt(null);
      if (result.assistant_message.outcome === "accepted") {
        worldAudio.playCue("learn");
      }
      {
        const spokenText = messageDisplayText(result.assistant_message);
        const voiceLanguage = (
          result.assistant_message.language || attempt.language || "es"
        )
          .split("-")[0]
          .toLowerCase();
        startSpeaking(
          result.assistant_message.id,
          spokenText,
          result.assistant_message.outcome ?? null,
          voiceEnabled && (voiceLanguage === "es" || voiceLanguage === "en"),
          voiceLanguage,
        );
      }
    } catch (error) {
      dispatchDirector({ type: "error" });
      worldAudio.playCue("error");
      setMessages((current) =>
        current.some((m) => m.id === errorMessageId(attempt.key))
          ? current
          : [
              ...current,
              {
                id: errorMessageId(attempt.key),
                role: "pet",
                text: strings.replyFailed,
                error: true,
              },
            ],
      );
      void error;
    } finally {
      setBusy(false);
    }
  }

  async function performTrialSend(attempt: SendAttempt) {
    if (speaking || busy) return;
    stopSpeaking();
    setBusy(true);
    setPendingAttempt(attempt);
    setMessages((current) =>
      current.filter((m) => m.id !== errorMessageId(attempt.key)),
    );
    dispatchDirector({ type: "send" });
    try {
      const result = await askTrial(API_URL, {
        question: attempt.content,
        language: attempt.language,
      });
      const petMessageId = `trial-pet-${attempt.key}`;
      setMessages((current) => [
        ...current.filter(
          (m) =>
            m.id !== tempMessageId(attempt.key) &&
            m.id !== errorMessageId(attempt.key),
        ),
        {
          id: `trial-user-${attempt.key}`,
          role: "user",
          text: attempt.content,
        },
        {
          id: petMessageId,
          role: "pet",
          text: result.pet_text,
        },
      ]);
      if (result.trial_remaining <= 0) setTrialExhausted(true);
      setPendingAttempt(null);
      startSpeaking(
        petMessageId,
        result.pet_text,
        result.status ?? null,
        false,
        (result.language || attempt.language || "es").split("-")[0].toLowerCase(),
      );
    } catch (error) {
      dispatchDirector({ type: "error" });
      worldAudio.playCue("error");
      if (error instanceof ApiRequestError && error.status === 429) {
        setTrialExhausted(true);
        setPendingAttempt(null);
        setMessages((current) => [
          ...current.filter((m) => m.id !== tempMessageId(attempt.key)),
          {
            id: `trial-limit-${attempt.key}`,
            role: "pet",
            text: strings.trialLimitReached,
          },
        ]);
      } else {
        setMessages((current) =>
          current.some((m) => m.id === errorMessageId(attempt.key))
            ? current
            : [
                ...current,
                {
                  id: errorMessageId(attempt.key),
                  role: "pet",
                  text: strings.replyFailed,
                  error: true,
                },
              ],
        );
      }
    } finally {
      setBusy(false);
    }
  }

  function retryPendingSend() {
    if (!pendingAttempt || busy || speaking) return;
    if (me) void performSend(pendingAttempt);
    else void performTrialSend(pendingAttempt);
  }

  function setConversationTitleFromResult(updated: ConversationResponse) {
    setConversations((current) =>
      current.some((c) => c.id === updated.id)
        ? current.map((c) => (c.id === updated.id ? updated : c))
        : [updated, ...current],
    );
  }

  async function handleCare(action: "feed" | "pet" | "play") {
    if (!me || careBusy || busy || speaking) return;
    setCareBusy(true);
    try {
      const response = await carePet(API_URL, action, contentLanguage);
      setPet(response.pet);
      dispatchDirector({ type: "care", action });
      worldAudio.playCue("care");
    } catch {
      dispatchDirector({ type: "error" });
      worldAudio.playCue("error");
    } finally {
      setCareBusy(false);
    }
  }

  async function handleSubmit(event: FormEvent) {
    event.preventDefault();
    const text = composerText.trim();
    if (!text || busy || speaking || !canWrite) return;
    const reusing =
      pendingAttempt !== null &&
      pendingAttempt.content === text &&
      pendingAttempt.language === contentLanguage;
    const attempt: SendAttempt = reusing
      ? (pendingAttempt as SendAttempt)
      : {
          key:
            typeof crypto !== "undefined" && "randomUUID" in crypto
              ? crypto.randomUUID()
              : `k-${Date.now()}-${Math.random()}`,
          conversationId: activeConversationId,
          content: text,
          language: contentLanguage,
        };
    setPendingAttempt(attempt);
    setComposerText("");
    setMessages((current) => {
      let next = current;
      if (!reusing && pendingAttempt) {
        // Si se editó el texto tras un fallo, la burbuja temporal y el error
        // anteriores pertenecen al intento viejo: no deben quedar duplicados.
        next = next.filter(
          (m) =>
            m.id !== tempMessageId(pendingAttempt.key) &&
            m.id !== errorMessageId(pendingAttempt.key),
        );
      }
      next = next.filter((m) => m.id !== errorMessageId(attempt.key));
      return next.some((m) => m.id === tempMessageId(attempt.key))
        ? next
        : [...next, { id: tempMessageId(attempt.key), role: "user", text }];
    });
    launchStarFlight();
    worldAudio.playCue("send");
    if (me) void performSend(attempt);
    else void performTrialSend(attempt);
  }

  const moodLabel = pet
    ? strings[MOOD_KEYS[pet.current_mood] ?? "moodNeutral"]
    : "";

  // S1: el mensaje que Meli está "pronunciando" se revela progresivamente
  // sincronizado con el reloj de habla; el resto se muestra completo.
  const displayMessages =
    speaking && revealed !== null
      ? messages.map((message) =>
          message.id === speaking.id
            ? { ...message, text: visibleText(message.text, revealed) }
            : message,
        )
      : messages;

  return (
    <main
      className={
        route === "home" ? "app app-home" : isAuthRoute(route) ? "app app-auth" : "app"
      }
    >
      <NightSky />
      {route === "home" && (
        <WishStar label={strings.wishStarLabel} onClick={handleWishStar} />
      )}
      {route === "home" && (
        <ConstellationLayer apiUrl={API_URL} lang={locale} label={strings.constellationLabel} />
      )}
      {starFlight && (
        <StarFlight
          key={starFlight.key}
          from={starFlight.from}
          to={starFlight.to}
          onDone={() => setStarFlight(null)}
        />
      )}
      <div className="intro-veil" aria-hidden="true" />
      <header className="app-header">
        <div className="brand">
          <Logo />
          <div className="brand-text">
            <h1>{strings.title}</h1>
            <p>{strings.subtitle}</p>
          </div>
        </div>

        <div className="header-tools">
          <div className="account-bar">
            <label>
              <span className="account-lang-label">{strings.uiLanguage}</span>{" "}
              <select
                aria-label={strings.uiLanguage}
                value={locale}
                disabled={sessionResolving}
                onChange={(event) =>
                  handleUiLanguageChange(event.target.value as UiLocale)
                }
              >
                {SUPPORTED_UI_LANGUAGES.map((lang) => (
                  <option key={lang} value={lang}>
                    {LANGUAGE_NAMES[lang]}
                  </option>
                ))}
              </select>
            </label>
            <SoundToggle
              enabled={soundOn}
              title={soundOn ? strings.soundMute : strings.soundUnmute}
              stateLabel={soundOn ? strings.soundOnLabel : strings.soundOffLabel}
              onToggle={handleSoundToggle}
            />
            {me && (
              <SoundToggle
                enabled={voiceEnabled}
                title={
                  voiceEnabled
                    ? strings.voiceOutputDisable
                    : strings.voiceOutputEnable
                }
                stateLabel={
                  voiceEnabled
                    ? strings.voiceOutputOnLabel
                    : strings.voiceOutputOffLabel
                }
                onToggle={() => void handleVoiceOutputToggle()}
              />
            )}
            {VOICE_LAB_ENABLED && me && (
              <span className="voice-lab">
                <label>
                  <span className="account-lang-label">{strings.voiceLabLabel}</span>{" "}
                  <select
                    aria-label={strings.voiceLabLabel}
                    value={voiceLabPreset}
                    onChange={(event) =>
                      handleVoiceLabPresetChange(event.target.value)
                    }
                  >
                    {VOICE_LAB_PRESETS.map((preset) => (
                      <option key={preset.id} value={preset.id}>
                        {preset.label}
                      </option>
                    ))}
                  </select>
                </label>
                <button
                  type="button"
                  onClick={() => void handleVoiceLabPreview()}
                >
                  {strings.voiceLabTest}
                </button>
              </span>
            )}
            {MONETIZATION_VIEW_ENABLED && (
              <button
                type="button"
                className="support-nav-button"
                onClick={() => navigate("/support")}
              >
                {strings.supportNav}
              </button>
            )}
            {me ? (
              <button type="button" onClick={() => navigate("/account")}>
                {strings.account}
              </button>
            ) : (
              <>
                <button type="button" onClick={() => navigate("/login")}>
                  {strings.login}
                </button>
                <button type="button" onClick={() => navigate("/register")}>
                  {strings.register}
                </button>
              </>
            )}
          </div>

          {route === "home" && pet && (
            <details className="info-menu">
              <summary
                aria-label={strings.howItWorks}
                title={strings.howItWorks}
              >
                <span aria-hidden="true">ⓘ</span>
              </summary>
              <div className="info-panel panel">
                <p className="for-everyone">
                  <span aria-hidden="true">♥</span> {strings.sharedPet}{" "}
                  <span aria-hidden="true">🌍</span>
                </p>
                <p className="panel-hint">{strings.sharedPetHint}</p>
                <h3>{strings.howItWorks}</h3>
                <p className="info-copy">{strings.howItWorksBody}</p>
                <p className="panel-hint">{strings.composerHint}</p>
                <p className="panel-hint">{strings.contentLanguageHint}</p>
                <p className="panel-hint">{strings.privateHistoryNotice}</p>
                <details className="personality-panel">
                  <summary className="panel-summary">{strings.personality}</summary>
                  <ul className="traits">
                    {TRAIT_KEYS.map((trait) => (
                      <li key={trait}>
                        <span>{strings[trait]}</span>
                        <progress value={pet.personality[trait]} max={100} />
                        <span>{pet.personality[trait]}</span>
                      </li>
                    ))}
                  </ul>
                </details>
                {!failed && (
                  <details className="status-details">
                    <summary>
                      {strings.backend}: {health ? strings.ok : strings.loading}
                    </summary>
                    <ul className="status-list">
                      <li>
                        {strings.backend}:{" "}
                        <strong>{health ? strings.ok : strings.loading}</strong>
                      </li>
                      <li>
                        {strings.database}:{" "}
                        <strong>
                          {health
                            ? health.database === "ok"
                              ? strings.ok
                              : strings.errorShort
                            : "…"}
                        </strong>
                      </li>
                      <li>
                        {strings.aiProvider}: <strong>{health?.ai_provider ?? "…"}</strong>
                      </li>
                    </ul>
                  </details>
                )}
              </div>
            </details>
          )}
        </div>

        {failed && (
          <p className="status status-error" role="alert">
            {strings.error}
          </p>
        )}
      </header>

      {route === "login" ? (
        <LoginForm
          apiUrl={API_URL}
          strings={strings}
          onNavigate={navigate}
          onLoggedIn={(profile) => {
            applyProfileResolution(profile);
            navigate("/");
          }}
        />
      ) : route === "register" ? (
        <RegisterForm
          apiUrl={API_URL}
          strings={strings}
          uiLanguage={locale}
          onNavigate={navigate}
        />
      ) : route === "verify" ? (
        <VerifyEmailPage
          apiUrl={API_URL}
          strings={strings}
          token={routeToken}
          onNavigate={navigate}
        />
      ) : route === "reset-request" ? (
        <ResetRequestForm apiUrl={API_URL} strings={strings} onNavigate={navigate} />
      ) : route === "reset-confirm" ? (
        <ResetConfirmPage
          apiUrl={API_URL}
          strings={strings}
          token={routeToken}
          onNavigate={navigate}
        />
      ) : route === "support" && MONETIZATION_VIEW_ENABLED ? (
        <SupportPage
          strings={strings}
          isAuthenticated={isAuthenticated}
          onNavigate={navigate}
        />
      ) : route === "account" ? (
        <AccountPage
          apiUrl={API_URL}
          strings={strings}
          me={me}
          sessionResolving={sessionResolving}
          onNavigate={navigate}
          onProfileUpdated={setMe}
          onLogout={() => void handleLogout()}
          onDeleted={clearAccountState}
        />
      ) : pet && (
        <div className="home-layout">
          <div className="pet-column">
            <PetViewport
              name={pet.name}
              mood={moodLabel}
              moodKey={pet.current_mood}
              energy={pet.energy}
              action={shownAction}
              personality={personalityBands(pet.personality)}
              speechText={speaking?.text ?? null}
              speechAudioRef={voiceOutput.audioStateRef}
              phase={phase}
              transientNote={wishNote}
              placeholderNote={strings.placeholderNote}
              pet3dLoading={strings.pet3dLoading}
              pet3dError={strings.pet3dError}
              greetingTitle={strings[greetingKeyForPhase(phase)]}
              greetingBody={strings.petGreetingBody.replace("{name}", pet.name)}
              energyLabel={strings.energy}
              sleepingTitle={strings.sleepRestingTitle}
              sleepingBody={strings.sleepRestingBody}
            />

            {debugActionsEnabled && (
              <section className="dev-actions" aria-label="Depuración de animación">
                <label>
                  <span>Acción (dev)</span>
                  <select
                    value={debugAction ?? ""}
                    onChange={(event) => handleDebugActionChange(event.target.value)}
                  >
                    <option value="">Auto (director)</option>
                    {PET_ACTION_OPTIONS.map((option) => (
                      <option key={option.value} value={option.value}>
                        {option.label}
                      </option>
                    ))}
                  </select>
                </label>
                {debugAction && <code>?action={debugAction}</code>}
              </section>
            )}

            {me && (
              <section className="panel care-panel" aria-label={strings.careLabel}>
                <div className="mode-toggle" role="group" aria-label={strings.careLabel}>
                  <button
                    type="button"
                    disabled={careBusy || busy || speaking !== null}
                    onClick={() => void handleCare("feed")}
                  >
                    <AppleIcon /> <span>{strings.careFeed}</span>
                  </button>
                  <button
                    type="button"
                    disabled={careBusy || busy || speaking !== null}
                    onClick={() => void handleCare("pet")}
                  >
                    <CaresIcon /> <span>{strings.carePet}</span>
                  </button>
                  <button
                    type="button"
                    disabled={careBusy || busy || speaking !== null}
                    onClick={() => void handleCare("play")}
                  >
                    <PlayIcon /> <span>{strings.carePlay}</span>
                  </button>
                </div>
                <p className="panel-hint">{strings.careHint}</p>
              </section>
            )}
          </div>

          <div className="chat-column">
            <ChatTranscript
              messages={displayMessages}
              emptyText={strings.transcriptEmpty}
              label={strings.conversation}
              pending={busy}
              pendingLabel={strings.meliThinking}
              retryLabel={strings.retryInline}
              onRetry={pendingAttempt ? retryPendingSend : undefined}
              suggestions={
                canWrite
                  ? [
                      {
                        label: strings.suggestionAsk,
                        text: strings.askPlaceholder,
                      },
                      {
                        label: strings.suggestionTeach,
                        text: strings.teachPlaceholder,
                      },
                    ]
                  : undefined
              }
              suggestionsLabel={strings.suggestionsLabel}
              onSuggestion={canWrite ? applySuggestion : undefined}
            />

            <section className="panel composer-panel" aria-label={strings.conversation}>
              <form onSubmit={handleSubmit} className="interaction-form">
                <div className="composer-top">
                  <label>
                    {strings.contentLanguage}
                    <select
                      aria-label={strings.contentLanguage}
                      value={contentLanguage}
                      onChange={(event) =>
                        handleContentLanguageChange(
                          event.target.value as ContentLanguage,
                        )
                      }
                    >
                      {SUPPORTED_CONTENT_LANGUAGES.map((lang) => (
                        <option key={lang} value={lang}>
                          {LANGUAGE_NAMES[lang]}
                        </option>
                      ))}
                    </select>
                  </label>
                  {me && (
                    <div className="conv-controls">
                      <button
                        type="button"
                        className="conv-new"
                        aria-label={strings.newConversation}
                        title={strings.newConversation}
                        onClick={() => void handleNewConversation()}
                      >
                        <span aria-hidden="true">＋</span>{" "}
                        <span className="conv-new-label">{strings.newConversation}</span>
                      </button>
                      <details className="conv-menu">
                        <summary
                          aria-label={strings.conversations}
                          title={strings.conversations}
                        >
                          <span aria-hidden="true">⋯</span>
                        </summary>
                        <div className="conv-menu-body">
                          {conversations.length === 0 ? (
                            <p className="conv-empty">{strings.noConversations}</p>
                          ) : (
                            <select
                              className="conv-select"
                              aria-label={strings.conversations}
                              value={activeConversationId ?? ""}
                              onChange={(event) => {
                                event.target
                                  .closest("details")
                                  ?.removeAttribute("open");
                                void selectConversation(event.target.value);
                              }}
                            >
                              {conversations.map((conv) => (
                                <option key={conv.id} value={conv.id}>
                                  {conv.title || strings.untitledConversation}
                                </option>
                              ))}
                            </select>
                          )}
                          <button
                            type="button"
                            disabled={!activeConversationId}
                            onClick={() => void handleRenameConversation()}
                          >
                            {strings.editTitle}
                          </button>
                          <button
                            type="button"
                            disabled={!activeConversationId}
                            onClick={() => void handleArchiveConversation()}
                          >
                            {strings.archiveConversation}
                          </button>
                          <button
                            type="button"
                            disabled={!activeConversationId}
                            onClick={() => void handleDeleteConversation()}
                          >
                            {strings.deleteConversation}
                          </button>
                          {hasOlderMessages && (
                            <button
                              type="button"
                              onClick={() =>
                                activeConversationId &&
                                void loadMessages(
                                  activeConversationId,
                                  messages.length,
                                ).catch(() => {})
                              }
                            >
                              {strings.loadOlderMessages}
                            </button>
                          )}
                        </div>
                      </details>
                    </div>
                  )}
                </div>
                {!me && (
                  <AuthNotice
                    message={
                      trialEnabled && !trialExhausted
                        ? strings.trialIntro
                        : strings.loginRequired
                    }
                    actions={[
                      { label: strings.login, onClick: () => navigate("/login") },
                      { label: strings.register, onClick: () => navigate("/register") },
                    ]}
                  />
                )}
                <div className="composer-box">
                  <span className="composer-sparkle" aria-hidden="true">
                    ✦
                  </span>
                  <textarea
                    ref={composerRef}
                    dir={directionForLanguage(contentLanguage)}
                    disabled={!canWrite}
                    title={!canWrite ? strings.loginRequired : undefined}
                    value={composerText}
                    onChange={(event) => setComposerText(event.target.value)}
                    onFocus={() => dispatchDirector({ type: "focus" })}
                    onBlur={() => dispatchDirector({ type: "blur" })}
                    placeholder={strings.composerPlaceholder}
                    maxLength={1000}
                    rows={1}
                  />
                  {voiceInput.supported && (
                    <button
                      type="button"
                      className={`voice-button${voiceInput.state === "recording" ? " is-recording" : ""}`}
                      aria-label={
                        voiceInput.state === "recording"
                          ? strings.voiceRecording
                          : strings.voiceHoldToTalk
                      }
                      aria-pressed={voiceInput.state === "recording"}
                      title={
                        voiceInput.state === "recording"
                          ? strings.voiceRecording
                          : strings.voiceHoldToTalk
                      }
                      disabled={
                        !me ||
                        busy ||
                        speaking !== null ||
                        voiceInput.state === "transcribing"
                      }
                      style={{ touchAction: "none" }}
                      onPointerDown={(event) => {
                        event.preventDefault();
                        startPushToTalk();
                      }}
                      onPointerUp={() => void voiceInput.finish()}
                      onPointerLeave={() => void voiceInput.finish()}
                      onPointerCancel={() => voiceInput.cancel()}
                      onContextMenu={(event) => event.preventDefault()}
                      onKeyDown={(event) => {
                        if ((event.key === " " || event.key === "Enter") && !event.repeat) {
                          event.preventDefault();
                          startPushToTalk();
                        }
                      }}
                      onKeyUp={(event) => {
                        if (event.key === " " || event.key === "Enter") {
                          event.preventDefault();
                          void voiceInput.finish();
                        }
                      }}
                    >
                      <span aria-hidden="true">🎙</span>
                      <span className="sr-only">
                        {voiceInput.state === "recording"
                          ? strings.voiceRecording
                          : strings.voiceHoldToTalk}
                      </span>
                    </button>
                  )}
                  <button
                    type="submit"
                    className="composer-submit"
                    ref={sendButtonRef}
                    aria-label={busy ? strings.sending : strings.sendButton}
                    title={busy ? strings.sending : strings.sendButton}
                    disabled={
                      busy || speaking !== null || !composerText.trim() || !canWrite
                    }
                  >
                    <span aria-hidden="true">➤</span>
                    <span className="sr-only">
                      {busy ? strings.sending : strings.sendButton}
                    </span>
                  </button>
                </div>
                {voiceInput.state === "recording" ? (
                  <p className="voice-notice" role="status">
                    {strings.voiceRecording}
                  </p>
                ) : voiceInput.state === "transcribing" ? (
                  <p className="voice-notice" role="status">
                    {strings.voiceTranscribing}
                  </p>
                ) : voiceNoticeCode ? (
                  <p className="voice-notice" role="status">
                    {strings[voiceNoticeCode]}
                  </p>
                ) : null}
                {!speaking && voiceEnabled && lastSpoken && me && (
                  <div className="voice-controls">
                    <button
                      type="button"
                      className="voice-control"
                      onClick={() =>
                        startSpeaking(
                          lastSpoken.id,
                          lastSpoken.text,
                          lastSpoken.outcome,
                          true,
                          lastSpoken.language,
                        )
                      }
                    >
                      {strings.voiceReplay}
                    </button>
                  </div>
                )}
              </form>
              <p className="ai-disclosure">{strings.aiDisclosure}</p>
            </section>
          </div>
        </div>
      )}
    </main>
  );
}
