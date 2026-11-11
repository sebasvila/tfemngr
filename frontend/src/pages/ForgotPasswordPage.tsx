import { type FormEvent, useState } from "react";
import { Link } from "react-router-dom";

import { ProblemAlert } from "../components/ProblemAlert";
import { LocalizedError } from "../errors";
import { requestPasswordReset } from "../features/auth/api";
import { useI18n } from "../i18n";

export function ForgotPasswordPage() {
  const { t } = useI18n();
  const [identifier, setIdentifier] = useState("");
  const [error, setError] = useState<Error | null>(null);
  const [sent, setSent] = useState(false);
  const [busy, setBusy] = useState(false);

  async function onSubmit(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    setBusy(true);
    setError(null);
    try {
      await requestPasswordReset(identifier);
      setSent(true);
    } catch (caught) {
      setError(caught instanceof Error ? caught : new LocalizedError(t("forgot.failed")));
    } finally {
      setBusy(false);
    }
  }

  return (
    <section className="auth-layout auth-layout-narrow">
      <div className="auth-intro">
        <p className="eyebrow">{t("forgot.eyebrow")}</p>
        <h1>{t("forgot.title")}</h1>
        <p className="lede">{t("forgot.lede")}</p>
      </div>
      <div className="auth-card">
        {sent ? (
          <>
            <p className="form-success" role="status">
              {t("forgot.sent")}
            </p>
            <Link className="button" to="/login">
              {t("forgot.back")}
            </Link>
          </>
        ) : (
          <form className="form-stack" onSubmit={onSubmit}>
            {error ? <ProblemAlert error={error} /> : null}
            <label>
              <span>{t("forgot.identifier")}</span>
              <input
                required
                value={identifier}
                autoComplete="username"
                onChange={(event) => setIdentifier(event.target.value)}
              />
            </label>
            <button className="button" type="submit" disabled={busy}>
              {busy ? t("common.sending") : t("forgot.action")}
            </button>
            <Link to="/login">{t("forgot.back")}</Link>
          </form>
        )}
      </div>
    </section>
  );
}
