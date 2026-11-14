import { useAuth } from "../../../auth/session";
import { useI18n } from "../../../i18n";
import type { Topic } from "./topicTypes";

export function TopicSupervisors({
  topic,
  compact = false,
}: {
  topic: Topic;
  compact?: boolean;
}) {
  const { t } = useI18n();
  const { session } = useAuth();
  const ownEmail = session?.user.email.toLowerCase();
  const lines =
    topic.modality === "B"
      ? [
          {
            label: t("tfe.supervisor.TUTOR"),
            name: compact ? topic.owner_short_name : topic.owner_name,
            fullName: topic.owner_name,
            email: topic.owner_email,
          },
          ...(topic.external_advisor
            ? [
                {
                  label: t("tfe.supervisor.EXTERNAL_ADVISOR"),
                  name: compact
                    ? topic.external_advisor.short_name
                    : topic.external_advisor.display_name,
                  fullName: topic.external_advisor.display_name,
                  email: topic.external_advisor.email,
                },
              ]
            : []),
        ]
      : [
          {
            label: t("tfe.supervisor.ADVISOR"),
            name: compact ? topic.owner_short_name : topic.owner_name,
            fullName: topic.owner_name,
            email: topic.owner_email,
          },
          ...(topic.coadvisor
            ? [
                {
                  label: t("tfe.supervisor.CO_ADVISOR"),
                  name: compact
                    ? topic.coadvisor.short_name
                    : topic.coadvisor.display_name,
                  fullName: topic.coadvisor.display_name,
                  email: topic.coadvisor.email,
                },
              ]
            : []),
        ];
  return (
    <>
      {lines.map((line) => (
        <span className="cell-subtitle" key={line.label} title={line.fullName}>
          {line.label}: {line.name}
          {line.email && line.email.toLowerCase() !== ownEmail ? (
            <>
              {" · "}
              <a href={`mailto:${line.email}`}>{line.email}</a>
            </>
          ) : null}
        </span>
      ))}
    </>
  );
}
