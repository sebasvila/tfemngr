import { type FormEvent, useState } from "react";
import { Link, Navigate, useNavigate } from "react-router-dom";

import { api, ApiRequestError, isApiProblem } from "../api/client";
import { nextStepPath, useAuth, type SessionState } from "../auth/session";
import { ProblemAlert } from "../components/ProblemAlert";
import { useI18n } from "../i18n";
import { LocalizedError } from "../errors";

export function AccountPasswordPage() {
  const { session, setSession } = useAuth();
  const { t } = useI18n();
  const navigate = useNavigate();
  const [currentPassword, setCurrentPassword] = useState("");
  const [newPassword, setNewPassword] = useState("");
  const [confirmation, setConfirmation] = useState("");
  const [error, setError] = useState<Error | null>(null);
  const [success, setSuccess] = useState(false);
  const [busy, setBusy] = useState(false);

  if (!session) {
    return null;
  }
  if (session.next_step === "MFA_VERIFY") {
    return <Navigate to="/mfa" replace />;
  }

  async function onSubmit(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    setError(null);
    setSuccess(false);
    if (newPassword !== confirmation) {
      setError(new LocalizedError(t("password.mismatch")));
      return;
    }
    setBusy(true);
    try {
      const { data, error: problem, response } = await api.POST(
        "/api/v1/auth/change-password",
        {
          body: {
            current_password: currentPassword,
            new_password: newPassword,
          },
        },
      );
      if (!data) {
        throw new ApiRequestError(
          response.status,
          isApiProblem(problem) ? problem : undefined,
        );
      }
      const updated: SessionState = data;
      setSession(updated);
      setCurrentPassword("");
      setNewPassword("");
      setConfirmation("");
      setSuccess(true);
      if (updated.next_step && updated.next_step !== "MFA_VERIFY") {
        navigate(nextStepPath(updated.next_step));
      }
    } catch (caught) {
      setError(caught instanceof Error ? caught : new LocalizedError(t("password.failed")));
    } finally {
      setBusy(false);
    }
  }

  return (
    <section className="page-stack">
      <div className="hero">
        <p className="eyebrow">{t("password.eyebrow")}</p>
        <h1>{t("password.title")}</h1>
        <p className="lede">
          {session.user.must_change_password
            ? t("password.ledeRequired")
            : t("password.ledeOptional")}
        </p>
      </div>

      <div className="content-grid">
        <article className="panel">
          <form className="form-stack" onSubmit={onSubmit}>
            {error ? <ProblemAlert error={error} /> : null}
            {success ? (
              <p className="form-success" role="status">
                {t("password.success")}
              </p>
            ) : null}
            <label>
              <span>{t("password.current")}</span>
              <input
                type="password"
                autoComplete="current-password"
                required
                value={currentPassword}
                onChange={(event) => setCurrentPassword(event.target.value)}
              />
            </label>
            <label>
              <span>{t("password.new")}</span>
              <input
                type="password"
                autoComplete="new-password"
                required
                value={newPassword}
                onChange={(event) => setNewPassword(event.target.value)}
              />
            </label>
            <label>
              <span>{t("password.repeat")}</span>
              <input
                type="password"
                autoComplete="new-password"
                required
                value={confirmation}
                onChange={(event) => setConfirmation(event.target.value)}
              />
            </label>
            <button className="button" type="submit" disabled={busy}>
              {busy ? t("password.changing") : t("password.submit")}
            </button>
          </form>
        </article>

        <aside className="panel panel-note">
          <p className="panel-kicker">{t("password.policyEyebrow")}</p>
          <h2>{t("password.policyTitle")}</h2>
          <ul className="plain-list">
            <li>{t("password.policyLength")}</li>
            <li>{t("password.policyClasses")}</li>
            <li>{t("password.policyCommon")}</li>
            <li>{t("password.policyDifferent")}</li>
          </ul>
          <p>
            {t("password.afterChange")}{" "}
            <Link to="/account/mfa">{t("password.afterChangeLink")}</Link>{" "}
            {t("password.afterChangeSuffix")}
          </p>
        </aside>
      </div>
    </section>
  );
}
