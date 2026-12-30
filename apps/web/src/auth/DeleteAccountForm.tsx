import { useState } from "react";
import type { FormEvent } from "react";
import { deleteAccount } from "../api/client.js";
import type { LocaleStrings } from "../i18n/locales.js";

interface DeleteAccountFormProps {
  apiUrl: string;
  strings: LocaleStrings;
  onDeleted: () => void;
}

/**
 * Baja de cuenta (S2a): confirma la contraseña actual y avisa de que lo
 * colectivo aceptado permanece sin autoría. Último paso tras el aviso.
 */
export function DeleteAccountForm({
  apiUrl,
  strings,
  onDeleted,
}: DeleteAccountFormProps) {
  const [password, setPassword] = useState("");
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState<string | null>(null);

  async function handleSubmit(event: FormEvent) {
    event.preventDefault();
    if (busy || !password) return;
    if (
      typeof window !== "undefined" &&
      !window.confirm(strings.deleteAccountWarning)
    ) {
      return;
    }
    setBusy(true);
    setError(null);
    try {
      await deleteAccount(apiUrl, password);
      setPassword("");
      onDeleted();
    } catch (caught) {
      const status = (caught as { status?: number } | null)?.status;
      setError(
        status === 400 ? strings.wrongCurrentPassword : strings.authGenericError,
      );
    } finally {
      setBusy(false);
    }
  }

  return (
    <form onSubmit={handleSubmit} className="account-form delete-account-form">
      <h3>{strings.deleteAccountTitle}</h3>
      <p className="panel-hint">{strings.deleteAccountWarning}</p>
      <label>
        {strings.currentPasswordLabel}{" "}
        <input
          type="password"
          autoComplete="current-password"
          value={password}
          onChange={(event) => setPassword(event.target.value)}
        />
      </label>
      <button type="submit" disabled={busy || !password}>
        {strings.deleteAccountButton}
      </button>
      {error && (
        <p role="alert" className="form-error">
          {error}
        </p>
      )}
    </form>
  );
}
