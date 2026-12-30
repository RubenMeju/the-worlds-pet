interface AuthNoticeProps {
  /** Texto ya localizado que explica por qué no se puede interactuar. */
  message: string;
  /** Acciones disponibles (p. ej. iniciar sesión, reenviar verificación). */
  actions: Array<{ label: string; onClick: () => void }>;
}

/**
 * Aviso accionable cuando el composer está bloqueado por sesión/correo.
 * Puro (sin efectos): el padre decide qué mensaje y qué botones mostrar.
 */
export function AuthNotice({ message, actions }: AuthNoticeProps) {
  return (
    <div className="auth-notice" role="note">
      <p className="auth-notice-text">{message}</p>
      <div className="auth-notice-actions">
        {actions.map((action) => (
          <button key={action.label} type="button" onClick={action.onClick}>
            {action.label}
          </button>
        ))}
      </div>
    </div>
  );
}
