import { type FormEvent, useState } from "react";
import { Link, Navigate, useNavigate, useSearchParams } from "react-router-dom";

import { nextStepPath, useAuth } from "../auth/session";
import { ProblemAlert } from "../components/ProblemAlert";
import { useI18n } from "../i18n";
import { LocalizedError } from "../errors";

function safeNextPath(value: string | null): string {
  if (value && value.startsWith("/") && !value.startsWith("//")) {
    return value;
  }
  return "/";
}

export function LoginPage() {
  const { session, login } = useAuth();
  const { t } = useI18n();
  const navigate = useNavigate();
  const [searchParams] = useSearchParams();
  const next = safeNextPath(searchParams.get("next"));
  const [loginId, setLoginId] = useState("");
  const [password, setPassword] = useState("");
  const [error, setError] = useState<Error | null>(null);
  const [busy, setBusy] = useState(false);

  if (session) {
    return (
      <Navigate
        to={nextStepPath(session.next_step) === "/" ? next : nextStepPath(session.next_step)}
        replace
      />
    );
  }

  async function onSubmit(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    setBusy(true);
    setError(null);
    try {
      const state = await login(loginId, password);
      navigate(nextStepPath(state.next_step) === "/" ? next : nextStepPath(state.next_step), {
        replace: true,
      });
    } catch (caught) {
      setError(caught instanceof Error ? caught : new LocalizedError(t("login.failed")));
    } finally {
      setBusy(false);
    }
  }

  return (
    <section className="auth-layout login-layout">
      <div className="auth-intro login-intro">
        <p className="eyebrow">{t("app.name")} · {t("app.brandSubtitle")}</p>
        <p className="login-statement">{t("login.statement")}</p>
        <p className="lede">{t("login.lede")}</p>
        <div className="auth-hint">
          <h2>{t("login.hintTitle")}</h2>
          <p>{t("login.hintBody")}</p>
        </div>
      </div>

      <div className="auth-card">
        <div className="auth-card-heading">
          <p className="eyebrow">{t("login.eyebrow")}</p>
          <h1>{t("login.title")}</h1>
        </div>
        <form className="form-stack" onSubmit={onSubmit}>
          {error ? <ProblemAlert error={error} /> : null}
          <label>
            <span>{t("login.userId")}</span>
            <input
              type="text"
              name="login_id"
              autoComplete="username"
              required
              value={loginId}
              onChange={(event) => setLoginId(event.target.value)}
            />
          </label>
          <label>
            <span>{t("login.password")}</span>
            <input
              type="password"
              name="password"
              autoComplete="current-password"
              required
              value={password}
              onChange={(event) => setPassword(event.target.value)}
            />
          </label>
          <button className="button" type="submit" disabled={busy}>
            {busy ? t("login.submitting") : t("login.submit")}
          </button>
        </form>
        <div className="auth-links">
          <Link to="/activate">{t("login.activate")}</Link>
          <Link to="/reset-password">{t("login.reset")}</Link>
        </div>
      </div>
    </section>
  );
}
