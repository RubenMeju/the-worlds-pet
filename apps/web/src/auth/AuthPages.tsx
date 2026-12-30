import { useState } from "react";
import type { FormEvent } from "react";
import {
  ApiRequestError,
  changePassword,
  confirmPasswordReset,
  confirmVerification,
  loginAccount,
  registerAccount,
  requestPasswordReset,
} from "../api/client.js";
import type { MeResponse } from "../api/types.js";
import type { LocaleStrings, UiLocale } from "../i18n/locales.js";

/**
 * Pantallas de acceso (Sprint 4). El token de verificación/reset vive solo
 * en memoria (estado de React): nunca en almacenamiento del navegador, y la
 * confirmación exige siempre un POST explícito (nunca se consume al abrir).
 */

export function takeTokenFromUrl(url: URL): { token: string | null; cleanUrl: string } {
  const token = url.searchParams.get("token");
  if (!token) return { token: null, cleanUrl: url.toString() };
  url.searchParams.delete("token");
  return { token, cleanUrl: url.toString() };
}

/**
 * Token de ruta idempotente: un token ya capturado nunca se sobrescribe
 * con `null`. Esto protege el doble montaje de efectos de StrictMode en
 * desarrollo (la primera pasada limpia el token de la URL; la segunda lo
 * leería ausente y perdería el token), y el uso compartido verify/reset.
 */
export function resolveRouteToken(
  stored: string | null,
  urlToken: string | null,
): string | null {
  return urlToken ?? stored;
}

function localizedError(strings: LocaleStrings, error: unknown, fallback = strings.authGenericError): string {
  if (error instanceof ApiRequestError) {
    if (error.status === 429) return strings.tooManyAttempts;
    if (error.status === 401) return strings.invalidCredentials;
    const payload = error.payload;
    if (payload && typeof payload === "object") {
      if ("current_password" in payload) return strings.wrongCurrentPassword;
      if ("new_password" in payload) return strings.passwordPolicyHint;
      if ("password" in payload) return strings.passwordPolicyHint;
    }
    if (error.status === 400) return fallback;
  }
  return strings.authGenericError;
}

type PageProps = { apiUrl: string; strings: LocaleStrings; onNavigate: (path: string) => void };

export function RegisterForm({ apiUrl, strings, uiLanguage, onNavigate }: PageProps & { uiLanguage: UiLocale }) {
  const [email, setEmail] = useState("");
  const [password, setPassword] = useState("");
  const [busy, setBusy] = useState(false);
  const [sent, setSent] = useState(false);
  const [error, setError] = useState<string | null>(null);

  async function submit(event: FormEvent) {
    event.preventDefault();
    if (busy) return;
    setBusy(true);
    setError(null);
    try {
      await registerAccount(apiUrl, { email, password, ui_language: uiLanguage });
      setSent(true);
    } catch (caught) {
      setError(localizedError(strings, caught));
    } finally {
      setBusy(false);
    }
  }

  if (sent) {
    return (
      <section className="panel" aria-label={strings.checkEmailTitle}>
        <h2>{strings.checkEmailTitle}</h2>
        <p>{strings.checkEmailBody}</p>
        <button type="button" onClick={() => onNavigate("/login")}>{strings.login}</button>
      </section>
    );
  }
  return (
    <section className="panel" aria-label={strings.register}>
      <h2>{strings.register}</h2>
      <form className="interaction-form" onSubmit={submit}>
        <label>
          {strings.emailLabel}
          <input type="email" autoComplete="email" required value={email} onChange={(e) => setEmail(e.target.value)} />
        </label>
        <label>
          {strings.passwordLabel}
          <input type="password" autoComplete="new-password" required value={password} onChange={(e) => setPassword(e.target.value)} />
        </label>
        <p className="panel-hint">{strings.passwordPolicyHint}</p>
        {error && <p className="status-error" role="alert">{error}</p>}
        <button type="submit" disabled={busy || !email.trim() || !password}>{strings.registerButton}</button>
      </form>
      <p>
        <button type="button" onClick={() => onNavigate("/login")}>{strings.haveAccount}</button>
      </p>
    </section>
  );
}

