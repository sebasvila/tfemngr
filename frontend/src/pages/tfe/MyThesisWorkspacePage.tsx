import { useQueryClient } from "@tanstack/react-query";
import { useState } from "react";
import { useNavigate, useParams, useSearchParams } from "react-router-dom";

import { api } from "../../api/client";
import { unwrap, unwrapVoid } from "../../api/request";
import type { components } from "../../api/schema";
import { ActionFeedback } from "../../components/ActionFeedback";
import { ConfirmDialog } from "../../components/ConfirmDialog";
import { Tabs } from "../../components/Tabs";
import { tabPanelProps } from "../../components/tabIds";
import { useThesis } from "../../features/tfe/queries";
import {
  ThesisFactsPanel,
  ThesisStampsPanel,
  ThesisWorkPanel,
} from "./ThesisPanels";
import { orderedSupervisors } from "./thesisSupervisors";
import { ProblemAlert } from "../../components/ProblemAlert";
import { LocalizedError } from "../../errors";
import { useI18n } from "../../i18n";
import { SUPERVISOR_KEYS } from "../../i18n/labels";
import {
  formatSchoolDateTime,
  intlLocale,
  SCHOOL_TIMEZONE,
} from "../../i18n/format";
import type { TranslationKey } from "../../i18n";

type Thesis = components["schemas"]["ThesisRead"];

type NextAction = {
  titleKey: TranslationKey;
  reasonKey: TranslationKey;
  noAction: boolean;
};

function ThesisDetailTab({ thesis }: { thesis: Thesis }) {
  return (
    <>
      <ThesisWorkPanel thesis={thesis} titleId="my-thesis-work-title" />
      <ThesisFactsPanel
        thesis={thesis}
        titleId="my-thesis-facts-title"
        showStudentEmail={false}
      />
      <ThesisStampsPanel thesis={thesis} titleId="my-thesis-stamps-title" />
    </>
  );
}

type StageKey =
  | "tfe.myThesis.stageRequest"
  | "tfe.myThesis.stageAgreement"
  | "tfe.myThesis.stageInscription"
  | "tfe.myThesis.stageEnrolment"
  | "tfe.myThesis.stageSubmission"
  | "tfe.myThesis.stageDefence";

type StageState = "done" | "current" | "future";

type ProcessStage = {
  key: StageKey;
  state: StageState;
  date: string | null;
};

function ProcessDiagram({ stages }: { stages: ProcessStage[] }) {
  const { t } = useI18n();
  return (
    <div className="process" role="list" aria-label={t("tfe.myThesis.processTitle")}>
      <div className="process-track">
        {stages.map((stage) => (
          <div
            className={`stage${stage.state === "done" ? " is-done" : ""}${
              stage.state === "current" ? " is-current" : ""
            }`}
            key={stage.key}
            role="listitem"
            aria-current={stage.state === "current" ? "step" : undefined}
          >
            <span className="stage-dot" aria-hidden="true">
              {stage.state === "done" ? "✓" : stage.state === "current" ? "•" : ""}
            </span>
            <span className="stage-title">{t(stage.key)}</span>
            <span className="stage-date">
              {stage.date ?? (stage.state === "current" ? t("tfe.myThesis.pending") : "—")}
            </span>
          </div>
        ))}
      </div>
    </div>
  );
}

