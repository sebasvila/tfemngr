import { Drawer } from "../../../components/Drawer";
import { MarkdownText } from "../../../components/MarkdownText";
import { ConfidentialityBadge } from "../../../components/ConfidentialityBadge";
import { useI18n } from "../../../i18n";
import { TopicSupervisors } from "./TopicSupervisors";
import type { Topic } from "./topicTypes";

export function AbstractDrawer({
  topic,
  onClose,
}: {
  topic: Topic;
  onClose: () => void;
}) {
  const { t } = useI18n();
  return (
    <Drawer
      titleId="topic-abstract-title"
      kicker={t("tfe.abstract.kicker")}
      title={topic.title}
      description={
        <>
          <TopicSupervisors topic={topic} />
          <span className="cell-subtitle">
            {t("tfe.detail.mainArea")}: {topic.main_area.name}
          </span>
          {topic.secondary_area ? (
            <span className="cell-subtitle">
              {t("tfe.detail.secondaryArea")}: {topic.secondary_area.name}
            </span>
          ) : null}
          <div className="abstract-confidentiality">
            <ConfidentialityBadge
              status={topic.confidentiality?.status ?? null}
              months={topic.confidentiality?.window_months ?? null}
            />
          </div>
        </>
      }
      onClose={onClose}
      wide
      bodyClassName=""
    >
      <MarkdownText source={topic.abstract} />
    </Drawer>
  );
}
