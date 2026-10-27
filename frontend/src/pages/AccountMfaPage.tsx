import { type FormEvent, useState } from "react";
import { Link, Navigate } from "react-router-dom";

import { api, ApiRequestError, isApiProblem } from "../api/client";
import { useAuth } from "../auth/session";
import { ProblemAlert } from "../components/ProblemAlert";
import { useI18n } from "../i18n";
import { LocalizedError } from "../errors";

type SetupMaterial = {
  secret: string;
  uri: string;
};

export function AccountMfaPage() {
  const { session, setSession } = useAuth();
  const { t } = useI18n();
  const [material, setMaterial] = useState<SetupMaterial | null>(null);
  const [code, setCode] = useState("");
  const [password, setPassword] = useState("");
  const [error, setError] = useState<Error | null>(null);
  const [success, setSuccess] = useState<string | null>(null);
  const [busy, setBusy] = useState(false);

  if (!session) {
    return null;
  }
  if (session.next_step === "MFA_VERIFY") {
    return <Navigate to="/mfa" replace />;
  }

  const superuser = session.user.roles.includes("SUPERUSER");

  async function startSetup() {
    setBusy(true);
    setError(null);
    setSuccess(null);
    try {
      const { data, error: problem, response } = await api.POST("/api/v1/auth/mfa/setup");
      if (!data) {
        throw new ApiRequestError(response.status, isApiProblem(problem) ? problem : undefined);
      }
      setMaterial({ secret: data.secret, uri: data.otpauth_uri });
    } catch (caught) {
      setError(caught instanceof Error ? caught : new LocalizedError(t("mfa.setupFailed")));
    } finally {
      setBusy(false);
    }
  }

  async function enableMfa(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    setBusy(true);
    setError(null);
    try {
      const { data, error: problem, response } = await api.POST("/api/v1/auth/mfa/enable", {
        body: { code },
      });
      if (!data) {
        throw new ApiRequestError(response.status, isApiProblem(problem) ? problem : undefined);
      }
      setSession(data);
      setMaterial(null);
      setCode("");
      setSuccess(t("mfa.enabledSuccess"));
    } catch (caught) {
      setError(caught instanceof Error ? caught : new LocalizedError(t("mfa.verifyFailed")));
    } finally {
      setBusy(false);
    }
  }

  async function disableMfa(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    setBusy(true);
    setError(null);
    try {
      const { data, error: problem, response } = await api.POST("/api/v1/auth/mfa/disable", {
        body: { current_password: password, code },
      });
      if (!data) {
        throw new ApiRequestError(response.status, isApiProblem(problem) ? problem : undefined);
      }
      setSession(data);
      setPassword("");
      setCode("");
      setSuccess(t("mfa.disabledSuccess"));
    } catch (caught) {
      setError(caught instanceof Error ? caught : new LocalizedError(t("mfa.disableFailed")));
    } finally {
      setBusy(false);
    }
  }

  return (
    <section className="page-stack">
      <div className="hero">
        <p className="eyebrow">{t("mfa.eyebrow")}</p>
        <h1>{t("mfa.title")}</h1>
        <p className="lede">{t("mfa.lede")}</p>
      </div>

      <div className="content-grid">
        <article className="panel">
          {error ? <ProblemAlert error={error} /> : null}
          {success ? (
            <p className="form-success" role="status">
              {success}
            </p>
          ) : null}

          {session.user.mfa_enabled ? (
            <>
              <div className="panel-heading">
                <div>
                  <p className="panel-kicker">{t("mfa.statusEyebrow")}</p>
                  <h2>{t("mfa.enabledTitle")}</h2>
                </div>
                <span className="status-badge status-badge-ok">{t("mfa.protected")}</span>
              </div>
              {superuser ? (
                <p>{t("mfa.superuserCannotDisable")}</p>
              ) : (
                <form className="form-stack" onSubmit={disableMfa}>
                  <p>{t("mfa.disableIntro")}</p>
                  <label>
                    <span>{t("mfa.currentPassword")}</span>
                    <input
                      type="password"
                      autoComplete="current-password"
                      required
                      value={password}
                      onChange={(event) => setPassword(event.target.value)}
                    />
                  </label>
                  <label>
                    <span>{t("mfa.code")}</span>
                    <input
                      inputMode="numeric"
                      autoComplete="one-time-code"
                      pattern="[0-9 ]{6,12}"
                      required
                      value={code}
                      onChange={(event) => setCode(event.target.value)}
                    />
                  </label>
                  <button className="button button-secondary" type="submit" disabled={busy}>
                    {t("mfa.disable")}
                  </button>
                </form>
              )}
            </>
          ) : material ? (
            <form className="form-stack" onSubmit={enableMfa}>
              <p className="panel-kicker">{t("mfa.step2")}</p>
              <h2>{t("mfa.confirmTitle")}</h2>
              <p>{t("mfa.confirmBody")}</p>
              <dl className="facts">
                <div>
                  <dt>{t("mfa.secret")}</dt>
                  <dd>
                    <code>{material.secret}</code>
                  </dd>
                </div>
                <div>
                  <dt>{t("mfa.uri")}</dt>
                  <dd>
                    <code className="break-code">{material.uri}</code>
                  </dd>
                </div>
              </dl>
              <label>
                <span>{t("mfa.code")}</span>
                <input
                  inputMode="numeric"
                  autoComplete="one-time-code"
                  pattern="[0-9 ]{6,12}"
                  required
                  value={code}
                  onChange={(event) => setCode(event.target.value)}
                />
              </label>
              <button className="button" type="submit" disabled={busy}>
                {busy ? t("common.verifying") : t("mfa.enable")}
              </button>
            </form>
          ) : (
            <>
              <p className="panel-kicker">{t("mfa.step1")}</p>
              <h2>{t("mfa.startTitle")}</h2>
              <p>{t("mfa.startBody")}</p>
              <button className="button" type="button" onClick={() => void startSetup()} disabled={busy}>
                {busy ? t("common.starting") : t("mfa.start")}
              </button>
            </>
          )}
        </article>

        <aside className="panel panel-note">
          <p className="panel-kicker">{t("mfa.recoveryEyebrow")}</p>
          <h2>{t("mfa.recoveryTitle")}</h2>
          <p>{t("mfa.recoveryBody")}</p>
          {session.next_step ? (
            <p className="form-success">
              {t("mfa.requiredNow")} <Link to="/mfa">{t("mfa.finishLink")}</Link>.
            </p>
          ) : null}
          <Link className="button button-secondary" to="/account/password">
            {t("mfa.changePassword")}
          </Link>
        </aside>
      </div>
    </section>
  );
}