export function LoginForm({ apiUrl, strings, onNavigate, onLoggedIn }: PageProps & { onLoggedIn: (me: MeResponse) => void }) {
  const [email, setEmail] = useState("");
  const [password, setPassword] = useState("");
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState<string | null>(null);

  async function submit(event: FormEvent) {
    event.preventDefault();
    if (busy) return;
    setBusy(true);
    setError(null);
    try {
      const me = await loginAccount(apiUrl, { email, password });
      onLoggedIn(me);
    } catch (caught) {
      setError(localizedError(strings, caught));
    } finally {
      setBusy(false);
    }
  }

  return (
    <section className="panel" aria-label={strings.login}>
      <h2>{strings.login}</h2>
      <form className="interaction-form" onSubmit={submit}>
        <label>
          {strings.emailLabel}
          <input type="email" autoComplete="email" required value={email} onChange={(e) => setEmail(e.target.value)} />
        </label>
        <label>
          {strings.passwordLabel}
          <input type="password" autoComplete="current-password" required value={password} onChange={(e) => setPassword(e.target.value)} />
        </label>
        {error && <p className="status-error" role="alert">{error}</p>}
        <button type="submit" disabled={busy || !email.trim() || !password}>{strings.loginButton}</button>
      </form>
      <p>
        <button type="button" onClick={() => onNavigate("/password-reset")}>{strings.forgotPassword}</button>
      </p>
      <p>
        <button type="button" onClick={() => onNavigate("/register")}>{strings.noAccount}</button>
      </p>
    </section>
  );
}

export function VerifyEmailPage({ apiUrl, strings, token, onNavigate }: PageProps & { token: string | null }) {
  const [busy, setBusy] = useState(false);
  const [done, setDone] = useState(false);
  const [error, setError] = useState<string | null>(null);

  async function confirm() {
    if (!token || busy) return;
    setBusy(true);
    setError(null);
    try {
      await confirmVerification(apiUrl, token);
      setDone(true);
    } catch (caught) {
      setError(localizedError(strings, caught, strings.tokenInvalid));
    } finally {
      setBusy(false);
    }
  }

  return (
    <section className="panel" aria-label={strings.verifyEmailTitle}>
      <h2>{strings.verifyEmailTitle}</h2>
      {done ? (
        <>
          <p>{strings.verifyEmailSuccess}</p>
          <button type="button" onClick={() => onNavigate("/login")}>{strings.login}</button>
        </>
      ) : (
        <>
          <p>{strings.verifyEmailBody}</p>
          {!token && (
            <p className="panel-hint" role="status">
              {strings.tokenMissing}
            </p>
          )}
          {error && <p className="status-error" role="alert">{error}</p>}
          <button type="button" disabled={!token || busy} onClick={() => void confirm()}>
            {strings.verifyEmailButton}
          </button>
        </>
      )}
    </section>
  );
}

export function ResetRequestForm({ apiUrl, strings, onNavigate }: PageProps) {
  const [email, setEmail] = useState("");
  const [busy, setBusy] = useState(false);
  const [sent, setSent] = useState(false);
  const [error, setError] = useState<string | null>(null);

  async function submit(event: FormEvent) {
    event.preventDefault();
    if (busy) return;
    setBusy(true);
    setError(null);
    try {
      await requestPasswordReset(apiUrl, email);
      setSent(true);
    } catch (caught) {
      setError(localizedError(strings, caught));
    } finally {
      setBusy(false);
    }
  }

  return (
    <section className="panel" aria-label={strings.resetRequestTitle}>
      <h2>{strings.resetRequestTitle}</h2>
      <p>{strings.resetRequestBody}</p>
      {sent ? (
        <p>{strings.resetRequestSent}</p>
      ) : (
        <form className="interaction-form" onSubmit={submit}>
          <label>
            {strings.emailLabel}
            <input type="email" autoComplete="email" required value={email} onChange={(e) => setEmail(e.target.value)} />
          </label>
          {error && <p className="status-error" role="alert">{error}</p>}
          <button type="submit" disabled={busy || !email.trim()}>{strings.resetRequestButton}</button>
        </form>
      )}
      <p>
        <button type="button" onClick={() => onNavigate("/login")}>{strings.backHome}</button>
      </p>
    </section>
  );
}

