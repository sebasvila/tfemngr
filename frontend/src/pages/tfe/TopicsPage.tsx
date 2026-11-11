import { useState } from "react";

import { useAuth } from "../../auth/session";
import { Tabs } from "../../components/Tabs";
import { tabPanelProps } from "../../components/tabIds";
import { useI18n } from "../../i18n";
import { StudentTopics } from "./topics/StudentTopics";
import { TeacherTopics } from "./topics/TeacherTopics";

type Mode = "teacher" | "student";

export function TopicsPage() {
  const { session } = useAuth();
  const { t } = useI18n();
  const roles = session?.user.roles ?? [];
  const canManage = roles.includes("TEACHER");
  const canRequest = roles.includes("STUDENT");
  const [mode, setMode] = useState<Mode>(canManage ? "teacher" : "student");

  if (!canManage && !canRequest) {
    return <p className="empty-state">{t("forbidden.detail")}</p>;
  }
  const workspace =
    mode === "teacher" && canManage ? <TeacherTopics /> : <StudentTopics />;
  return (
    <div className="page-stack">
      {canManage && canRequest ? (
        <Tabs
          id="topics"
          label={t("tfe.workspace")}
          value={mode}
          onChange={setMode}
          panelId="topics-workspace-panel"
          variant="switcher"
          items={[
            { value: "teacher", label: t("tfe.mode.teacher") },
            { value: "student", label: t("tfe.mode.student") },
          ]}
        />
      ) : null}
      {canManage && canRequest ? (
        <div {...tabPanelProps("topics", mode, "topics-workspace-panel")}>
          {workspace}
        </div>
      ) : (
        workspace
      )}
    </div>
  );
}
