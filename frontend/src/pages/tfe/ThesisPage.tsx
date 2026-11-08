import { useQuery, useQueryClient } from "@tanstack/react-query";
import { useState } from "react";
import { Link, useParams } from "react-router-dom";

import { api } from "../../api/client";
import { unwrap, unwrapVoid } from "../../api/request";
import type { components } from "../../api/schema";
import { useAuth } from "../../auth/session";
import { MarkdownText } from "../../components/MarkdownText";
import { ProblemAlert } from "../../components/ProblemAlert";
import { StatusBadge } from "../../components/StatusBadge";
import { LocalizedError } from "../../errors";
import { useI18n } from "../../i18n";
import { formatSchoolDateTime } from "../../i18n/format";

type Thesis = components["schemas"]["ThesisRead"];

const THESIS_NOTES: Record<string, string> = {
  DRAFT: "tfe.thesis.noteDraft",
  PENDING_REGISTRAR_INSCRIPTION: "tfe.thesis.notePendingRegistrar",
  INSCRIBED: "tfe.thesis.noteInscribed",
  REGISTRAR_INSCRIPTION_REJECTED: "tfe.thesis.noteRejectedRegistrar",
  CANCELLED: "tfe.thesis.noteCancelled",
};

export function ThesisPage() {
  const { thesisId = "" } = useParams();
  const { session } = useAuth();
  const { t, locale } = useI18n();
  const queryClient = useQueryClient();
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState<Error | null>(null);
  const [notice, setNotice] = useState<string | null>(null);
  const [rejected, setRejected] = useState(false);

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
          <p className="panel-note">{t("tfe.thesis.rejectedBody")}</p>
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
  const noteKey = thesis.registrar_rejection ? undefined : THESIS_NOTES[thesis.status];
  const approver = thesis.supervisors.find(
    (supervisor) => supervisor.role === "ADVISOR" || supervisor.role === "TUTOR",
  );
  const approverAcceptance = t(
    approver?.role === "TUTOR"
      ? "tfe.thesis.tutorAcceptance"
      : "tfe.thesis.advisorAcceptance",
  );
  const approverPending = t(
    approver?.role === "TUTOR"
      ? "tfe.thesis.tutorPending"
      : "tfe.thesis.advisorPending",
  );

  return (
    <div className="page-stack">
      <section className="panel">
        <div className="panel-heading">
          <div>
            <p className="panel-kicker">{t("tfe.thesis.kicker")}</p>
            <h2>{thesis.title}</h2>
          </div>
          <StatusBadge status={thesis.status} />
        </div>
        {noteKey ? <p className="panel-note">{t(noteKey as never)}</p> : null}
        {error ? <ProblemAlert error={error} message={t("tfe.thesis.actionFailed")} /> : null}
        {notice ? <p className="form-success">{notice}</p> : null}
        <dl className="facts">
          <div>
            <dt>{t("tfe.thesis.student")}</dt>
            <dd>{thesis.student_name}</dd>
          </div>
          {!studentOwner &&
          thesis.student_email &&
          thesis.student_email.toLowerCase() !== ownEmail ? (
            <div>
              <dt>{t("tfe.thesis.studentEmail")}</dt>
              <dd>
                <a href={`mailto:${thesis.student_email}`}>{thesis.student_email}</a>
              </dd>
            </div>
          ) : null}
          <div>
            <dt>{t("tfe.thesis.credits")}</dt>
            <dd>{thesis.credits}</dd>
          </div>
          <div>
            <dt>{t("tfe.thesis.modality")}</dt>
            <dd>{t(`tfe.modality.${thesis.modality}` as never)}</dd>
          </div>
          <div>
            <dt>{t("tfe.thesis.degrees")}</dt>
            <dd>{thesis.degrees.map((degree) => degree.code).join(" · ")}</dd>
          </div>
          {thesis.registrar_reference ? (
            <div>
              <dt>{t("tfe.thesis.registrarReference")}</dt>
              <dd>
                <code>{thesis.registrar_reference}</code>
              </dd>
            </div>
          ) : null}
          {thesis.registrar_confirmed_at ? (
            <div>
              <dt>{t("tfe.thesis.registrarDate")}</dt>
              <dd>{formatSchoolDateTime(thesis.registrar_confirmed_at, locale)}</dd>
            </div>
          ) : null}
          <div className="fact-block">
            <dt>{t("tfe.thesis.abstract")}</dt>
            <dd>
              <MarkdownText source={thesis.abstract} className="markdown-body" />
            </dd>
          </div>
        </dl>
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
              onClick={() => void rejectDraft()}
            >
              {busy ? t("common.working") : t("tfe.thesis.reject")}
            </button>
          ) : null}
          <Link className="button button-secondary" to="/requests">
            {t("tfe.thesis.back")}
          </Link>
        </div>
      </section>

      {thesis.registrar_rejection ? (
        <section className="panel">
          <div className="panel-heading">
            <div>
              <p className="panel-kicker">{t("tfe.thesis.kicker")}</p>
              <h2>{t("tfe.thesis.registrarRejectionTitle")}</h2>
            </div>
          </div>
          <p className="panel-note">{t("tfe.thesis.registrarRejectionBody")}</p>
          <dl className="facts">
            <div>
              <dt>{t("tfe.thesis.registrarRejectionReason")}</dt>
              <dd>
                {t(
                  `tfe.registrar.reason.${thesis.registrar_rejection.reason}` as never,
                )}
              </dd>
            </div>
            <div>
              <dt>{t("tfe.thesis.registrarRejectionDate")}</dt>
              <dd>
                {formatSchoolDateTime(thesis.registrar_rejection.rejected_at, locale)}
              </dd>
            </div>
            <div>
              <dt>{t("tfe.thesis.registrarReference")}</dt>
              <dd>
                <code>{thesis.registrar_rejection.external_reference}</code>
              </dd>
            </div>
            {thesis.registrar_rejection.notes ? (
              <div>
                <dt>{t("tfe.thesis.registrarRejectionNotes")}</dt>
                <dd>{thesis.registrar_rejection.notes}</dd>
              </div>
            ) : null}
          </dl>
        </section>
      ) : null}

      <section className="panel">
        <div className="panel-heading">
          <h2>{t("tfe.thesis.supervisors")}</h2>
        </div>
        <ul className="plain-list">
          {thesis.supervisors.map((supervisor) => (
            <li key={`${supervisor.role}-${supervisor.teacher_id ?? supervisor.external_person_id}`}>
              <strong>{t(`tfe.supervisor.${supervisor.role}` as never)}</strong> · {supervisor.display_name}
              {supervisor.organisation ? ` · ${supervisor.organisation}` : ""}
              {supervisor.email && supervisor.email.toLowerCase() !== ownEmail ? (
                <>
                  {" · "}
                  <a href={`mailto:${supervisor.email}`}>{supervisor.email}</a>
                </>
              ) : null}
            </li>
          ))}
        </ul>
      </section>

      <section className="panel">
        <div className="panel-heading">
          <h2>{t("tfe.thesis.agreement")}</h2>
        </div>
        <dl className="facts">
          <div>
            <dt>{t("tfe.thesis.studentAcceptance")}</dt>
            <dd>
              {thesis.agreement?.student_accepted_at
                ? formatSchoolDateTime(thesis.agreement.student_accepted_at, locale)
                : t("tfe.thesis.studentPending")}
            </dd>
          </div>
          <div>
            <dt>{approverAcceptance}</dt>
            <dd>
              {thesis.agreement?.approver_accepted_at
                ? formatSchoolDateTime(thesis.agreement.approver_accepted_at, locale)
                : approverPending}
            </dd>
          </div>
        </dl>
      </section>
    </div>
  );
}
