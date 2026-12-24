import { useQuery } from "@tanstack/react-query";
import { useState } from "react";

import type { components } from "../../api/schema";
import { isSuperuser, useAuth } from "../../auth/session";
import { CountChip } from "../../components/CountChip";
import { DossierLinkIcon } from "../../components/DossierLinkIcon";
import { ProblemAlert } from "../../components/ProblemAlert";
import { ThesisLinkIcon } from "../../components/ThesisLinkIcon";
import { TitleWithCount } from "../../components/TitleWithCount";
import {
  downloadMyDefenceAgenda,
  listMyDefenceAgenda,
} from "../../features/scheduling/api";
import { useI18n } from "../../i18n";
import { formatClock, formatSchoolWeekdayDate } from "../../i18n/format";
import type { TranslationKey } from "../../i18n/resources";

type MyDefenceAppointment = components["schemas"]["MyDefenceAppointmentRead"];

const COMMITTEE_ROLE_KEYS: Record<string, TranslationKey> = {
  PRESIDENT: "p27.committeeRole.PRESIDENT",
  FIRST_VOCAL: "p27.committeeRole.FIRST_VOCAL",
  SECOND_VOCAL: "p27.committeeRole.SECOND_VOCAL",
};

const SUPERVISION_ROLE_KEYS: Record<string, TranslationKey> = {
  ADVISOR: "tfe.supervisor.ADVISOR",
  CO_ADVISOR: "tfe.supervisor.CO_ADVISOR",
  TUTOR: "tfe.supervisor.TUTOR",
};

function roleKey(item: MyDefenceAppointment): TranslationKey | null {
  if (!item.role) return null;
  if (
    item.role_kind === "SUPERVISION" ||
    (item.role_kind === null &&
      Object.hasOwn(SUPERVISION_ROLE_KEYS, item.role) &&
      !Object.hasOwn(COMMITTEE_ROLE_KEYS, item.role))
  ) {
    return SUPERVISION_ROLE_KEYS[item.role] ?? null;
  }
  return COMMITTEE_ROLE_KEYS[item.role] ?? null;
}

function AgendaGroup({
  id,
  title,
  items,
  past,
  canOpenDossier,
}: {
  id: string;
  title: string;
  items: MyDefenceAppointment[];
  past: boolean;
  canOpenDossier: boolean;
}) {
  const { t, locale } = useI18n();
  return (
    <section
      className={`my-defence-agenda-group${past ? " is-past-group" : ""}`}
      aria-labelledby={id}
    >
      <h3 className="my-defence-agenda-group-title" id={id}>
        {title}
        <CountChip count={items.length} />
      </h3>
      <div className="table-wrap">
        <table className="data-table my-defence-agenda-table">
          <thead>
            <tr>
              <th>{t("p27.myDefence.agendaWhen")}</th>
              <th>{t("p27.myDefence.agendaThesisStudent")}</th>
              <th>{t("p27.myDefence.role")}</th>
              <th>{t("p27.myDefence.room")}</th>
              <th>
                <span className="visually-hidden">
                  {t("p27.scheduling.actions")}
                </span>
              </th>
            </tr>
          </thead>
          <tbody>
            {items.map((item) => {
              const key = roleKey(item);
              const roleLabel = key ? t(key) : "—";
              return (
                <tr
                  key={item.id}
                  className={item.is_past ? "is-past" : undefined}
                >
                  <td data-label={t("p27.myDefence.agendaWhen")}>
                    <div className="agenda-when-cell">
                      <strong className="agenda-when-date">
                        {formatSchoolWeekdayDate(item.slot_date, locale)}
                      </strong>
                      <span className="cell-subtitle">
                        {formatClock(item.start_time)} –{" "}
                        {formatClock(item.end_time)}
                      </span>
                      {item.is_past ? (
                        <span className="status-badge status-badge-neutral agenda-past-badge">
                          {t("p27.myDefence.agendaPastBadge")}
                        </span>
                      ) : null}
                    </div>
                  </td>
                  <td data-label={t("p27.myDefence.agendaThesisStudent")}>
                    <span
                      className="overview-title"
                      title={item.thesis_title}
                    >
                      {item.thesis_title}
                    </span>
                    <span className="cell-subtitle">{item.student_name}</span>
                  </td>
                  <td data-label={t("p27.myDefence.role")}>
                    <span
                      className={`role-tag agenda-role-tag${
                        item.role_kind === "SUPERVISION"
                          ? " is-supervision"
                          : ""
                      }`}
                    >
                      {roleLabel}
                    </span>
                  </td>
                  <td data-label={t("p27.myDefence.room")}>
                    <span className="agenda-room-cell">{item.room_name}</span>
                    <span className="cell-subtitle">{item.room_code}</span>
                  </td>
                  <td
                    className="row-actions-cell"
                    data-label={t("p27.scheduling.actions")}
                  >
                    <div className="row-actions">
                      {canOpenDossier && item.role_kind === "COMMITTEE" ? (
                        <DossierLinkIcon
                          attemptId={item.attempt_id}
                          thesisTitle={item.thesis_title}
                          from="agenda"
                        />
                      ) : null}
                      <ThesisLinkIcon
                        thesisId={item.thesis_id}
                        thesisTitle={item.thesis_title}
                        from="agenda"
                      />
                    </div>
                  </td>
                </tr>
              );
            })}
          </tbody>
        </table>
      </div>
    </section>
  );
}

