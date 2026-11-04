import { useQuery, useQueryClient } from "@tanstack/react-query";
import { type FormEvent, useState } from "react";

import { api } from "../../api/client";
import { unwrap } from "../../api/request";
import type { components } from "../../api/schema";
import { isSuperuser, useAuth } from "../../auth/session";
import { ProblemAlert } from "../../components/ProblemAlert";
import { LocalizedError } from "../../errors";
import { useI18n } from "../../i18n";
import { formatSchoolDateTime } from "../../i18n/format";

type TopicInactivity = components["schemas"]["TopicInactivitySettingRead"];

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
    queryFn: async () =>
      unwrap(await api.GET("/api/v1/admin/settings/topic-inactivity")),
  });
  const setting: TopicInactivity | undefined = settingQuery.data;
  const currentTerms = terms || (setting ? String(setting.terms) : "");

  async function submit(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    if (!setting) return;
    setBusy(true);
    setError(null);
    setNotice(null);
    try {
      await unwrap(
        await api.PUT("/api/v1/admin/settings/topic-inactivity", {
          body: { terms: Number(currentTerms), version: setting.version },
        }),
      );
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
        {notice ? <p className="form-success">{notice}</p> : null}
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
                  <span>{t("tfe.settings.terms")}</span>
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
              <p className="panel-note">{t("tfe.settings.readOnly")}</p>
            )}
          </>
        ) : null}
      </section>
    </div>
  );
}
