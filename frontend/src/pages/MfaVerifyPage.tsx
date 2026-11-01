import { type FormEvent, useState } from "react";
import { Navigate, useNavigate, useSearchParams } from "react-router-dom";

import { api, ApiRequestError, isApiProblem } from "../api/client";
import { nextStepPath, safeNextPath, useAuth } from "../auth/session";
import { ProblemAlert } from "../components/ProblemAlert";
import { useI18n } from "../i18n";
import { LocalizedError } from "../errors";

export function MfaVerifyPage() {
  const { session, setSession } = useAuth();
  const { t } = useI18n();
  const navigate = useNavigate();
  const [searchParams] = useSearchParams();
  const next = safeNextPath(searchParams.get("next"));
  const [code, setCode] = useState("");
  const [error, setError] = useState<Error | null>(null);
  const [busy, setBusy] = useState(false);

  if (!session) {
    return null;
  }
  if (session.next_step !== "MFA_VERIFY") {
    return <Navigate to={nextStepPath(session.next_step, next)} replace />;
  }

  async function onSubmit(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    setBusy(true);
    setError(null);
    try {
      const { data, error: problem, response } = await api.POST("/api/v1/auth/mfa/verify", {
        body: { code },
      });
      if (!data) {
        throw new ApiRequestError(response.status, isApiProblem(problem) ? problem : undefined);
      }
      setSession(data);
      navigate(nextStepPath(data.next_step, next), { replace: true });
    } catch (caught) {
      setError(caught instanceof Error ? caught : new LocalizedError(t("mfaVerify.failed")));
    } finally {
      setBusy(false);
    }
  }

  return (
    <section className="auth-layout auth-layout-narrow">
      <div className="auth-intro">
        <p className="eyebrow">{t("mfaVerify.eyebrow")}</p>
        <h1>{t("mfaVerify.title")}</h1>
        <p className="lede">{t("mfaVerify.lede", { email: session.user.email })}</p>
      </div>
      <div className="auth-card">
        <form className="form-stack" onSubmit={onSubmit}>
          {error ? <ProblemAlert error={error} /> : null}
          <label>
            <span>{t("mfaVerify.code")}</span>
            <input
              inputMode="numeric"
              autoComplete="one-time-code"
              pattern="[0-9 ]{6,12}"
              autoFocus
              required
              value={code}
              onChange={(event) => setCode(event.target.value)}
            />
          </label>
          <button className="button" type="submit" disabled={busy}>
            {busy ? t("common.verifying") : t("mfaVerify.submit")}
          </button>
        </form>
      </div>
    </section>
  );
}
