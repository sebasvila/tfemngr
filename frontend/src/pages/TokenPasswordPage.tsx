import { type FormEvent, useState } from "react";
import { Link, useSearchParams } from "react-router-dom";

import { api, ApiRequestError, isApiProblem } from "../api/client";
import { ProblemAlert } from "../components/ProblemAlert";
import { useI18n } from "../i18n";
import { LocalizedError } from "../errors";

type Mode = "activate" | "reset";

export function TokenPasswordPage({ mode }: { mode: Mode }) {
  const { t } = useI18n();
  const [searchParams] = useSearchParams();
  const [token, setToken] = useState(searchParams.get("token") ?? "");
  const [password, setPassword] = useState("");
  const [confirmation, setConfirmation] = useState("");
  const [error, setError] = useState<Error | null>(null);
  const [success, setSuccess] = useState(false);
  const [busy, setBusy] = useState(false);

  const copy =
    mode === "activate"
      ? {
          eyebrow: t("token.activate.eyebrow"),
          title: t("token.activate.title"),
          lede: t("token.activate.lede"),
          action: t("token.activate.action"),
        }
      : {
          eyebrow: t("token.reset.eyebrow"),
          title: t("token.reset.title"),
          lede: t("token.reset.lede"),
          action: t("token.reset.action"),
        };

  async function onSubmit(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    setError(null);
    if (password !== confirmation) {
      setError(new LocalizedError(t("token.mismatch")));
      return;
    }
    setBusy(true);
    try {
      let ok = false;
      let status = 500;
      let problem: unknown;
      if (mode === "activate") {
        const result = await api.POST("/api/v1/auth/activate", {
          body: { token, password },
        });
        ok = result.response.ok;
        status = result.response.status;
        problem = result.error;
      } else {
        const result = await api.POST("/api/v1/auth/reset-password", {
          body: { token, new_password: password },
        });
        ok = result.response.ok;
        status = result.response.status;
        problem = result.error;
      }
      if (!ok) {
        throw new ApiRequestError(status, isApiProblem(problem) ? problem : undefined);
      }
      setSuccess(true);
      setPassword("");
      setConfirmation("");
    } catch (caught) {
      setError(caught instanceof Error ? caught : new LocalizedError(t("token.failed")));
    } finally {
      setBusy(false);
    }
  }

  if (success) {
    return (
      <section className="auth-layout auth-layout-narrow">
        <div className="auth-intro">
          <p className="eyebrow">{t("token.completeEyebrow")}</p>
          <h1>{t("token.readyTitle")}</h1>
          <p className="lede">{t("token.readyDetail")}</p>
        </div>
        <div className="auth-card">
          <p className="form-success" role="status">
            {mode === "activate" ? t("token.activated") : t("token.resetDone")}
          </p>
          <Link className="button" to="/login">
            {t("token.continue")}
          </Link>
        </div>
      </section>
    );
  }

  return (
    <section className="auth-layout">
      <div className="auth-intro">
        <p className="eyebrow">{copy.eyebrow}</p>
        <h1>{copy.title}</h1>
        <p className="lede">{copy.lede}</p>
      </div>
      <div className="auth-card">
        <form className="form-stack" onSubmit={onSubmit}>
          {error ? <ProblemAlert error={error} /> : null}
          <label>
            <span>{t("token.token")}</span>
            <input
              required
              value={token}
              onChange={(event) => setToken(event.target.value)}
            />
          </label>
          <label>
            <span>{t("token.newPassword")}</span>
            <input
              type="password"
              autoComplete="new-password"
              required
              value={password}
              onChange={(event) => setPassword(event.target.value)}
            />
          </label>
          <label>
            <span>{t("token.repeat")}</span>
            <input
              type="password"
              autoComplete="new-password"
              required
              value={confirmation}
              onChange={(event) => setConfirmation(event.target.value)}
            />
          </label>
          <button className="button" type="submit" disabled={busy}>
            {busy ? t("common.saving") : copy.action}
          </button>
        </form>
      </div>
    </section>
  );
}
