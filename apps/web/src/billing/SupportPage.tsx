import type { LocaleStrings } from "../i18n/locales.js";

export interface SupportPageProps {
  strings: LocaleStrings;
  isAuthenticated: boolean;
  onNavigate: (path: string) => void;
}

/**
 * Página /support (Fase F0 de monetización): vista informativa.
 *
 * Presenta qué es Meli y los tres niveles previstos (Gratuito, Mecenas y
 * Amigo) sin checkout real: Mecenas y Amigo aparecen como «Próximamente».
 * No hace ninguna llamada de pago ni recoge datos de tarjeta. La
 * especificación normativa vive en docs/product/MONETIZATION_SPEC.md.
 */
export function SupportPage({ strings, isAuthenticated, onNavigate }: SupportPageProps) {
  return (
    <div className="support-page">
      <div className="account-page-head">
        <button
          type="button"
          className="account-back"
          onClick={() => onNavigate("/")}
        >
          ← {strings.backHome}
        </button>
        <h2>{strings.supportTitle}</h2>
      </div>

      <section className="panel support-hero" aria-label={strings.supportWhatIsTitle}>
        <div className="support-hero-copy">
          <p className="support-intro">{strings.supportIntro}</p>
          <h3>{strings.supportWhatIsTitle}</h3>
          <ul className="support-what-list">
            <li>{strings.supportWhatIsMeli}</li>
            <li>{strings.supportWhatIsLearn}</li>
            <li>{strings.supportWhatIsCosts}</li>
          </ul>
        </div>
        <img
          className="support-hero-avatar"
          src="/pet/avatars/pip-v4.png"
          alt={strings.supportAvatarAlt}
          width={224}
          height={224}
        />
      </section>

      <p className="panel support-free-memory" role="note">
        {strings.supportFreeMemory}
      </p>

      <p className="panel support-coming-soon" role="status">
        {strings.supportComingSoonHint}
      </p>

      <div className="support-grid">
        <section className="panel support-card" aria-label={strings.supportFreeTitle}>
          <h3>{strings.supportFreeTitle}</h3>
          <p className="support-badge">{strings.supportFreeBadge}</p>
          <p>{strings.supportFreeDesc}</p>
          <ul>
            <li>{strings.supportFreeFeatureDiary}</li>
            <li>{strings.supportFreeFeatureCare}</li>
            <li>{strings.supportFreeFeatureTalk}</li>
            <li>{strings.supportFreeFeatureTeach}</li>
          </ul>
          <button
            type="button"
            onClick={() => onNavigate(isAuthenticated ? "/" : "/register")}
          >
            {strings.supportFreeCta}
          </button>
        </section>

        <section className="panel support-card" aria-label={strings.supportPatronTitle}>
          <h3>{strings.supportPatronTitle}</h3>
          <p className="support-badge">{strings.supportPatronBadge}</p>
          <p>{strings.supportPatronDesc}</p>
          <ul>
            <li>{strings.supportPatronFeatureRecognition}</li>
            <li>{strings.supportPatronFeatureGifts}</li>
            <li>{strings.supportPatronFeatureCosts}</li>
          </ul>
          <p className="support-soon-badge">{strings.supportComingSoon}</p>
        </section>

        <section className="panel support-card" aria-label={strings.supportFriendTitle}>
          <h3>{strings.supportFriendTitle}</h3>
          <p className="support-badge">{strings.supportFriendBadge}</p>
          <p>{strings.supportFriendDesc}</p>
          <ul>
            <li>{strings.supportFriendFeatureMoreUse}</li>
            <li>{strings.supportFriendFeatureVoice}</li>
            <li>{strings.supportFriendFeaturePriority}</li>
            <li>{strings.supportFriendFeaturePrivateMemory}</li>
          </ul>
          <p className="support-soon-badge">{strings.supportComingSoon}</p>
        </section>
      </div>

      <section className="panel support-never" aria-label={strings.supportNeverTitle}>
        <h3>{strings.supportNeverTitle}</h3>
        <ul>
          <li>{strings.supportNeverMemory}</li>
          <li>{strings.supportNeverInfluence}</li>
          <li>{strings.supportNeverPrivacy}</li>
        </ul>
      </section>

      <section className="panel support-faq" aria-label={strings.supportFaqTitle}>
        <h3>{strings.supportFaqTitle}</h3>
        <details>
          <summary>{strings.supportFaqFreeQ}</summary>
          <p>{strings.supportFaqFree}</p>
        </details>
        <details>
          <summary>{strings.supportFaqInfluenceQ}</summary>
          <p>{strings.supportFaqInfluence}</p>
        </details>
        <details>
          <summary>{strings.supportFaqWhenQ}</summary>
          <p>{strings.supportFaqTransparency}</p>
        </details>
      </section>
    </div>
  );
}
