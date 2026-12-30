import { useEffect, useState } from "react";
import {
  deleteMyMemory,
  listMyMemories,
  resendVerification,
  updateMe,
} from "../api/client.js";
import type {
  MeResponse,
  MeUpdateRequest,
  UserMemoryResponse,
} from "../api/types.js";
import type { LocaleStrings } from "../i18n/locales.js";
import { AuthNotice } from "../components/AuthNotice.js";
import { ChangePasswordForm } from "./AuthPages.js";
import { DeleteAccountForm } from "./DeleteAccountForm.js";

export interface AccountPageProps {
  apiUrl: string;
  strings: LocaleStrings;
  me: MeResponse | null;
  sessionResolving?: boolean;
  onNavigate: (path: string) => void;
  onProfileUpdated: (profile: MeResponse) => void;
  onLogout: () => void;
  onDeleted: () => void;
}

/**
 * Página /account: gestión de la cuenta y de la privacidad de la persona.
 * Vive fuera de la home para que la página principal solo muestre a Meli,
 * sus cuidados y la conversación.
 */
export function AccountPage({
  apiUrl,
  strings,
  me,
  sessionResolving = false,
  onNavigate,
  onProfileUpdated,
  onLogout,
  onDeleted,
}: AccountPageProps) {
  const [memories, setMemories] = useState<UserMemoryResponse[]>([]);
  const [resendNotice, setResendNotice] = useState(false);

  useEffect(() => {
    if (!me) {
      setMemories([]);
      return;
    }
    let cancelled = false;
    void listMyMemories(apiUrl)
      .then((list) => {
        if (!cancelled) setMemories(list);
      })
      .catch(() => {});
    return () => {
      cancelled = true;
    };
  }, [apiUrl, me?.email]);

  async function handleDeleteMemory(memoryId: string) {
    try {
      await deleteMyMemory(apiUrl, memoryId);
      setMemories((current) => current.filter((m) => m.id !== memoryId));
    } catch {
      // Se conserva la lista tal cual si falla.
    }
  }

  function memoryLabel(factType: string) {
    if (factType === "user.name") return strings.memoryUserName;
    if (factType === "user.pet.name") return strings.memoryUserPetName;
    if (factType === "user.pet.breed") return strings.memoryUserPetBreed;
    if (factType === "user.like") return strings.memoryUserLike;
    return factType;
  }

  function handleInitiativeChange(
    next: NonNullable<MeUpdateRequest["initiative_level"]>,
  ) {
    if (!me) return;
    onProfileUpdated({ ...me, initiative_level: next });
    void updateMe(apiUrl, { initiative_level: next })
      .then((profile) => onProfileUpdated(profile))
      .catch(() => {});
  }

  if (!me) {
    return (
      <section className="panel account-page" aria-label={strings.account}>
        <button
          type="button"
          className="account-back"
          onClick={() => onNavigate("/")}
        >
          ← {strings.backHome}
        </button>
        <h2>{strings.account}</h2>
        {sessionResolving ? (
          <p role="status">{strings.accountCheckingSession}</p>
        ) : (
          <AuthNotice
            message={strings.accountLoginRequired}
            actions={[
              { label: strings.login, onClick: () => onNavigate("/login") },
              { label: strings.register, onClick: () => onNavigate("/register") },
            ]}
          />
        )}
      </section>
    );
  }

  return (
    <div className="account-page">
      <div className="account-page-head">
        <button
          type="button"
          className="account-back"
          onClick={() => onNavigate("/")}
        >
          ← {strings.backHome}
        </button>
        <h2>{strings.account}</h2>
      </div>

      <div className="account-grid">
        <section className="panel account-card" aria-label={strings.account}>
          <h3>{strings.account}</h3>
          <p className="account-email">
            {me.email} ·{" "}
            {me.is_email_verified
              ? strings.profileVerified
              : strings.profileNotVerified}
          </p>
          {!me.is_email_verified && (
            <>
              <p className="panel-hint">{strings.emailNotVerified}</p>
              <button
                type="button"
                onClick={() => {
                  void resendVerification(apiUrl, me.email)
                    .then(() => setResendNotice(true))
                    .catch(() => {});
                }}
              >
                {strings.resendVerification}
              </button>
              {resendNotice && (
                <p className="panel-hint" role="status">
                  {strings.resendSent}
                </p>
              )}
            </>
          )}
          <label className="account-field">
            {strings.initiativeLabel}{" "}
            <select
              aria-label={strings.initiativeLabel}
              value={me.initiative_level ?? "balanced"}
              onChange={(event) =>
                handleInitiativeChange(
                  event.target.value as NonNullable<
                    MeUpdateRequest["initiative_level"]
                  >,
                )
              }
            >
              <option value="discreet">{strings.initiativeDiscreet}</option>
              <option value="balanced">{strings.initiativeBalanced}</option>
              <option value="chatty">{strings.initiativeChatty}</option>
            </select>
          </label>
          <p className="panel-hint">{strings.initiativeHint}</p>
          <div className="account-actions">
            <button type="button" onClick={onLogout}>
              {strings.logout}
            </button>
          </div>
        </section>

        <section
          className="panel account-card my-memories"
          aria-label={strings.privateMemoriesTitle}
        >
          <h3>{strings.privateMemoriesTitle}</h3>
          <p className="panel-hint">{strings.privateMemoriesHint}</p>
          {memories.length === 0 ? (
            <p>{strings.privateMemoriesEmpty}</p>
          ) : (
            <ul className="memory-list">
              {memories.map((memory) => (
                <li key={memory.id}>
                  <span>
                    {memoryLabel(memory.fact_type)}:{" "}
                    <strong>{memory.value_text}</strong>
                  </span>
                  <button
                    type="button"
                    onClick={() => void handleDeleteMemory(memory.id)}
                  >
                    {strings.deleteMemory}
                  </button>
                </li>
              ))}
            </ul>
          )}
        </section>

        <section className="panel account-card" aria-label={strings.changePasswordTitle}>
          <h3>{strings.changePasswordTitle}</h3>
          <ChangePasswordForm apiUrl={apiUrl} strings={strings} />
        </section>

        <section
          className="panel account-card danger-zone"
          aria-label={strings.deleteAccountTitle}
        >
          <DeleteAccountForm
            apiUrl={apiUrl}
            strings={strings}
            onDeleted={onDeleted}
          />
        </section>
      </div>
    </div>
  );
}
