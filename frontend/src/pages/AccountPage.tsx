import { Link } from "react-router-dom";

import { enabledProfiles, useAuth, type UserRead } from "../auth/session";
import { useI18n } from "../i18n";
import { LANGUAGE_KEYS } from "../i18n/labels";
import { formatSchoolDateTime } from "../i18n/format";
import { PROFILE_LABEL_KEYS, ROLE_LABEL_KEYS } from "../i18n/roles";
import type { TranslationKey } from "../i18n/resources";

const STATUS_KEYS: Record<UserRead["status"], TranslationKey> = {
  PENDING_FIRST_LOGIN: "userStatus.PENDING_FIRST_LOGIN",
  ACTIVE: "userStatus.ACTIVE",
  DISABLED: "userStatus.DISABLED",
};

export function AccountPage() {
  const { session } = useAuth();
  const { t, locale } = useI18n();

  if (!session) {
    return null;
  }

  const superuser = session.user.roles.includes("SUPERUSER");
  const profiles = enabledProfiles(session.user);
  const mfaEligible = profiles.includes("STAFF") || profiles.includes("TEACHER");
  const showMfaCard =
    mfaEligible && (session.user.mfa_required || session.user.mfa_enabled);
  const accountStatusTone =
    session.user.status === "ACTIVE"
      ? "status-badge-ok"
      : session.user.status === "DISABLED"
        ? "status-badge-error"
        : "status-badge-pending";
  const mfaStatusLabel = session.user.mfa_enabled
    ? t("mfa.protected")
    : session.user.mfa_required
      ? t("security.mfaRequired")
      : t("security.mfaNotUsed");
  const mfaStatusTone = session.user.mfa_enabled
    ? "status-badge-ok"
    : session.user.mfa_required
      ? "status-badge-pending"
      : "status-badge-neutral";

  return (
    <section className="page-stack">
      <article className="panel account-summary" aria-labelledby="account-summary-heading">
        <div className="account-summary-head">
          <span className="account-summary-avatar" aria-hidden="true">
            {session.user.display_name.slice(0, 2).toUpperCase()}
          </span>
          <div className="account-summary-identity">
            <p className="panel-kicker">{t("security.accountKicker")}</p>
            <h2 className="panel-title" id="account-summary-heading">{session.user.display_name}</h2>
            <p>{session.user.email}</p>
          </div>
          <span className={`status-badge ${accountStatusTone}`}>
            {t(STATUS_KEYS[session.user.status])}
          </span>
        </div>
        <dl className="account-summary-grid">
          <div>
            <dt>{t("security.loginId")}</dt>
            <dd><code>{session.user.login_id}</code></dd>
          </div>
          <div>
            <dt>{t("security.profiles")}</dt>
            <dd>
              {profiles.length > 0 ? (
                <span className="role-tags">
                  {profiles.map((profile) => (
                    <span className="role-tag" key={profile}>
                      {t(PROFILE_LABEL_KEYS[profile])}
                    </span>
                  ))}
                </span>
              ) : (
                t("security.noProfiles")
              )}
            </dd>
          </div>
          {session.user.student_degree ? (
            <div>
              <dt>{t("security.degree")}</dt>
              <dd>
                {session.user.student_degree.code} · {session.user.student_degree.name}
              </dd>
            </div>
          ) : null}
          {profiles.includes("TEACHER") ? (
            <div>
              <dt>{t("security.knowledgeAreas")}</dt>
              <dd>
                {(session.user.teacher_areas ?? []).length > 0 ? (
                  <span className="role-tags">
                    {(session.user.teacher_areas ?? []).map((area) => (
                      <span className="role-tag" key={area.id}>
                        {area.code} · {area.name}
                      </span>
                    ))}
                  </span>
                ) : (
                  t("security.noKnowledgeAreas")
                )}
              </dd>
            </div>
          ) : null}
          <div>
            <dt>{t("security.roles")}</dt>
            <dd>
              {session.user.roles.length > 0 ? (
                <span className="role-tags">
                  {session.user.roles.map((role) => (
                    <span className="role-tag" key={role}>
                      {t(ROLE_LABEL_KEYS[role])}
                    </span>
                  ))}
                </span>
              ) : (
                t("security.noRoles")
              )}
            </dd>
          </div>
          <div>
            <dt>{t("security.locale")}</dt>
            <dd>{t(LANGUAGE_KEYS[session.user.locale])}</dd>
          </div>
          {mfaEligible ? (
            <div>
              <dt>{t("security.mfa")}</dt>
              <dd>{mfaStatusLabel}</dd>
            </div>
          ) : null}
          {session.user.id_card_number ? (
            <div>
              <dt>{t("security.idCard")}</dt>
              <dd>{session.user.id_card_number}</dd>
            </div>
          ) : null}
          {session.user.registrar_user_id ? (
            <div>
              <dt>{t("security.registrar")}</dt>
              <dd>{session.user.registrar_user_id}</dd>
            </div>
          ) : null}
          <div>
            <dt>{t("security.lastSignIn")}</dt>
            <dd>
              {session.user.last_login_at
                ? formatSchoolDateTime(session.user.last_login_at, locale)
                : t("adminUsers.never")}
            </dd>
          </div>
          <div>
            <dt>{t("security.createdAt")}</dt>
            <dd>{formatSchoolDateTime(session.user.created_at, locale)}</dd>
          </div>
          {session.user.access_expires_at ? (
            <div>
              <dt>{t("security.accessExpiresAt")}</dt>
              <dd>{formatSchoolDateTime(session.user.access_expires_at, locale)}</dd>
            </div>
          ) : null}
        </dl>
      </article>

      <div className={`security-actions${showMfaCard ? "" : " is-single"}`}>
        <article className="panel security-card password-card">
          <div className="panel-heading">
            <div>
              <p className="panel-kicker">{t("security.signInKicker")}</p>
              <h2>{t("security.passwordTitle")}</h2>
            </div>
            {session.user.must_change_password ? (
              <span className="status-badge status-badge-pending">
                {t("security.passwordChangeStatus")}
              </span>
            ) : null}
          </div>
          <p className="security-card-copy">
            {session.user.must_change_password
              ? t("security.passwordChangeRequired")
              : t("security.passwordBody")}
          </p>
          <div className="security-card-action">
            <Link className="button button-secondary" to="/account/password">
              {t("mfa.changePassword")}
            </Link>
          </div>
        </article>

        {showMfaCard ? (
          <article className="panel security-card mfa-card">
            <div className="panel-heading">
              <div>
                <p className="panel-kicker">{t("security.signInKicker")}</p>
                <h2>{t("mfa.title")}</h2>
              </div>
              <span className={`status-badge ${mfaStatusTone}`}>
                {mfaStatusLabel}
              </span>
            </div>

            {session.user.mfa_enabled ? (
              <>
                <p className="security-card-copy">
                  {superuser
                    ? t("mfa.superuserCannotDisable")
                    : t("mfa.managedByAdmin")}
                </p>
                <div className="security-recovery-note">
                  <strong>{t("mfa.recoveryTitle")}</strong>
                  <p>{t("mfa.recoveryBody")}</p>
                </div>
              </>
            ) : (
              <>
                <p className="security-card-copy">{t("mfa.requiredByPolicy")}</p>
                <div className="security-card-action">
                  <Link className="button button-secondary" to="/mfa/setup">
                    {t("mfaSetup.nav")}
                  </Link>
                </div>
              </>
            )}
          </article>
        ) : null}
      </div>
    </section>
  );
}
