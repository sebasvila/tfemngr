import { useQuery, useQueryClient } from "@tanstack/react-query";
import { Fragment, useState } from "react";
import { Link, useParams, useSearchParams } from "react-router-dom";

import { api } from "../../api/client";
import { unwrap, unwrapVoid } from "../../api/request";
import type { components } from "../../api/schema";
import { useAuth } from "../../auth/session";
import { ConfirmDialog } from "../../components/ConfirmDialog";
import { MarkdownText } from "../../components/MarkdownText";
import { ProblemAlert } from "../../components/ProblemAlert";
import { StatusBadge } from "../../components/StatusBadge";
import { LocalizedError } from "../../errors";
import { useI18n } from "../../i18n";
import { formatSchoolDateTime } from "../../i18n/format";
import type { TranslationKey } from "../../i18n";
import { english } from "../../i18n/resources";

type Thesis = components["schemas"]["ThesisRead"];

const THESIS_NOTES: Partial<Record<Thesis["status"], TranslationKey>> = {
  DRAFT: "tfe.thesis.noteDraft",
  AGREED: "tfe.thesis.noteDraft",
  PENDING_REGISTRAR_INSCRIPTION: "tfe.thesis.notePendingRegistrar",
  INSCRIBED: "tfe.thesis.noteInscribed",
  REGISTRAR_INSCRIPTION_REJECTED: "tfe.thesis.noteRejectedRegistrar",
  CANCELLED: "tfe.thesis.noteCancelled",
};

const SUPERVISOR_ORDER: Record<string, number> = {
  ADVISOR: 0,
  TUTOR: 0,
  CO_ADVISOR: 1,
  EXTERNAL_ADVISOR: 2,
};

type StampTone = "done" | "waiting" | "absent" | "failed";

type Stamp = {
  key: string;
  titleKey: TranslationKey;
  titleVars?: Record<string, string>;
  noteKey: TranslationKey;
  noteVars?: Record<string, string>;
  when: string | null;
  tone: StampTone;
};

const STAMP_DOT: Record<StampTone, string> = {
  done: "✓",
  waiting: "•",
  absent: "–",
  failed: "!",
};

function gradeLabel(level: string, t: ReturnType<typeof useI18n>["t"]): string {
  const key = `tfe.degreeLevel.${level}`;
  return Object.hasOwn(english, key) ? t(key as TranslationKey) : level;
}

function StampRow({ stamp }: { stamp: Stamp }) {
  const { t } = useI18n();
  return (
    <li className="stamp">
      <span className={`stamp-dot stamp-dot-${stamp.tone}`} aria-hidden="true">
        {STAMP_DOT[stamp.tone]}
      </span>
      <span>
        <span className="stamp-title">{t(stamp.titleKey, stamp.titleVars)}</span>
        <span className="stamp-note">{t(stamp.noteKey, stamp.noteVars)}</span>
      </span>
      <span className={`stamp-when${stamp.tone === "waiting" ? " is-pending" : ""}`}>
        {stamp.when ?? t("tfe.thesis.stampNotReached")}
      </span>
    </li>
  );
}