export function ResetConfirmPage({ apiUrl, strings, token, onNavigate }: PageProps & { token: string | null }) {
  const [password, setPassword] = useState("");
  const [confirmation, setConfirmation] = useState("");
  const [busy, setBusy] = useState(false);
  const [done, setDone] = useState(false);
  const [error, setError] = useState<string | null>(null);

  async function submit(event: FormEvent) {
    event.preventDefault();
    if (!token || busy) return;
    if (password !== confirmation) {
      setError(strings.passwordsDoNotMatch);
      return;
    }
    setBusy(true);
    setError(null);
    try {
      await confirmPasswordReset(apiUrl, { token, new_password: password });
      setDone(true);
    } catch (caught) {
      setError(localizedError(strings, caught, strings.tokenInvalid));
    } finally {
      setBusy(false);
    }
  }

  return (
    <section className="panel" aria-label={strings.resetPasswordTitle}>
      <h2>{strings.resetPasswordTitle}</h2>
      {done ? (
        <>
          <p>{strings.resetPasswordSuccess}</p>
          <button type="button" onClick={() => onNavigate("/login")}>{strings.login}</button>
        </>
      ) : (
        <form className="interaction-form" onSubmit={submit}>
          {!token && (
            <p className="panel-hint" role="status">
              {strings.tokenMissing}
            </p>
          )}
          <p className="panel-hint">{strings.passwordPolicyHint}</p>
          <label>
            {strings.newPasswordLabel}
            <input type="password" autoComplete="new-password" required value={password} onChange={(e) => setPassword(e.target.value)} />
          </label>
          <label>
            {strings.confirmPasswordLabel}
            <input type="password" autoComplete="new-password" required value={confirmation} onChange={(e) => setConfirmation(e.target.value)} />
          </label>
          {error && <p className="status-error" role="alert">{error}</p>}
          <button type="submit" disabled={!token || busy || !password || !confirmation}>
            {strings.resetPasswordButton}
          </button>
        </form>
      )}
    </section>
  );
}

export function ChangePasswordForm({ apiUrl, strings }: { apiUrl: string; strings: LocaleStrings }) {
  const [current, setCurrent] = useState("");
  const [next, setNext] = useState("");
  const [confirmation, setConfirmation] = useState("");
  const [busy, setBusy] = useState(false);
  const [done, setDone] = useState(false);
  const [error, setError] = useState<string | null>(null);

  async function submit(event: FormEvent) {
    event.preventDefault();
    if (busy) return;
    if (next !== confirmation) {
      setError(strings.passwordsDoNotMatch);
      return;
    }
    setBusy(true);
    setError(null);
    setDone(false);
    try {
      await changePassword(apiUrl, current, next);
      setDone(true);
      setCurrent("");
      setNext("");
      setConfirmation("");
    } catch (caught) {
      setError(localizedError(strings, caught));
    } finally {
      setBusy(false);
    }
  }

  return (
    <form className="interaction-form" onSubmit={submit} aria-label={strings.changePasswordTitle}>
      <label>
        {strings.currentPasswordLabel}
        <input type="password" autoComplete="current-password" required value={current} onChange={(e) => setCurrent(e.target.value)} />
      </label>
      <label>
        {strings.newPasswordLabel}
        <input type="password" autoComplete="new-password" required value={next} onChange={(e) => setNext(e.target.value)} />
      </label>
      <label>
        {strings.confirmPasswordLabel}
        <input type="password" autoComplete="new-password" required value={confirmation} onChange={(e) => setConfirmation(e.target.value)} />
      </label>
      {error && <p className="status-error" role="alert">{error}</p>}
      {done && <p>{strings.changePasswordSuccess}</p>}
      <button type="submit" disabled={busy || !current || !next || !confirmation}>{strings.changePasswordButton}</button>
    </form>
  );
}
