import { useQuery, useQueryClient } from "@tanstack/react-query";
import { useState } from "react";
import { useNavigate, useParams, useSearchParams } from "react-router-dom";

import { api } from "../../api/client";
import { unwrap, unwrapVoid } from "../../api/request";
import type { components } from "../../api/schema";
import { useAuth } from "../../auth/session";
import { ConfirmDialog } from "../../components/ConfirmDialog";
import { MarkdownText } from "../../components/MarkdownText";
import { ProblemAlert } from "../../components/ProblemAlert";
import { LocalizedError } from "../../errors";
import { useI18n } from "../../i18n";
import { formatSchoolDateTime } from "../../i18n/format";
import type { TranslationKey } from "../../i18n";
import { english } from "../../i18n/resources";

type Thesis = components["schemas"]["ThesisRead"];

type NextAction = {
  titleKey: TranslationKey;
  reasonKey: TranslationKey;
  noAction: boolean;
};

const SUPERVISOR_ORDER: Record<string, number> = {
  ADVISOR: 0,
  TUTOR: 0,
  CO_ADVISOR: 1,
  EXTERNAL_ADVISOR: 2,
};

function ThesisDetailTab({ thesis }: { thesis: Thesis }) {
  const { t, locale } = useI18n();
  const { session } = useAuth();
  const ownEmail = session?.user.email.toLowerCase();
  const formatDate = (value: string | null | undefined) =>
    value ? formatSchoolDateTime(value, locale) : null;
  const agreement = thesis.agreement;
  const approvalWhen = formatDate(agreement?.approver_accepted_at);
  const studentWhen = formatDate(agreement?.student_accepted_at);
  const rejectionWhen = formatDate(thesis.registrar_rejection?.rejected_at);
  const confirmedWhen = formatDate(thesis.registrar_confirmed_at);
  const pending = t("tfe.thesis.stampPending");
  // Inscription only starts once both acceptances exist; before that the later
  // stamps are not waiting on anyone, they have not been reached.
  const approverAccepted = Boolean(agreement?.approver_accepted_at);
  const agreementComplete = Boolean(approverAccepted && agreement?.student_accepted_at);
  const notReached = t("tfe.thesis.stampNotReached");
  const gradeLabel = (level: string) => {
    const key = `tfe.degreeLevel.${level}`;
    return Object.hasOwn(english, key) ? t(key as TranslationKey) : level;
  };
  const supervisors = [...thesis.supervisors].sort(
    (left, right) => SUPERVISOR_ORDER[left.role] - SUPERVISOR_ORDER[right.role],
  );

  return (
    <>
      <section className="panel" aria-labelledby="my-thesis-work-title">
        <p className="panel-kicker">{t("tfe.thesis.workTitle")}</p>
        <h2 id="my-thesis-work-title">{thesis.title}</h2>
        <p className="thesis-abstract-label">{t("tfe.thesis.abstract")}</p>
        <MarkdownText source={thesis.abstract} className="markdown-body thesis-abstract" />
      </section>

      <section className="panel" aria-labelledby="my-thesis-facts-title">
        <p className="panel-kicker" id="my-thesis-facts-title">
          {t("tfe.thesis.factsTitle")}
        </p>
        <dl className="thesis-facts">
          <div>
            <dt>{t("tfe.thesis.student")}</dt>
            <dd>{thesis.student_name}</dd>
          </div>
          <div>
            <dt>{t("tfe.thesis.degrees")}</dt>
            <dd>
              {thesis.degrees.map((degree) => `${degree.code} · ${degree.name}`).join(" · ")}
              {thesis.degrees.length === 1 ? (
                <span className="thesis-fact-sub">{gradeLabel(thesis.degrees[0].level)}</span>
              ) : null}
            </dd>
          </div>
          <div>
            <dt>{t("tfe.thesis.credits")}</dt>
            <dd>{t("tfe.thesis.creditsValue", { count: thesis.credits })}</dd>
          </div>
          <div>
            <dt>{t("tfe.thesis.modality")}</dt>
            <dd>{t(`tfe.modality.${thesis.modality}` as never)}</dd>
          </div>
          {supervisors.map((supervisor) => (
            <div key={`${supervisor.role}-${supervisor.teacher_id ?? supervisor.external_person_id}`}>
              <dt>{t(`tfe.supervisor.${supervisor.role}` as TranslationKey)}</dt>
              <dd>
                {supervisor.display_name}
                {supervisor.organisation ? ` · ${supervisor.organisation}` : ""}
                {supervisor.email && supervisor.email.toLowerCase() !== ownEmail ? (
                  <span className="thesis-fact-sub">
                    <a href={`mailto:${supervisor.email}`}>{supervisor.email}</a>
                  </span>
                ) : null}
              </dd>
            </div>
          ))}
        </dl>
      </section>

      <section className="panel" aria-labelledby="my-thesis-stamps-title">
        <p className="panel-kicker" id="my-thesis-stamps-title">
          {t("tfe.thesis.stampsTitle")}
        </p>
        <ul className="stamp-list">
          <li className="stamp">
            <span className="stamp-dot stamp-dot-done" aria-hidden="true">
              ✓
            </span>
            <span>
              <span className="stamp-title">{t("tfe.thesis.stampRequest")}</span>
              <span className="stamp-note">{t("tfe.thesis.stampRequestNote")}</span>
            </span>
            <span className="stamp-when">{formatDate(thesis.created_at)}</span>
          </li>
          <li className="stamp">
            <span
              className={`stamp-dot stamp-dot-${approvalWhen ? "done" : "waiting"}`}
              aria-hidden="true"
            >
              {approvalWhen ? "✓" : "•"}
            </span>
            <span>
              <span className="stamp-title">{t("tfe.thesis.stampApproval")}</span>
              <span className="stamp-note">
                {approvalWhen
                  ? t("tfe.thesis.stampApprovalNote")
                  : t("tfe.thesis.stampApprovalWaiting")}
              </span>
            </span>
            <span className={`stamp-when${approvalWhen ? "" : " is-pending"}`}>
              {approvalWhen ?? pending}
            </span>
          </li>
          {!approverAccepted ? (
            <li className="stamp">
              <span className="stamp-dot stamp-dot-absent" aria-hidden="true">
                –
              </span>
              <span>
                <span className="stamp-title">{t("tfe.thesis.stampStudent")}</span>
                <span className="stamp-note">{t("tfe.thesis.stampStudentBlocked")}</span>
              </span>
              <span className="stamp-when">{notReached}</span>
            </li>
          ) : (
            <li className="stamp">
              <span
                className={`stamp-dot stamp-dot-${studentWhen ? "done" : "waiting"}`}
                aria-hidden="true"
              >
                {studentWhen ? "✓" : "•"}
              </span>
              <span>
                <span className="stamp-title">{t("tfe.thesis.stampStudent")}</span>
                <span className="stamp-note">
                  {studentWhen
                    ? t("tfe.thesis.stampStudentNote")
                    : t("tfe.thesis.stampStudentWaiting")}
                </span>
              </span>
              <span className={`stamp-when${studentWhen ? "" : " is-pending"}`}>
                {studentWhen ?? pending}
              </span>
            </li>
          )}
          {!agreementComplete ? (
            <li className="stamp">
              <span className="stamp-dot stamp-dot-absent" aria-hidden="true">
                –
              </span>
              <span>
                <span className="stamp-title">{t("tfe.thesis.stampRegistrar")}</span>
                <span className="stamp-note">{t("tfe.thesis.stampBlocked")}</span>
              </span>
              <span className="stamp-when">{notReached}</span>
            </li>
          ) : thesis.registrar_rejection ? (
            <li className="stamp">
              <span className="stamp-dot stamp-dot-failed" aria-hidden="true">
                !
              </span>
              <span>
                <span className="stamp-title">{t("tfe.thesis.stampRegistrarRejected")}</span>
                <span className="stamp-note">
                  {t("tfe.thesis.stampRegistrarRejectedNote", {
                    reason: t(
                      `tfe.registrar.reason.${thesis.registrar_rejection.reason}` as TranslationKey,
                    ),
                  })}
                </span>
              </span>
              <span className="stamp-when">{rejectionWhen}</span>
            </li>
          ) : (
            <li className="stamp">
              <span
                className={`stamp-dot stamp-dot-${confirmedWhen ? "done" : "waiting"}`}
                aria-hidden="true"
              >
                {confirmedWhen ? "✓" : "•"}
              </span>
              <span>
                <span className="stamp-title">{t("tfe.thesis.stampRegistrar")}</span>
                <span className="stamp-note">
                  {confirmedWhen
                    ? t("tfe.thesis.stampRegistrarNote", {
                        reference: thesis.registrar_reference ?? "",
                      })
                    : t("tfe.thesis.stampRegistrarWaiting")}
                </span>
              </span>
              <span className={`stamp-when${confirmedWhen ? "" : " is-pending"}`}>
                {confirmedWhen ?? pending}
              </span>
            </li>
          )}
          {(["Enrolment", "Submission", "Defence"] as const).map((stage) => (
            <li className="stamp" key={stage}>
              <span className="stamp-dot stamp-dot-absent" aria-hidden="true">
                –
              </span>
              <span>
                <span className="stamp-title">
                  {t(`tfe.thesis.stamp${stage}` as TranslationKey)}
                </span>
                <span className="stamp-note">{t("tfe.thesis.stampLaterPhase")}</span>
              </span>
              <span className="stamp-when">{notReached}</span>
            </li>
          ))}
        </ul>
      </section>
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

  const thesisQuery = useQuery({
    queryKey: ["tfe", "thesis", thesisId],
    enabled: Boolean(thesisId),
    queryFn: async () =>
      unwrap(
        await api.GET("/api/v1/theses/{thesis_id}", {
          params: { path: { thesis_id: thesisId } },
        }),
      ),
  });
  const thesis = thesisQuery.data;

  const formatDate = (value: string | null | undefined) =>
    value ? formatSchoolDateTime(value, locale) : null;
  const formatStageDate = (value: string | null | undefined) =>
    value
      ? new Intl.DateTimeFormat(locale === "ca" ? "ca-ES" : "en-GB", {
          day: "2-digit",
          month: "2-digit",
          year: "numeric",
          timeZone: "Europe/Andorra",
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
      await queryClient.invalidateQueries({ queryKey: ["home"] });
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
      await queryClient.invalidateQueries({ queryKey: ["home"] });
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
        <div>
          <h2>{t("tfe.myThesis.title")}</h2>
        </div>
        <div className="tab-row" role="tablist" aria-label={t("tfe.myThesis.tabsLabel")}>
          <button
            className={`tab-link${tab === "state" ? " is-active" : ""}`}
            type="button"
            role="tab"
            aria-selected={tab === "state"}
            onClick={() => setSearchParams({})}
          >
            {t("tfe.myThesis.stateTab")}
          </button>
          <button
            className={`tab-link${tab === "detail" ? " is-active" : ""}`}
            type="button"
            role="tab"
            aria-selected={tab === "detail"}
            onClick={() => setSearchParams({ tab: "detail" })}
          >
            {t("tfe.myThesis.detailTab")}
          </button>
        </div>
      </div>

      {error ? <ProblemAlert error={error} message={t("tfe.actionFailed")} /> : null}

      {tab === "detail" ? (
        <ThesisDetailTab thesis={thesis} />
      ) : (
        <>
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
                {thesis.supervisors.map((supervisor) => (
                  <li
                    key={`${supervisor.role}-${supervisor.teacher_id ?? supervisor.external_person_id}`}
                  >
                    <strong>{t(`tfe.supervisor.${supervisor.role}` as TranslationKey)}</strong> ·{" "}
                    {supervisor.display_name}
                  </li>
                ))}
              </ul>
            </section>
          </div>
        </>
      )}
    </div>
  );
}
