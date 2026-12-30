import { useEffect, useRef, useState } from "react";
import type { FormEvent } from "react";
import {
  ApiTimeoutError,
  ApiUnavailableError,
  archiveConversation,
  createConversation,
  deleteConversation,
  fetchHealth,
  fetchMe,
  fetchPet,
  listConversations,
  listMessages,
  logoutAccount,
  resendVerification,
  sendMessage,
  updateConversationTitle,
  updateMe,
} from "./api/client.js";
import type {
  AskResponse,
  ConversationResponse,
  HealthResponse,
  MeResponse,
  MessageResponse,
  PetState,
  TeachResponse,
} from "./api/types.js";
import {
  ChangePasswordForm,
  LoginForm,
  RegisterForm,
  ResetConfirmPage,
  ResetRequestForm,
  VerifyEmailPage,
  resolveRouteToken,
  takeTokenFromUrl,
} from "./auth/AuthPages.js";
import { AuthNotice } from "./components/AuthNotice.js";
import { Logo } from "./components/Logo.js";
import { NightSky } from "./components/NightSky.js";
import { ChatTranscript, type ChatMessage } from "./components/ChatTranscript.js";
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
import { actionForOutcome, personalityBands } from "./pet3d/expressions.js";

// Vacío por defecto = mismo origen (proxy de Vite en dev, reverse proxy en
// prod). Solo se rellena si el frontend se despliega separado de la API.
const API_URL = import.meta.env.VITE_API_URL ?? "";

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

