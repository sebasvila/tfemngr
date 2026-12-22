import { useQuery, useQueryClient } from "@tanstack/react-query";
import { type FormEvent, useState } from "react";

import type { components } from "../../api/schema";
import { isSuperuser, useAuth } from "../../auth/session";
import { ProblemAlert } from "../../components/ProblemAlert";
import { FieldLabel } from "../../components/FieldRequirement";
import { LocalizedError } from "../../errors";
import {
  getDefendedRetentionSetting,
  getEmailSignature,
  getTopicInactivitySetting,
  updateDefendedRetentionSetting,
  updateEmailSignature,
  updateTopicInactivitySetting,
} from "../../features/tfe/api";
import { useI18n } from "../../i18n";
import { formatSchoolDateTime } from "../../i18n/format";

type TopicInactivity = components["schemas"]["TopicInactivitySettingRead"];
type DefendedRetention =
  components["schemas"]["DefendedRetentionSettingRead"];
type EmailSignature = components["schemas"]["EmailSignatureRead"];

export function SettingsPage() {
  const { session } = useAuth();
  const { t, locale } = useI18n();
  const queryClient = useQueryClient();
  const editable = session ? isSuperuser(session.user) : false;
  const [terms, setTerms] = useState("");
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState<Error | null>(null);
  const [notice, setNotice] = useState<string | null>(null);
  const settingQuery = useQuery({
    queryKey: ["tfe", "settings", "topic-inactivity"],
    queryFn: getTopicInactivitySetting,
  });
  const setting: TopicInactivity | undefined = settingQuery.data;
  const currentTerms = terms || (setting ? String(setting.terms) : "");

  const retentionQuery = useQuery({
    queryKey: ["tfe", "settings", "defended-retention"],
    queryFn: getDefendedRetentionSetting,
  });
  const retention: DefendedRetention | undefined = retentionQuery.data;
  const [retentionDays, setRetentionDays] = useState("");
  const [retentionBusy, setRetentionBusy] = useState(false);
  const [retentionError, setRetentionError] = useState<Error | null>(null);
  const [retentionNotice, setRetentionNotice] = useState<string | null>(null);
  const currentDays =
    retentionDays || (retention ? String(retention.days) : "");

  const signatureQuery = useQuery({
    queryKey: ["tfe", "settings", "email-signature"],
    queryFn: getEmailSignature,
  });
  const signature: EmailSignature | undefined = signatureQuery.data;
  const [signatureCa, setSignatureCa] = useState<string | null>(null);
  const [signatureEn, setSignatureEn] = useState<string | null>(null);
  const [signatureBusy, setSignatureBusy] = useState(false);
  const [signatureError, setSignatureError] = useState<Error | null>(null);
  const [signatureNotice, setSignatureNotice] = useState<string | null>(null);
  const caValue = signatureCa ?? signature?.ca ?? "";
  const enValue = signatureEn ?? signature?.en ?? "";
  const maxLength = signature?.max_length ?? 200;

  async function saveRetention(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    if (!retention) return;
    setRetentionBusy(true);
    setRetentionError(null);
    setRetentionNotice(null);
    try {
      await updateDefendedRetentionSetting({
        days: Number(currentDays),
        version: retention.version,
      });
      setRetentionNotice(t("tfe.settings.retentionSaved"));
      setRetentionDays("");
      await queryClient.invalidateQueries({ queryKey: ["tfe", "settings"] });
    } catch (caught) {
      setRetentionError(
        caught instanceof Error
          ? caught
          : new LocalizedError(t("tfe.settings.retentionSaveFailed")),
      );
    } finally {
      setRetentionBusy(false);
    }
  }

  async function saveSignature(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    if (!signature) return;
    setSignatureBusy(true);
    setSignatureError(null);
    setSignatureNotice(null);
    try {
      await updateEmailSignature({
        ca: caValue,
        en: enValue,
        version: signature.version,
      });
      setSignatureNotice(t("tfe.settings.signatureSaved"));
      setSignatureCa(null);
      setSignatureEn(null);
      await queryClient.invalidateQueries({ queryKey: ["tfe", "settings"] });
    } catch (caught) {
      setSignatureError(
        caught instanceof Error ? caught : new LocalizedError(t("tfe.settings.saveFailed")),
      );
    } finally {
      setSignatureBusy(false);
    }
  }

  async function submit(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    if (!setting) return;
    setBusy(true);
    setError(null);
    setNotice(null);
    try {
      await updateTopicInactivitySetting({
        terms: Number(currentTerms),
        version: setting.version,
      });
      setNotice(t("tfe.settings.saved"));
      setTerms("");
      await queryClient.invalidateQueries({ queryKey: ["tfe", "settings"] });
    } catch (caught) {
      setError(caught instanceof Error ? caught : new LocalizedError(t("tfe.settings.saveFailed")));
    } finally {
      setBusy(false);
    }
  }

  return (
    <div className="page-stack">
      <section className="panel">
        <div className="panel-heading">
          <div>
            <p className="panel-kicker">{t("tfe.settings.kicker")}</p>
            <h2>{t("tfe.settings.title")}</h2>
            <p className="panel-note-copy">{t("tfe.settings.lede")}</p>
          </div>
        </div>
        {error ? <ProblemAlert error={error} message={t("tfe.settings.saveFailed")} /> : null}
        {notice ? <p className="form-success" role="status">{notice}</p> : null}
        {settingQuery.isError ? <ProblemAlert error={settingQuery.error} /> : null}
        {settingQuery.isPending ? <p className="loading-line">{t("common.loading")}</p> : null}
        {setting ? (
          <>
            <dl className="facts">
              <div>
                <dt>{t("tfe.settings.current")}</dt>
                <dd>
                  {t("tfe.settings.termsValue", { count: setting.terms })}
                </dd>
              </div>
              <div>
                <dt>{t("tfe.settings.updated")}</dt>
                <dd>
                  {setting.updated_at
                    ? formatSchoolDateTime(setting.updated_at, locale)
                    : t("tfe.settings.neverUpdated")}
                </dd>
              </div>
            </dl>
            {editable ? (
              <form className="form-stack" onSubmit={(event) => void submit(event)}>
                <label>
                  <FieldLabel label={t("tfe.settings.terms")} requirement="required" />
                  <input
                    type="number"
                    min={1}
                    max={12}
                    value={currentTerms}
                    onChange={(event) => setTerms(event.target.value)}
                    required
                  />
                  <small className="field-help">{t("tfe.settings.termsHelp")}</small>
                </label>
                <div>
                  <button className="button" type="submit" disabled={busy}>
                    {busy ? t("common.saving") : t("common.save")}
                  </button>
                </div>
              </form>
            ) : (
              <p className="panel-note-copy">{t("tfe.settings.readOnly")}</p>
            )}
          </>
        ) : null}
      </section>
      <section className="panel">
        <div className="panel-heading">
          <div>
            <p className="panel-kicker">{t("tfe.settings.signatureKicker")}</p>
            <h2>{t("tfe.settings.signatureTitle")}</h2>
            <p className="panel-note-copy">{t("tfe.settings.signatureLede")}</p>
          </div>
        </div>
        {signatureError ? (
          <ProblemAlert error={signatureError} message={t("tfe.settings.saveFailed")} />
        ) : null}
        {signatureNotice ? <p className="form-success" role="status">{signatureNotice}</p> : null}
        {signatureQuery.isError ? <ProblemAlert error={signatureQuery.error} /> : null}
        {signatureQuery.isPending ? <p className="loading-line">{t("common.loading")}</p> : null}
        {signature ? (
          editable ? (
            <form className="form-stack" onSubmit={(event) => void saveSignature(event)}>
              <label>
                <FieldLabel label={t("tfe.settings.signatureCa")} requirement="optional" />
                <textarea
                  value={caValue}
                  maxLength={maxLength}
                  rows={3}
                  onChange={(event) => setSignatureCa(event.target.value)}
                />
                <small className="field-help">
                  {t("tfe.settings.signatureCount", {
                    used: caValue.length,
                    max: maxLength,
                  })}
                </small>
              </label>
              <label>
                <FieldLabel label={t("tfe.settings.signatureEn")} requirement="optional" />
                <textarea
                  value={enValue}
                  maxLength={maxLength}
                  rows={3}
                  onChange={(event) => setSignatureEn(event.target.value)}
                />
                <small className="field-help">
                  {t("tfe.settings.signatureCount", {
                    used: enValue.length,
                    max: maxLength,
                  })}
                </small>
              </label>
              <div className="abstract-form-preview">
                <span className="drawer-section-title">{t("tfe.settings.signaturePreview")}</span>
                <pre className="signature-preview">{`--\n${caValue}`}</pre>
              </div>
              <p className="field-help">{t("tfe.settings.signatureHelp")}</p>
              <div>
                <button className="button" type="submit" disabled={signatureBusy}>
                  {signatureBusy ? t("common.saving") : t("common.save")}
                </button>
              </div>
            </form>
          ) : (
            <div className="form-stack">
              <div>
                <p className="drawer-section-title">{t("tfe.settings.signatureCa")}</p>
                <pre className="signature-preview">{`--\n${caValue}`}</pre>
              </div>
              <div>
                <p className="drawer-section-title">{t("tfe.settings.signatureEn")}</p>
                <pre className="signature-preview">{`--\n${enValue}`}</pre>
              </div>
              <p className="panel-note-copy">{t("tfe.settings.readOnly")}</p>
            </div>
          )
        ) : null}
      </section>
      <section className="panel">
        <div className="panel-heading">
          <div>
            <p className="panel-kicker">{t("tfe.settings.retentionKicker")}</p>
            <h2>{t("tfe.settings.retentionTitle")}</h2>
            <p className="panel-note-copy">{t("tfe.settings.retentionLede")}</p>
          </div>
        </div>
        {retentionError ? (
          <ProblemAlert
            error={retentionError}
            message={t("tfe.settings.retentionSaveFailed")}
          />
        ) : null}
        {retentionNotice ? (
          <p className="form-success" role="status">{retentionNotice}</p>
        ) : null}
        {retentionQuery.isError ? (
          <ProblemAlert error={retentionQuery.error} />
        ) : null}
        {retentionQuery.isPending ? (
          <p className="loading-line">{t("common.loading")}</p>
        ) : null}
        {retention ? (
          <>
            <dl className="facts">
              <div>
                <dt>{t("tfe.settings.retentionCurrent")}</dt>
                <dd>
                  {t("tfe.settings.retentionDaysValue", {
                    count: retention.days,
                  })}
                </dd>
              </div>
              <div>
                <dt>{t("tfe.settings.updated")}</dt>
                <dd>
                  {retention.updated_at
                    ? formatSchoolDateTime(retention.updated_at, locale)
                    : t("tfe.settings.neverUpdated")}
                </dd>
              </div>
            </dl>
            {editable ? (
              <form
                className="form-stack"
                onSubmit={(event) => void saveRetention(event)}
              >
                <label>
                  <FieldLabel label={t("tfe.settings.retentionDays")} requirement="required" />
                  <input
                    type="number"
                    min={0}
                    max={365}
                    value={currentDays}
                    onChange={(event) => setRetentionDays(event.target.value)}
                    required
                  />
                  <small className="field-help">
                    {t("tfe.settings.retentionHelp")}
                  </small>
                </label>
                <div>
                  <button
                    className="button"
                    type="submit"
                    disabled={retentionBusy}
                  >
                    {retentionBusy ? t("common.saving") : t("common.save")}
                  </button>
                </div>
              </form>
            ) : (
              <p className="panel-note-copy">{t("tfe.settings.readOnly")}</p>
            )}
          </>
        ) : null}
      </section>
    </div>
  );
}
