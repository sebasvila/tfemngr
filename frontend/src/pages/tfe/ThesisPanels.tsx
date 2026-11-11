import type { components } from "../../api/schema";
import { useAuth } from "../../auth/session";
import { MarkdownText } from "../../components/MarkdownText";
import { useI18n } from "../../i18n";
import type { TranslationKey } from "../../i18n";
import { english } from "../../i18n/resources";
import { ThesisStampList } from "./ThesisStampList";
import { orderedSupervisors } from "./thesisSupervisors";

type Thesis = components["schemas"]["ThesisRead"];

function gradeLabel(
  level: string,
  t: ReturnType<typeof useI18n>["t"],
): string {
  const key = `tfe.degreeLevel.${level}`;
  return Object.hasOwn(english, key) ? t(key as TranslationKey) : level;
}

export function ThesisWorkPanel({
  thesis,
  titleId,
}: {
  thesis: Thesis;
  titleId: string;
}) {
  const { t } = useI18n();
  return (
    <section className="panel" aria-labelledby={titleId}>
      <p className="panel-kicker">{t("tfe.thesis.workTitle")}</p>
      <h2 id={titleId}>{thesis.title}</h2>
      <p className="thesis-abstract-label">{t("tfe.thesis.abstract")}</p>
      <MarkdownText
        source={thesis.abstract}
        className="markdown-body thesis-abstract"
      />
    </section>
  );
}

export function ThesisFactsPanel({
  thesis,
  titleId,
  showStudentEmail,
}: {
  thesis: Thesis;
  titleId: string;
  showStudentEmail: boolean;
}) {
  const { t } = useI18n();
  const { session } = useAuth();
  const ownEmail = session?.user.email.toLowerCase();
  const supervisors = orderedSupervisors(thesis.supervisors);

  return (
    <section className="panel" aria-labelledby={titleId}>
      <p className="panel-kicker" id={titleId}>
        {t("tfe.thesis.factsTitle")}
      </p>
      <dl className="thesis-facts">
        <div>
          <dt>{t("tfe.thesis.student")}</dt>
          <dd>
            {thesis.student_name}
            {showStudentEmail &&
            thesis.student_email &&
            thesis.student_email.toLowerCase() !== ownEmail ? (
              <span className="thesis-fact-sub">
                <a href={`mailto:${thesis.student_email}`}>
                  {thesis.student_email}
                </a>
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
        {supervisors.map(({ supervisor, number }) => (
          <div
            key={`${supervisor.role}-${supervisor.teacher_id ?? supervisor.external_person_id}`}
          >
            <dt>
              {t(`tfe.supervisor.${supervisor.role}` as TranslationKey)}
              {number ? ` ${number}` : ""}
            </dt>
            <dd>
              {supervisor.display_name}
              {supervisor.organisation ? ` · ${supervisor.organisation}` : ""}
              {supervisor.email &&
              supervisor.email.toLowerCase() !== ownEmail ? (
                <span className="thesis-fact-sub">
                  <a href={`mailto:${supervisor.email}`}>
                    {supervisor.email}
                  </a>
                </span>
              ) : null}
            </dd>
          </div>
        ))}
      </dl>
    </section>
  );
}

export function ThesisStampsPanel({
  thesis,
  titleId,
}: {
  thesis: Thesis;
  titleId: string;
}) {
  const { t } = useI18n();
  return (
    <section className="panel" aria-labelledby={titleId}>
      <p className="panel-kicker" id={titleId}>
        {t("tfe.thesis.stampsTitle")}
      </p>
      <ThesisStampList thesis={thesis} />
    </section>
  );
}