function asContentLanguage(value: string | null | undefined): ContentLanguage | null {
  return value && (SUPPORTED_CONTENT_LANGUAGES as readonly string[]).includes(value)
    ? (value as ContentLanguage)
    : null;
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

  // Ruta por pathname (sin router nuevo): home | login | register | verify |
  // reset-request | reset-confirm. El token de URL se lee una vez al montar
  // y se limpia de la barra de direcciones (vive solo en memoria).
  type RouteName = "home" | "login" | "register" | "verify" | "reset-request" | "reset-confirm";
  function routeFromPath(pathname: string): RouteName {
    if (pathname === "/login") return "login";
    if (pathname === "/register") return "register";
    if (pathname === "/verify-email") return "verify";
    if (pathname === "/password-reset") return "reset-request";
    if (pathname === "/reset-password") return "reset-confirm";
    return "home";
  }
  const [route, setRoute] = useState<RouteName>(() =>
    typeof window === "undefined" ? "home" : routeFromPath(window.location.pathname),
  );
  const [routeToken, setRouteToken] = useState<string | null>(null);
  const [resendNotice, setResendNotice] = useState(false);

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
  const [mode, setMode] = useState<"ask" | "teach">("ask");
  const [composerText, setComposerText] = useState("");
  const [busy, setBusy] = useState(false);
  const [messages, setMessages] = useState<ChatMessage[]>([]);
  const nextId = useRef(1);
  // Historial privado (Sprint 5): la autoridad es el servidor; localStorage
  // solo recuerda qué conversación estaba activa (nunca mensajes).
  const [conversations, setConversations] = useState<ConversationResponse[]>([]);
  const [activeConversationId, setActiveConversationId] = useState<string | null>(null);
  const [hasOlderMessages, setHasOlderMessages] = useState(false);
  type SendAttempt = {
    key: string;
    conversationId: string | null;
    kind: "ask" | "teach";
    content: string;
    language: ContentLanguage;
  };
  const [pendingAttempt, setPendingAttempt] = useState<SendAttempt | null>(null);
  const [sendFailed, setSendFailed] = useState(false);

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

  async function handleLogout() {
    try {
      await logoutAccount(API_URL);
    } catch {
      // Aunque falle la llamada, la UI vuelve a anónima en este navegador.
    }
    setMe(null);
    setConversations([]);
    setActiveConversationId(null);
    setMessages([]);
    setPendingAttempt(null);
    setSendFailed(false);
    if (typeof window !== "undefined") {
      window.localStorage.removeItem("worldpet.active-conversation");
    }
    setResendNotice(false);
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

  function append(role: ChatMessage["role"], text: string, chip?: string) {
    const id = nextId.current++;
    setMessages((current) => [...current, { id, role, text, chip }]);
  }

  const outcomeLabel = (outcome: TeachResponse["outcome"]) =>
    outcome === "accepted"
      ? strings.outcomeAccepted
      : outcome === "duplicate"
        ? strings.outcomeDuplicate
        : outcome === "disputed"
          ? strings.outcomeDisputed
          : outcome === "pending_review"
            ? strings.outcomePending
            : strings.outcomeRejected;

  const askStatusLabel = (status: AskResponse["status"]) =>
    status === "known"
      ? strings.statusKnown
      : status === "disputed"
        ? strings.outcomeDisputed
        : status === "ambiguous"
          ? strings.statusAmbiguous
          : strings.statusUnknown;

  function chipForOutcome(outcome: string | null | undefined): string | undefined {
    if (!outcome) return undefined;
    if (outcome === "known") return strings.statusKnown;
    if (outcome === "unknown") return strings.statusUnknown;
    if (outcome === "ambiguous") return strings.statusAmbiguous;
    if (outcome === "unavailable") return strings.errorShort;
    return outcomeLabel(outcome as TeachResponse["outcome"]);
  }

  function toChatMessage(message: MessageResponse): ChatMessage {
    return {
      id: message.id,
      role: message.role === "user" ? "user" : "pet",
      text: message.content,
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
    setPendingAttempt(null);
    setSendFailed(false);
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
    setActiveConversationId(id);
    setPendingAttempt(null);
    setSendFailed(false);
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
      setPendingAttempt(null);
      setSendFailed(false);
      if (typeof window !== "undefined") {
        window.localStorage.setItem("worldpet.active-conversation", created.id);
      }
    } catch {
      setSendFailed(true);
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
    setMessages([]);
    setPendingAttempt(null);
    setSendFailed(false);
    const next = remaining[0]?.id ?? null;
    setActiveConversationId(next);
    if (typeof window !== "undefined") {
      if (next) window.localStorage.setItem("worldpet.active-conversation", next);
      else window.localStorage.removeItem("worldpet.active-conversation");
    }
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
    setMessages([]);
    setActiveConversationId(remaining[0]?.id ?? null);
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

  async function performSend(attempt: SendAttempt) {
    setBusy(true);
    setSendFailed(false);
    setAction("thinking");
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
        kind: attempt.kind,
        content: attempt.content,
        language: attempt.language,
        idempotency_key: attempt.key,
      });
      setMessages((current) => [
        ...current.filter((m) => m.id !== `temp-${attempt.key}`),
        ...(result.user_message ? [toChatMessage(result.user_message)] : []),
        toChatMessage(result.assistant_message),
      ]);
      setConversationTitleFromResult(result.conversation);
      setPendingAttempt(null);
      setSendFailed(false);
      setAction(actionForOutcome(result.assistant_message.outcome));
    } catch (error) {
      setSendFailed(true);
      setAction("error");
      void error;
    } finally {
      setBusy(false);
    }
  }

  function setConversationTitleFromResult(updated: ConversationResponse) {
    setConversations((current) =>
      current.some((c) => c.id === updated.id)
        ? current.map((c) => (c.id === updated.id ? updated : c))
        : [updated, ...current],
    );
  }

  async function handleSubmit(event: FormEvent) {
    event.preventDefault();
    const text = composerText.trim();
    if (!text || busy || !me) return;
    if (mode === "teach" && !me.is_email_verified) return;
    const attempt: SendAttempt =
      pendingAttempt &&
      pendingAttempt.kind === mode &&
      pendingAttempt.content === text &&
      pendingAttempt.language === contentLanguage
        ? pendingAttempt
        : {
            key:
              typeof crypto !== "undefined" && "randomUUID" in crypto
                ? crypto.randomUUID()
                : `k-${Date.now()}-${Math.random()}`,
            conversationId: activeConversationId,
            kind: mode,
            content: text,
            language: contentLanguage,
          };
    setPendingAttempt(attempt);
    setComposerText("");
    setMessages((current) =>
      current.some((m) => m.id === `temp-${attempt.key}`)
        ? current
        : [...current, { id: `temp-${attempt.key}`, role: "user", text }],
    );
    void performSend(attempt);
  }

  const moodLabel = pet
    ? strings[MOOD_KEYS[pet.current_mood] ?? "moodNeutral"]
    : "";

  return (
    <main className="app">
      <NightSky />
      <header className="app-header">
        <div className="brand">
          <Logo />
          <div className="brand-text">
            <h1>{strings.title}</h1>
            <p>{strings.subtitle}</p>
          </div>
        </div>

        <div className="account-bar">
          <label>
            {strings.uiLanguage}{" "}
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
          {me ? (
            <>
              <span>{me.email}</span>
              <button type="button" onClick={() => void handleLogout()}>
                {strings.logout}
              </button>
            </>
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
      ) : pet && (
        <>
          {me && !me.is_email_verified && (
            <section className="panel" aria-label={strings.account}>
              <p>{strings.emailNotVerified}</p>
              <button
                type="button"
                onClick={() => {
                  void resendVerification(API_URL, me.email)
                    .then(() => setResendNotice(true))
                    .catch(() => {});
                }}
              >
                {strings.resendVerification}
              </button>
              {resendNotice && <p>{strings.resendSent}</p>}
            </section>
          )}
          <PetViewport
            name={pet.name}
            mood={moodLabel}
            energy={pet.energy}
            action={action}
            personality={personalityBands(pet.personality)}
            placeholderNote={strings.placeholderNote}
            pet3dLoading={strings.pet3dLoading}
            pet3dError={strings.pet3dError}
            petCreatureLabel={strings.petCreatureLabel}
            petView2d={strings.petView2d}
            petView3d={strings.petView3d}
            greetingTitle={strings.petGreetingTitle}
            greetingBody={strings.petGreetingBody.replace("{name}", pet.name)}
            choosePetLabel={strings.choosePet}
            view3dLabel={strings.view3d}
            view2dLabel={strings.view2d}
            evalLabel={strings.evalLabel}
            testGestureLabel={strings.testGestureLabel}
            gestureAutoLabel={strings.gestureAuto}
            gestureLabels={{
              idle: strings.gestureIdle,
              listening: strings.gestureListening,
              thinking: strings.gestureThinking,
              happy: strings.gestureHappy,
              learn: strings.gestureLearn,
              curious: strings.gestureCurious,
              confused: strings.gestureConfused,
              error: strings.gestureError,
            }}
          />

          {me && (
            <section className="panel" aria-label={strings.conversations}>
              <h2>{strings.conversations}</h2>
              {conversations.length === 0 ? (
                <p>{strings.noConversations}</p>
              ) : (
                <label>
                  {strings.conversations}{" "}
                  <select
                    aria-label={strings.conversations}
                    value={activeConversationId ?? ""}
                    onChange={(event) => void selectConversation(event.target.value)}
                  >
                    {conversations.map((conv) => (
                      <option key={conv.id} value={conv.id}>
                        {conv.title || strings.untitledConversation}
                      </option>
                    ))}
                  </select>
                </label>
              )}
              <div className="mode-toggle">
                <button type="button" onClick={() => void handleNewConversation()}>
                  {strings.newConversation}
                </button>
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
                      void loadMessages(activeConversationId, messages.length).catch(() => {})
                    }
                  >
                    {strings.loadOlderMessages}
                  </button>
                )}
              </div>
              <p className="panel-hint">{strings.privateHistoryNotice}</p>
            </section>
          )}

          <ChatTranscript
            messages={messages}
            emptyText={strings.transcriptEmpty}
            label={strings.conversation}
          />

          <section className="panel" aria-label={strings.conversation}>
            <form onSubmit={handleSubmit} className="interaction-form">
              <div className="mode-toggle" role="group" aria-label={strings.conversation}>
                <button
                  type="button"
                  aria-pressed={mode === "ask"}
                  className={mode === "ask" ? "mode-active" : ""}
                  disabled={!me}
                  title={!me ? strings.loginRequired : undefined}
                  onClick={() => setMode("ask")}
                >
                  {strings.modeAsk}
                </button>
                <button
                  type="button"
                  aria-pressed={mode === "teach"}
                  className={mode === "teach" ? "mode-active" : ""}
                  disabled={!me || !me.is_email_verified}
                  title={
                    !me
                      ? strings.loginRequired
                      : !me.is_email_verified
                        ? strings.teachRequiresVerified
                        : undefined
                  }
                  onClick={() => setMode("teach")}
                >
                  {strings.modeTeach}
                </button>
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
              </div>
              <p className="panel-hint">
                {mode === "teach" ? strings.teachHint : strings.askTitle}
              </p>
              <p className="panel-hint">{strings.contentLanguageHint}</p>
              {!me && (
                <AuthNotice
                  message={strings.loginRequired}
                  actions={[
                    { label: strings.login, onClick: () => navigate("/login") },
                    { label: strings.register, onClick: () => navigate("/register") },
                  ]}
                />
              )}
              {me && mode === "teach" && !me.is_email_verified && (
                <AuthNotice
                  message={strings.teachRequiresVerified}
                  actions={[
                    {
                      label: strings.resendVerification,
                      onClick: () => {
                        void resendVerification(API_URL, me.email)
                          .then(() => setResendNotice(true))
                          .catch(() => {});
                      },
                    },
                  ]}
                />
              )}
              <div className="composer-box">
                <span className="composer-sparkle" aria-hidden="true">
                  ✦
                </span>
                <textarea
                  dir={directionForLanguage(contentLanguage)}
                  disabled={!me}
                  title={!me ? strings.loginRequired : undefined}
                  value={composerText}
                  onChange={(event) => setComposerText(event.target.value)}
                  onFocus={() => {
                    if (!busy) setAction("listening");
                  }}
                  onBlur={() =>
                    setAction((current) => (current === "listening" ? "idle" : current))
                  }
                  placeholder={
                    mode === "teach" ? strings.teachPlaceholder : strings.askPlaceholder
                  }
                  maxLength={mode === "teach" ? 1000 : 500}
                  rows={1}
                />
                <button
                  type="submit"
                  className="composer-submit"
                  aria-label={
                    busy
                      ? strings.sending
                      : mode === "teach"
                        ? strings.teachButton
                        : strings.askButton
                  }
                  title={
                    busy
                      ? strings.sending
                      : mode === "teach"
                        ? strings.teachButton
                        : strings.askButton
                  }
                  disabled={
                    busy ||
                    !composerText.trim() ||
                    !me ||
                    (mode === "teach" && !me.is_email_verified)
                  }
                >
                  <span aria-hidden="true">➤</span>
                  <span className="sr-only">
                    {busy
                      ? strings.sending
                      : mode === "teach"
                        ? strings.teachButton
                        : strings.askButton}
                  </span>
                </button>
              </div>
              {sendFailed && pendingAttempt && (
                <button
                  type="button"
                  disabled={busy}
                  onClick={() => void performSend(pendingAttempt)}
                >
                  {strings.retrySend}
                </button>
              )}
            </form>
          </section>

          <details className="panel personality-panel">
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

          {me && (
            <section className="panel" aria-label={strings.account}>
              <h2>{strings.account}</h2>
              <p>
                {me.email} ·{" "}
                {me.is_email_verified ? strings.profileVerified : strings.profileNotVerified}
              </p>
              <h3>{strings.changePasswordTitle}</h3>
              <ChangePasswordForm apiUrl={API_URL} strings={strings} />
            </section>
          )}

          <footer className="app-footer">
            <details className="how-it-works">
              <summary>ⓘ {strings.howItWorks}</summary>
              <p>{strings.howItWorksBody}</p>
              <p className="shared-pet-hint">{strings.sharedPetHint}</p>
            </details>
            <p className="for-everyone">
              <span aria-hidden="true">♥</span> {strings.sharedPet}{" "}
              <span aria-hidden="true">🌍</span>
            </p>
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
                      {health ? (health.database === "ok" ? strings.ok : strings.errorShort) : "…"}
                    </strong>
                  </li>
                  <li>
                    {strings.aiProvider}: <strong>{health?.ai_provider ?? "…"}</strong>
                  </li>
                </ul>
              </details>
            )}
          </footer>
        </>
      )}
    </main>
  );
}