export function AgendaPanel() {
  const { t } = useI18n();
  const { session } = useAuth();
  const user = session!.user;
  const [downloading, setDownloading] = useState(false);
  const [downloadError, setDownloadError] = useState<Error | null>(null);

  const agendaQuery = useQuery({
    queryKey: ["my-defence", user.id, "agenda"],
    queryFn: listMyDefenceAgenda,
    refetchOnMount: "always",
  });

  const items = agendaQuery.data?.items ?? [];
  const upcoming = items.filter((item) => !item.is_past);
  const past = items.filter((item) => item.is_past);
  const canOpenDossier =
    user.roles.includes("TEACHER") || isSuperuser(user);

  async function handleDownload() {
    setDownloading(true);
    setDownloadError(null);
    try {
      await downloadMyDefenceAgenda();
    } catch (caught) {
      setDownloadError(
        caught instanceof Error
          ? caught
          : new Error(t("p27.myDefence.agendaDownloadFailed")),
      );
    } finally {
      setDownloading(false);
    }
  }

  return (
    <section
      className="panel my-defence-agenda-panel"
      aria-labelledby="my-defence-agenda-title"
    >
      <div className="panel-heading">
        <div>
          <p className="panel-kicker">
            {t("p27.myDefence.appointmentsTitle")}
          </p>
          <TitleWithCount count={agendaQuery.data ? items.length : undefined}>
            <h2 id="my-defence-agenda-title">
              {t("p27.myDefence.agendaPanelTitle")}
            </h2>
          </TitleWithCount>
        </div>
        <div className="panel-heading-actions">
          <button
            className="button"
            type="button"
            onClick={() => void handleDownload()}
            disabled={downloading}
            aria-busy={downloading}
          >
            {t("p27.myDefence.downloadCalendar")}
          </button>
        </div>
      </div>
      <p className="panel-note-copy">
        {t("p27.myDefence.agendaDescription")}
      </p>
      {downloadError ? (
        <ProblemAlert
          error={downloadError}
          message={t("p27.myDefence.agendaDownloadFailed")}
        />
      ) : null}
      {agendaQuery.isError ? (
        <ProblemAlert
          error={agendaQuery.error}
          message={t("p27.myDefence.agendaLoadFailed")}
        />
      ) : null}
      {agendaQuery.isPending ? (
        <p className="loading-line" role="status">
          {t("common.loading")}
        </p>
      ) : agendaQuery.isError ? null : items.length === 0 ? (
        <p className="empty-state">{t("p27.myDefence.agendaEmpty")}</p>
      ) : (
        <>
          {upcoming.length > 0 ? (
            <AgendaGroup
              id="my-defence-agenda-upcoming"
              title={t("p27.myDefence.agendaUpcoming")}
              items={upcoming}
              past={false}
              canOpenDossier={canOpenDossier}
            />
          ) : null}
          {past.length > 0 ? (
            <AgendaGroup
              id="my-defence-agenda-past"
              title={t("p27.myDefence.agendaPastGroup")}
              items={past}
              past
              canOpenDossier={canOpenDossier}
            />
          ) : null}
        </>
      )}
    </section>
  );
}
