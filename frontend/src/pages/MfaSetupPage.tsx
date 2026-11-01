import { QRCodeSVG } from "qrcode.react";
import { type FormEvent, useEffect, useRef, useState } from "react";
import { Navigate, useNavigate, useSearchParams } from "react-router-dom";

import { api, ApiRequestError, isApiProblem } from "../api/client";
import { nextStepPath, safeNextPath, useAuth } from "../auth/session";
import { ProblemAlert } from "../components/ProblemAlert";
import { LocalizedError } from "../errors";
import { useI18n } from "../i18n";

type SetupStep = "prepare" | "connect" | "verify" | "done";

type SetupMaterial = {
  secret: string;
  uri: string;
};

const STEP_ORDER: Exclude<SetupStep, "done">[] = ["prepare", "connect", "verify"];
const STEP_LABEL_KEYS = ["mfaSetup.step1", "mfaSetup.step2", "mfaSetup.step3"] as const;
const STEP_DETAIL_KEYS = [
  "mfaSetup.step1Detail",
  "mfaSetup.step2Detail",
  "mfaSetup.step3Detail",
] as const;

function formatSecret(secret: string): string {
  return secret.replace(/(.{4})/g, "$1 ").trim();
}

export function MfaSetupPage() {
  const { session, setSession } = useAuth();
  const { t } = useI18n();
  const navigate = useNavigate();
  const [searchParams] = useSearchParams();
  const returnTo = safeNextPath(searchParams.get("next"));
  const [step, setStep] = useState<SetupStep>("prepare");
  const [material, setMaterial] = useState<SetupMaterial | null>(null);
  const [code, setCode] = useState("");
  const [error, setError] = useState<Error | null>(null);
  const [busy, setBusy] = useState(false);
  const [copyState, setCopyState] = useState<"idle" | "copied" | "failed">("idle");
  const headingRef = useRef<HTMLHeadingElement>(null);

  useEffect(() => {
    headingRef.current?.focus({ preventScroll: true });
  }, [step]);

  if (!session) {
    return null;
  }
  if (session.next_step === "MFA_VERIFY") {
    return <Navigate to={nextStepPath("MFA_VERIFY", returnTo)} replace />;
  }
  if (step !== "done" && session.next_step !== "MFA_SETUP") {
    return (
      <Navigate
        to={session.next_step ? nextStepPath(session.next_step, returnTo) : "/account/mfa"}
        replace
      />
    );
  }

  const currentStepIndex = step === "done" ? STEP_ORDER.length : STEP_ORDER.indexOf(step);

  function goToStep(next: SetupStep) {
    setError(null);
    setCopyState("idle");
    setStep(next);
  }

  async function startSetup() {
    setBusy(true);
    setError(null);
    setCopyState("idle");
    try {
      const { data, error: problem, response } = await api.POST("/api/v1/auth/mfa/setup");
      if (!data) {
        throw new ApiRequestError(response.status, isApiProblem(problem) ? problem : undefined);
      }
      setMaterial({ secret: data.secret, uri: data.otpauth_uri });
      goToStep("connect");
    } catch (caught) {
      setError(caught instanceof Error ? caught : new LocalizedError(t("mfaSetup.setupFailed")));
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
      setStep("done");
    } catch (caught) {
      setError(caught instanceof Error ? caught : new LocalizedError(t("mfaSetup.verifyFailed")));
    } finally {
      setBusy(false);
    }
  }

  async function copySecret() {
    if (!material) {
      return;
    }
    try {
      await navigator.clipboard.writeText(material.secret);
      setCopyState("copied");
    } catch {
      setCopyState("failed");
    }
  }

  const stepNumber = step === "done" ? 3 : STEP_ORDER.indexOf(step) + 1;
  const heading =
    step === "prepare"
      ? t("mfaSetup.prepareTitle")
      : step === "connect"
        ? t("mfaSetup.connectTitle")
        : step === "verify"
          ? t("mfaSetup.confirmTitle")
          : t("mfaSetup.doneTitle");

  return (
    <section className="auth-layout mfa-setup-layout">
      <div className="auth-intro mfa-setup-intro">
        <p className="eyebrow">{t("mfaSetup.eyebrow")}</p>
        <h1>{t("mfaSetup.title")}</h1>
        <p className="lede">{t("mfaSetup.lede")}</p>
        <ol className="mfa-setup-steps" aria-label={t("mfaSetup.progress")}>
          {STEP_ORDER.map((item, index) => {
            const state =
              step === "done" || currentStepIndex > index
                ? "is-complete"
                : currentStepIndex === index
                  ? "is-current"
                  : "";
            return (
              <li
                key={item}
                className={state}
                aria-current={state === "is-current" ? "step" : undefined}
              >
                <span className="mfa-setup-step-number" aria-hidden="true">
                  {index + 1}
                </span>
                <span>
                  <strong>{t(STEP_LABEL_KEYS[index])}</strong>
                  <small>{t(STEP_DETAIL_KEYS[index])}</small>
                </span>
              </li>
            );
          })}
        </ol>
      </div>

      <article className="auth-card mfa-setup-card" aria-live="polite">
        {step === "done" ? (
          <div className="mfa-setup-done-mark" aria-hidden="true">
            ✓
          </div>
        ) : null}
        <div className="mfa-setup-card-heading">
          <p className="panel-kicker">
            {step === "done"
              ? t("mfaSetup.complete")
              : t("mfaSetup.stepOf", { current: stepNumber, total: STEP_ORDER.length })}
          </p>
          <h2 ref={headingRef} tabIndex={-1}>
            {heading}
          </h2>
          {step === "prepare" ? <p>{t("mfaSetup.prepareBody")}</p> : null}
          {step === "connect" ? <p>{t("mfaSetup.connectBody")}</p> : null}
          {step === "verify" ? <p>{t("mfaSetup.confirmBody")}</p> : null}
          {step === "done" ? <p>{t("mfaSetup.doneBody")}</p> : null}
        </div>

        {error ? <ProblemAlert error={error} /> : null}

        {step === "prepare" ? (
          <>
            <ul className="mfa-setup-checklist">
              <li>{t("mfaSetup.needApp")}</li>
              <li>{t("mfaSetup.needTime")}</li>
              <li>{t("mfaSetup.needKey")}</li>
            </ul>
            <div className="mfa-setup-actions">
              <button className="button" type="button" onClick={() => void startSetup()} disabled={busy}>
                {busy ? t("common.starting") : t("mfaSetup.start")}
              </button>
            </div>
          </>
        ) : null}

        {step === "connect" && material ? (
          <>
            <div className="mfa-setup-qr-row">
              <div className="mfa-setup-qr">
                <QRCodeSVG
                  value={material.uri}
                  size={132}
                  level="M"
                  marginSize={1}
                  title={t("mfaSetup.qrAlt")}
                  fgColor="#13252c"
                  bgColor="#fffdf8"
                />
              </div>
              <div className="mfa-setup-key">
                <p className="panel-kicker">{t("mfaSetup.manualEyebrow")}</p>
                <h3>{t("mfaSetup.manualTitle")}</h3>
                <p>{t("mfaSetup.manualBody")}</p>
                <div className="mfa-setup-key-line">
                  <code>{formatSecret(material.secret)}</code>
                  <button className="button button-secondary button-small" type="button" onClick={() => void copySecret()}>
                    {t("mfaSetup.copy")}
                  </button>
                  <span className="form-success" role="status">
                    {copyState === "copied"
                      ? t("mfaSetup.copied")
                      : copyState === "failed"
                        ? t("mfaSetup.copyFailed")
                        : null}
                  </span>
                </div>
              </div>
            </div>
            <p className="mfa-setup-note">
              <strong>{t("mfaSetup.keyPrivateTitle")}</strong> {t("mfaSetup.keyPrivateBody")}
            </p>
            <div className="mfa-setup-actions">
              <button className="button" type="button" onClick={() => goToStep("verify")}>
                {t("mfaSetup.added")}
              </button>
              <button className="button button-secondary" type="button" onClick={() => goToStep("prepare")}>
                {t("mfaSetup.back")}
              </button>
            </div>
          </>
        ) : null}

        {step === "verify" ? (
          <form className="mfa-setup-form" onSubmit={enableMfa}>
            <label className="mfa-setup-code">
              <span>{t("mfaSetup.code")}</span>
              <input
                inputMode="numeric"
                autoComplete="one-time-code"
                pattern="[0-9 ]{6,12}"
                required
                value={code}
                onChange={(event) => setCode(event.target.value)}
              />
              <small>{t("mfaSetup.codeHint")}</small>
            </label>
            <div className="mfa-setup-actions">
              <button className="button" type="submit" disabled={busy}>
                {busy ? t("common.verifying") : t("mfaSetup.finish")}
              </button>
              <button className="button button-secondary" type="button" onClick={() => goToStep("connect")}>
                {t("mfaSetup.backToQr")}
              </button>
            </div>
          </form>
        ) : null}

        {step === "done" ? (
          <>
            <p className="mfa-setup-done-copy">
              <strong>{t("mfaSetup.doneNoteTitle")}</strong> {t("mfaSetup.doneNoteBody")}
            </p>
            <div className="mfa-setup-actions">
              <button className="button" type="button" onClick={() => navigate(returnTo, { replace: true })}>
                {t("mfaSetup.continue")}
              </button>
            </div>
          </>
        ) : null}
      </article>
    </section>
  );
}