export function MyThesisWorkspacePage() {
  const { thesisId = "" } = useParams();
  const { t, locale } = useI18n();
  const navigate = useNavigate();
  const queryClient = useQueryClient();
  const [searchParams, setSearchParams] = useSearchParams();
  const tab = searchParams.get("tab") === "detail" ? "detail" : "state";
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState<Error | null>(null);
  const [confirmingReject, setConfirmingReject] = useState(false);

  const thesisQuery = useThesis(thesisId);
  const thesis = thesisQuery.data;

  const formatDate = (value: string | null | undefined) =>
    value ? formatSchoolDateTime(value, locale) : null;
  const formatStageDate = (value: string | null | undefined) =>
    value
      ? new Intl.DateTimeFormat(intlLocale(locale), {
          day: "2-digit",
          month: "2-digit",
          year: "numeric",
          timeZone: SCHOOL_TIMEZONE,
        }).format(new Date(value))
      : null;

  async function acceptAgreement() {
    if (!thesis) return;
    setBusy(true);
    setError(null);
    try {
      await unwrap(
        await api.POST("/api/v1/theses/{thesis_id}/agreement/accept", {
          params: { path: { thesis_id: thesis.id } },
        }),
      );
      await queryClient.invalidateQueries({ queryKey: ["tfe"] });
    } catch (caught) {
      setError(caught instanceof Error ? caught : new LocalizedError(t("tfe.actionFailed")));
    } finally {
      setBusy(false);
    }
  }

  async function rejectDraft() {
    if (!thesis) return;
    setBusy(true);
    setError(null);
    try {
      await unwrapVoid(
        await api.POST("/api/v1/theses/{thesis_id}/reject", {
          params: { path: { thesis_id: thesis.id } },
        }),
      );
      await queryClient.invalidateQueries({ queryKey: ["tfe"] });
      navigate("/topics", { replace: true });
    } catch (caught) {
      setError(caught instanceof Error ? caught : new LocalizedError(t("tfe.actionFailed")));
    } finally {
      setBusy(false);
    }
  }

  if (thesisQuery.isPending) {
    return <p className="loading-line">{t("common.loading")}</p>;
  }
  if (thesisQuery.isError) {
    return <ProblemAlert error={thesisQuery.error} />;
  }
  if (!thesis) {
    return <p className="empty-state">{t("tfe.thesis.notFound")}</p>;
  }

  const agreement = thesis.agreement;
  const studentCanAccept =
    thesis.status !== "PENDING_REGISTRAR_INSCRIPTION" &&
    thesis.status !== "INSCRIBED" &&
    !thesis.registrar_rejection &&
    !agreement?.student_accepted_at;
  const stages: ProcessStage[] = [
    {
      key: "tfe.myThesis.stageRequest",
      state: "done",
      date: formatStageDate(thesis.created_at),
    },
    {
      key: "tfe.myThesis.stageAgreement",
      state: agreement?.student_accepted_at ? "done" : "current",
      date: formatStageDate(agreement?.student_accepted_at),
    },
    {
      key: "tfe.myThesis.stageInscription",
      state: thesis.registrar_rejection
        ? "current"
        : thesis.registrar_confirmed_at
          ? "done"
          : !agreement?.student_accepted_at
            ? "future"
            : "current",
      date: formatStageDate(
        thesis.registrar_confirmed_at ?? thesis.registrar_rejection?.rejected_at,
      ),
    },
    { key: "tfe.myThesis.stageEnrolment", state: "future", date: null },
    { key: "tfe.myThesis.stageSubmission", state: "future", date: null },
    { key: "tfe.myThesis.stageDefence", state: "future", date: null },
  ];

  const nextAction: NextAction = thesis.registrar_rejection
    ? {
        titleKey: "tfe.myThesis.actionRejectedTitle",
        reasonKey: "tfe.myThesis.actionRejectedReason",
        noAction: false,
      }
    : studentCanAccept
      ? {
          titleKey: "tfe.myThesis.actionDraftTitle",
          reasonKey: "tfe.myThesis.actionDraftReason",
          noAction: false,
        }
      : thesis.status === "PENDING_REGISTRAR_INSCRIPTION"
        ? {
            titleKey: "tfe.myThesis.actionPendingTitle",
            reasonKey: "tfe.myThesis.actionPendingReason",
            noAction: true,
          }
        : {
            titleKey: "tfe.myThesis.actionInscribedTitle",
            reasonKey: "tfe.myThesis.actionInscribedReason",
            noAction: true,
          };

  return (
    <div className="page-stack my-thesis">
      <div className="my-thesis-head">
        <Tabs
          id="my-thesis"
          label={t("tfe.myThesis.tabsLabel")}
          value={tab}
          onChange={(value) =>
            setSearchParams(value === "detail" ? { tab: "detail" } : {})
          }
          items={[
            { value: "state", label: t("tfe.myThesis.stateTab") },
            { value: "detail", label: t("tfe.myThesis.detailTab") },
          ]}
        />
      </div>

      <ActionFeedback error={error} errorMessage={t("tfe.actionFailed")} />

      {tab === "detail" ? (
        <div className="page-stack" {...tabPanelProps("my-thesis", "detail")}>
          <ThesisDetailTab thesis={thesis} />
        </div>
      ) : (
        <div className="page-stack" {...tabPanelProps("my-thesis", "state")}>
          <section className="panel" aria-labelledby="my-thesis-process-title">
            <p className="panel-kicker" id="my-thesis-process-title">
              {t("tfe.myThesis.processTitle")}
            </p>
            <ProcessDiagram stages={stages} />
          </section>

          <section className="panel my-thesis-next-action">
            <div>
              <p className="panel-kicker">{t("tfe.myThesis.nextActionKicker")}</p>
              <h3>{t(nextAction.titleKey)}</h3>
              {nextAction.noAction ? (
                <p className="my-thesis-no-action">{t("tfe.myThesis.noAction")}</p>
              ) : null}
              <p className="panel-note-copy">{t(nextAction.reasonKey)}</p>
            </div>
            {studentCanAccept ? (
              <div className="my-thesis-action-row">
                <button
                  className="button"
                  type="button"
                  disabled={busy}
                  onClick={() => void acceptAgreement()}
                >
                  {busy ? t("common.working") : t("tfe.thesis.accept")}
                </button>
                <button
                  className="button button-danger button-small"
                  type="button"
                  disabled={busy}
                  onClick={() => setConfirmingReject(true)}
                >
                  {t("tfe.thesis.reject")}
                </button>
              </div>
            ) : null}
            {confirmingReject ? (
              <ConfirmDialog
                title={t("tfe.thesis.confirmRejectTitle")}
                description={t("tfe.thesis.confirmRejectBody", { title: thesis.title })}
                confirmLabel={t("tfe.thesis.reject")}
                busy={busy}
                onCancel={() => setConfirmingReject(false)}
                onConfirm={() => {
                  void rejectDraft().finally(() => setConfirmingReject(false));
                }}
              />
            ) : null}
          </section>

          <div className="my-thesis-cards">
            <section className="panel" aria-labelledby="my-thesis-dates-title">
              <p className="panel-kicker" id="my-thesis-dates-title">
                {t("tfe.myThesis.datesTitle")}
              </p>
              <ul className="my-thesis-dates">
                {thesis.registrar_confirmed_at ? (
                  <li>
                    <span>{t("tfe.thesis.stampRegistrar")}</span>
                    <strong>{formatDate(thesis.registrar_confirmed_at)}</strong>
                  </li>
                ) : null}
                <li>
                  <span>{t("tfe.myThesis.stageEnrolment")}</span>
                  <strong>{t("tfe.myThesis.dateUnknown")}</strong>
                </li>
                <li>
                  <span>{t("tfe.myThesis.stageSubmission")}</span>
                  <strong>{t("tfe.myThesis.dateUnknown")}</strong>
                </li>
                <li>
                  <span>{t("tfe.myThesis.stageDefence")}</span>
                  <strong>{t("tfe.myThesis.dateUnknown")}</strong>
                </li>
              </ul>
            </section>
            <section className="panel" aria-labelledby="my-thesis-supervision-title">
              <p className="panel-kicker" id="my-thesis-supervision-title">
                {t("tfe.thesis.supervisors")}
              </p>
              <ul className="plain-list">
                {orderedSupervisors(thesis.supervisors).map(({ supervisor, number }) => (
                  <li
                    key={`${supervisor.role}-${supervisor.teacher_id ?? supervisor.external_person_id}`}
                  >
                    <strong>
                      {t(SUPERVISOR_KEYS[supervisor.role])}
                      {number ? ` ${number}` : ""}
                    </strong>{" "}
                    · {supervisor.display_name}
                  </li>
                ))}
              </ul>
            </section>
          </div>
        </div>
      )}
    </div>
  );
}