export function ThesisPage() {
  const { thesisId = "" } = useParams();
  const [searchParams] = useSearchParams();
  const { session } = useAuth();
  const { t, locale } = useI18n();
  const queryClient = useQueryClient();
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState<Error | null>(null);
  const [notice, setNotice] = useState<string | null>(null);
  const [rejected, setRejected] = useState(false);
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
  const thesis: Thesis | undefined = thesisQuery.data;
  const studentOwner = Boolean(
    thesis && session && thesis.student_person_id === session.user.person_id,
  );
  const isTeacher = Boolean(session?.user.roles.includes("TEACHER"));
  const cameFromAssigned = searchParams.get("from") === "assigned";
  const cameFromRegistrar = searchParams.get("from") === "registrar";
  const ownEmail = session?.user.email.toLowerCase();
  const studentCanAccept = Boolean(
    thesis &&
      thesis.status === "DRAFT" &&
      studentOwner &&
      !thesis.agreement?.student_accepted_at,
  );
  const studentCanReject = studentCanAccept;

  async function acceptAgreement() {
    if (!thesis) return;
    setBusy(true);
    setError(null);
    setNotice(null);
    try {
      await unwrap(
        await api.POST("/api/v1/theses/{thesis_id}/agreement/accept", {
          params: { path: { thesis_id: thesis.id } },
        }),
      );
      setNotice(t("tfe.thesis.accepted"));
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
    setNotice(null);
    try {
      await unwrapVoid(
        await api.POST("/api/v1/theses/{thesis_id}/reject", {
          params: { path: { thesis_id: thesis.id } },
        }),
      );
      setRejected(true);
      await Promise.all([
        queryClient.invalidateQueries({ queryKey: ["tfe", "topics"] }),
        queryClient.invalidateQueries({ queryKey: ["tfe", "student-topics"] }),
        queryClient.invalidateQueries({ queryKey: ["tfe", "requests"] }),
        queryClient.invalidateQueries({ queryKey: ["tfe", "student-requests"] }),
        queryClient.invalidateQueries({ queryKey: ["home"] }),
      ]);
    } catch (caught) {
      setError(caught instanceof Error ? caught : new LocalizedError(t("tfe.actionFailed")));
    } finally {
      setBusy(false);
    }
  }

  if (rejected) {
    return (
      <div className="page-stack">
        <section className="panel">
          <div className="panel-heading">
            <div>
              <p className="panel-kicker">{t("tfe.thesis.kicker")}</p>
              <h2>{t("tfe.thesis.rejectedTitle")}</h2>
            </div>
          </div>
          <p className="panel-note-copy">{t("tfe.thesis.rejectedBody")}</p>
          <div className="link-row">
            <Link className="button" to="/topics">
              {t("tfe.requests.backToTopics")}
            </Link>
          </div>
        </section>
      </div>
    );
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

  const formatDate = (value: string | null | undefined) =>
    value ? formatSchoolDateTime(value, locale) : null;
  const agreement = thesis.agreement;
  const approvalStamp: Stamp = ((): Stamp => {
    if (agreement?.approver_accepted_at) {
      return {
        key: "approval",
        titleKey: "tfe.thesis.stampApproval",
        noteKey: "tfe.thesis.stampApprovalNote",
        when: formatDate(agreement.approver_accepted_at),
        tone: "done",
      };
    }
    return {
      key: "approval",
      titleKey: "tfe.thesis.stampApproval",
      noteKey: "tfe.thesis.stampApprovalWaiting",
      when: t("tfe.thesis.stampPending"),
      tone: "waiting",
    };
  })();
  const studentStamp: Stamp = ((): Stamp => {
    if (agreement?.student_accepted_at) {
      return {
        key: "student",
        titleKey: "tfe.thesis.stampStudent",
        noteKey: "tfe.thesis.stampStudentNote",
        when: formatDate(agreement.student_accepted_at),
        tone: "done",
      };
    }
    return {
      key: "student",
      titleKey: "tfe.thesis.stampStudent",
      noteKey: "tfe.thesis.stampStudentWaiting",
      when: t("tfe.thesis.stampPending"),
      tone: "waiting",
    };
  })();
  const registrarStamp: Stamp = ((): Stamp => {
    if (thesis.registrar_rejection) {
      return {
        key: "registrar",
        titleKey: "tfe.thesis.stampRegistrarRejected",
        noteKey: "tfe.thesis.stampRegistrarRejectedNote",
        noteVars: {
          reason: t(
            `tfe.registrar.reason.${thesis.registrar_rejection.reason}` as TranslationKey,
          ),
        },
        when: formatDate(thesis.registrar_rejection.rejected_at),
        tone: "failed",
      };
    }
    if (thesis.registrar_confirmed_at) {
      return {
        key: "registrar",
        titleKey: "tfe.thesis.stampRegistrar",
        noteKey: "tfe.thesis.stampRegistrarNote",
        noteVars: { reference: thesis.registrar_reference ?? "" },
        when: formatDate(thesis.registrar_confirmed_at),
        tone: "done",
      };
    }
    return {
      key: "registrar",
      titleKey: "tfe.thesis.stampRegistrar",
      noteKey: "tfe.thesis.stampRegistrarWaiting",
      when: t("tfe.thesis.stampPending"),
      tone: "waiting",
    };
  })();
  const stamps: Stamp[] = [
    {
      key: "request",
      titleKey: "tfe.thesis.stampRequest",
      noteKey: "tfe.thesis.stampRequestNote",
      when: formatDate(thesis.created_at),
      tone: "done",
    },
    approvalStamp,
    studentStamp,
    registrarStamp,
    {
      key: "enrolment",
      titleKey: "tfe.thesis.stampEnrolment",
      noteKey: "tfe.thesis.stampLaterPhase",
      when: null,
      tone: "absent",
    },
    {
      key: "submission",
      titleKey: "tfe.thesis.stampSubmission",
      noteKey: "tfe.thesis.stampLaterPhase",
      when: null,
      tone: "absent",
    },
    {
      key: "defence",
      titleKey: "tfe.thesis.stampDefence",
      noteKey: "tfe.thesis.stampLaterPhase",
      when: null,
      tone: "absent",
    },
  ];
  const noteKey = thesis.registrar_rejection
    ? undefined
    : THESIS_NOTES[thesis.status];
  const supervisors = [...thesis.supervisors].sort(
    (left, right) => SUPERVISOR_ORDER[left.role] - SUPERVISOR_ORDER[right.role],
  );
  const backTarget = studentOwner
    ? { href: `/theses/${thesis.id}/workspace`, labelKey: "nav.myThesis" as const }
    : cameFromAssigned
      ? { href: "/topics?tab=assigned", labelKey: "tfe.thesis.backAssigned" as const }
      : cameFromRegistrar
        ? { href: "/registrar", labelKey: "tfe.thesis.backRegistrar" as const }
        : isTeacher
          ? { href: "/theses-in-progress", labelKey: "nav.myTheses" as const }
          : { href: "/requests", labelKey: "tfe.thesis.back" as const };

  return (
    <div className="page-stack thesis-detail">
      <section className="panel thesis-state-card" aria-labelledby="thesis-state-title">
        <p className="panel-kicker" id="thesis-state-title">
          {t("tfe.thesis.stateTitle")}
        </p>
        <div className="thesis-state-main">
          <StatusBadge status={thesis.status} />
          <Link
            className="button button-small button-secondary"
            to={backTarget.href}
          >
            {t(backTarget.labelKey)}
          </Link>
        </div>
        {noteKey ? <p className="panel-note-copy">{t(noteKey)}</p> : null}
        {error ? <ProblemAlert error={error} message={t("tfe.thesis.actionFailed")} /> : null}
        {notice ? <p className="form-success" role="status">{notice}</p> : null}
        {studentCanAccept || studentCanReject ? (
          <div className="link-row">
            {studentCanAccept ? (
              <button
                className="button"
                type="button"
                disabled={busy}
                onClick={() => void acceptAgreement()}
              >
                {busy ? t("common.working") : t("tfe.thesis.accept")}
              </button>
            ) : null}
            {studentCanReject ? (
              <button
                className="button button-danger"
                type="button"
                disabled={busy}
                onClick={() => setConfirmingReject(true)}
              >
                {t("tfe.thesis.reject")}
              </button>
            ) : null}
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

      <section className="panel" aria-labelledby="thesis-work-title">
        <p className="panel-kicker">{t("tfe.thesis.workTitle")}</p>
        <h2 id="thesis-work-title">{thesis.title}</h2>
        <p className="thesis-abstract-label">{t("tfe.thesis.abstract")}</p>
        <MarkdownText source={thesis.abstract} className="markdown-body thesis-abstract" />
      </section>

      <section className="panel" aria-labelledby="thesis-facts-title">
        <p className="panel-kicker" id="thesis-facts-title">
          {t("tfe.thesis.factsTitle")}
        </p>
        <dl className="thesis-facts">
          <div>
            <dt>{t("tfe.thesis.student")}</dt>
            <dd>
              {thesis.student_name}
              {!studentOwner &&
              thesis.student_email &&
              thesis.student_email.toLowerCase() !== ownEmail ? (
                <span className="thesis-fact-sub">
                  <a href={`mailto:${thesis.student_email}`}>{thesis.student_email}</a>
                </span>
              ) : null}
            </dd>
          </div>
          <div>
            <dt>{t("tfe.thesis.degrees")}</dt>
            <dd>
              {thesis.degrees
                .map((degree) => `${degree.code} · ${degree.name}`)
                .join(" · ")}
              {thesis.degrees.length === 1 ? (
                <span className="thesis-fact-sub">
                  {gradeLabel(thesis.degrees[0].level, t)}
                </span>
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
          {supervisors.map((supervisor, index) => (
            <div key={`${supervisor.role}-${supervisor.teacher_id ?? supervisor.external_person_id}`}>
              <dt>
                {t(`tfe.supervisor.${supervisor.role}` as TranslationKey)}
                {supervisors.filter((item) => item.role === supervisor.role).length > 1
                  ? ` ${index + 1}`
                  : ""}
              </dt>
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

      <section className="panel" aria-labelledby="thesis-stamps-title">
        <p className="panel-kicker" id="thesis-stamps-title">
          {t("tfe.thesis.stampsTitle")}
        </p>
        <ul className="stamp-list">
          {stamps.map((stamp) => (
            <Fragment key={stamp.key}>
              <StampRow stamp={stamp} />
            </Fragment>
          ))}
        </ul>
      </section>
    </div>
  );
}
