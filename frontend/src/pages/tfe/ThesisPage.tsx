import { useQuery, useQueryClient } from "@tanstack/react-query";
import { useState } from "react";
import { Link, useParams } from "react-router-dom";

import { api } from "../../api/client";
import { unwrap } from "../../api/request";
import type { components } from "../../api/schema";
import { useAuth } from "../../auth/session";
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
  const roles = session?.user.roles ?? [];
  const teacher = roles.includes("TEACHER");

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
  const optionsQuery = useQuery({
    queryKey: ["tfe", "topic-form-options"],
    enabled: teacher,
    queryFn: async () => unwrap(await api.GET("/api/v1/topics/form-options")),
  });
  const thesis: Thesis | undefined = thesisQuery.data;
  const currentTeacherId = optionsQuery.data?.current_teacher_id;
  const studentOwner = Boolean(
    thesis && session && thesis.student_person_id === session.user.person_id,
  );
  const isApprover = Boolean(
    thesis &&
      currentTeacherId &&
      thesis.supervisors.some(
        (supervisor) =>
          (supervisor.role === "ADVISOR" || supervisor.role === "TUTOR") &&
          supervisor.teacher_id === currentTeacherId,
      ),
  );
  const canAccept = Boolean(
    thesis && thesis.status === "DRAFT" && (studentOwner || isApprover),
  );
  const studentCanWithdraw = Boolean(
    thesis?.agreement?.student_accepted_at &&
      studentOwner &&
      thesis.status === "DRAFT",
  );
  const approverCanWithdraw = Boolean(
    thesis?.agreement?.approver_accepted_at && isApprover && thesis.status === "DRAFT",
  );

  async function agreementAction(action: "accept" | "withdraw") {
    if (!thesis) return;
    setBusy(true);
    setError(null);
    setNotice(null);
    try {
      await unwrap(
        await api.POST(
          action === "accept"
            ? "/api/v1/theses/{thesis_id}/agreement/accept"
            : "/api/v1/theses/{thesis_id}/agreement/withdraw",
          { params: { path: { thesis_id: thesis.id } } },
        ),
      );
      setNotice(t(action === "accept" ? "tfe.thesis.accepted" : "tfe.thesis.withdrawn"));
      await queryClient.invalidateQueries({ queryKey: ["tfe"] });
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
  const noteKey = THESIS_NOTES[thesis.status];
  const approver = thesis.supervisors.find(
    (supervisor) => supervisor.role === "ADVISOR" || supervisor.role === "TUTOR",
  );
  const approverAcceptance = t(
    approver?.role === "TUTOR"
      ? "tfe.thesis.tutorAcceptance"
      : "tfe.thesis.advisorAcceptance",
  );

  return (
    <div className="page-stack">
      <section className="panel">
        <div className="panel-heading">
          <div>
            <p className="panel-kicker">{t("tfe.thesis.kicker")}</p>
            <h2>{thesis.title}</h2>
            <p className="panel-note-copy">{t("tfe.thesis.lede")}</p>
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
        </dl>
        <div className="link-row">
          {canAccept ? (
            <button className="button" type="button" disabled={busy} onClick={() => void agreementAction("accept")}>
              {busy ? t("common.working") : t("tfe.thesis.accept")}
            </button>
          ) : null}
          {studentCanWithdraw || approverCanWithdraw ? (
            <button
              className="button button-secondary"
              type="button"
              disabled={busy}
              onClick={() => void agreementAction("withdraw")}
            >
              {t("tfe.thesis.withdraw")}
            </button>
          ) : null}
          <Link className="button button-secondary" to="/requests">
            {t("tfe.thesis.back")}
          </Link>
        </div>
      </section>

      <section className="panel">
        <div className="panel-heading">
          <h2>{t("tfe.thesis.supervisors")}</h2>
        </div>
        <ul className="plain-list">
          {thesis.supervisors.map((supervisor) => (
            <li key={`${supervisor.role}-${supervisor.teacher_id ?? supervisor.external_person_id}`}>
              <strong>{t(`tfe.supervisor.${supervisor.role}` as never)}</strong> · {supervisor.display_name}
              {supervisor.organisation ? ` · ${supervisor.organisation}` : ""}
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
                : t("tfe.thesis.notAccepted")}
            </dd>
          </div>
          <div>
            <dt>{approverAcceptance}</dt>
            <dd>
              {thesis.agreement?.approver_accepted_at
                ? formatSchoolDateTime(thesis.agreement.approver_accepted_at, locale)
                : t("tfe.thesis.notAccepted")}
            </dd>
          </div>
        </dl>
      </section>
    </div>
  );
}
