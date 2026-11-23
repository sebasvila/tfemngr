import { Link } from "react-router-dom";

import { CountChip } from "../components/CountChip";
import { ProblemAlert } from "../components/ProblemAlert";
import { useI18n } from "../i18n";
import { MODALITY_KEYS } from "../i18n/labels";
import { greetingKey } from "./homeGreeting";
import { StateCard, TaskCard } from "./home/HomeCards";
import { useHomeView } from "./home/useHomeView";

export function HomePage() {
  const { user, view, studentThesis, homeError, isLoading } = useHomeView();
  const { t, locale } = useI18n();
  const hasStaffDefence =
    user?.roles.some((role) =>
      ["TEACHER", "VICEDEAN", "DEGREE_COORDINATOR", "SUPERUSER"].includes(
        role,
      ),
    ) ?? false;
  const defenceHref = hasStaffDefence
    ? "/my-defence"
    : user?.roles.includes("STUDENT") && studentThesis
      ? `/theses/${studentThesis.id}/workspace`
      : null;

  if (!user) {
    return (
      <div className="page-stack">
        <section className="hero">
          <p className="eyebrow">{t("home.publicEyebrow")}</p>
          <h1>{t("home.publicTitle")}</h1>
          <p className="lede">{t("home.publicLede")}</p>
          <div className="link-row">
            <Link className="button" to="/login">
              {t("login.submit")}
            </Link>
          </div>
        </section>
      </div>
    );
  }

  if (!view) return null;
  const greetingName = user.first_name || user.display_name;

  return (
    <div className="page-stack home-page">
      <header className="home-intro">
        <p className="home-greeting">
          {t(greetingKey(locale), { name: greetingName })}
        </p>
        <p className="home-intro-line">{view.actionSummary}</p>
      </header>

      {homeError ? (
        <ProblemAlert error={homeError} message={t("home.loadFailed")} />
      ) : null}

      {isLoading ? (
        <p className="loading-line">{t("home.loadingTasks")}</p>
      ) : null}

      {!isLoading && view.tasks.length > 0 ? (
        <section className="home-section" aria-labelledby="home-pending-title">
          <div className="home-section-line">
            <h2 id="home-pending-title">{t("home.pendingTitle")}</h2>
            <CountChip count={view.tasks.length} />
          </div>
          <div className="home-task-list">
            {view.visibleTasks.map((task, index) => (
              <TaskCard
                key={task.id}
                task={task}
                primary={index === 0}
                showScope={view.showScope}
              />
            ))}
          </div>
          {view.overflowQueues.length > 0 ? (
            <p className="home-overflow">
              {view.overflowTasks.length === 1
                ? t("home.moreActions.one")
                : t("home.moreActions.many", {
                    count: view.overflowTasks.length,
                  })}{" "}
              {view.overflowQueues.map(([href, label], index) => (
                <span key={href}>
                  {index > 0 ? " · " : ""}
                  <Link to={href}>{label}</Link>
                </span>
              ))}
            </p>
          ) : null}
        </section>
      ) : null}

      {!isLoading && !homeError && view.studentStateCard ? (
        <StateCard card={view.studentStateCard} />
      ) : null}

      {defenceHref ? (
        <StateCard
          card={{
            tone: "neutral",
            titleKey: hasStaffDefence
              ? "p27.home.staffTitle"
              : "p27.home.title",
            bodyKey: hasStaffDefence
              ? "p27.home.staffBody"
              : "p27.home.studentBody",
            actionKey: hasStaffDefence
              ? "p27.home.staffAction"
              : "p27.home.studentAction",
            actionHref: defenceHref,
            icon: "clock",
          }}
        />
      ) : null}

      {!isLoading &&
      !homeError &&
      view.studentSummaryVisible &&
      studentThesis ? (
        <section
          className="home-section"
          aria-labelledby="home-student-thesis-title"
        >
          <div className="home-section-line">
            <h2 id="home-student-thesis-title">
              {t("home.student.thesisTitle")}
            </h2>
          </div>
          <div className="home-summary-grid">
            <div>
              <span>{t("tfe.thesis.modality")}</span>
              <strong>{t(MODALITY_KEYS[studentThesis.modality])}</strong>
            </div>
            <div>
              <span>{t("tfe.thesis.degrees")}</span>
              <strong>
                {studentThesis.degrees
                  .map((degree) => degree.code)
                  .join(" · ")}
              </strong>
            </div>
            <div>
              <span>{t("home.student.director")}</span>
              <strong>
                {studentThesis.supervisors.find(
                  (supervisor) =>
                    supervisor.role === "ADVISOR" ||
                    supervisor.role === "TUTOR",
                )?.display_name ?? t("home.student.notAvailable")}
              </strong>
            </div>
          </div>
        </section>
      ) : null}

      {!isLoading && !homeError && view.teacherNeedsOnboarding ? (
        <StateCard
          card={{
            tone: "neutral",
            titleKey: "home.teacher.noneTitle",
            bodyKey: "home.teacher.noneBody",
            actionKey: "home.teacher.createTopic",
            actionHref: "/topics",
            icon: "search",
          }}
        />
      ) : null}

      {!isLoading && !homeError && view.teacherClear ? (
        <StateCard
          card={{
            tone: "ok",
            titleKey: "home.teacher.clearTitle",
            bodyKey: "home.teacher.clearBody",
            actionKey: "home.teacher.manageTopics",
            actionHref: "/topics",
            actionSecondary: true,
            icon: "check",
          }}
        />
      ) : null}

      {!isLoading &&
      !homeError &&
      view.teacherContextVisible &&
      !view.teacherNeedsOnboarding ? (
        <section
          className="home-section"
          aria-labelledby="home-teacher-topics-title"
        >
          <div className="home-section-line">
            <h2 id="home-teacher-topics-title">
              {t("home.teacher.topicsTitle")}
            </h2>
            {!view.teacherClear ? (
              <Link className="home-quiet-link" to="/topics">
                {t("home.teacher.manageTopics")}
              </Link>
            ) : null}
          </div>
          <div className="home-summary-grid">
            <div>
              <span>{t("home.teacher.openCount")}</span>
              <strong>{view.topicCounts.open}</strong>
            </div>
            <div>
              <span>{t("home.teacher.draftCount")}</span>
              <strong>{view.topicCounts.draft}</strong>
            </div>
            <div>
              <span>{t("home.teacher.assignedCount")}</span>
              <strong>{view.topicCounts.assigned}</strong>
            </div>
          </div>
        </section>
      ) : null}

      {!isLoading &&
      !homeError &&
      !view.hasStudent &&
      !view.hasTeacher &&
      !view.tasks.length ? (
        view.genericEmpty ? (
          <StateCard card={view.genericEmpty} />
        ) : view.hasViceDean ? (
          <StateCard
            card={{
              tone: "ok",
              titleKey: "home.vice.clearTitle",
              bodyKey: "home.vice.clearBody",
              icon: "check",
            }}
          />
        ) : view.hasClerk ? (
          <StateCard
            card={{
              tone: "ok",
              titleKey: "home.registrar.clearTitle",
              bodyKey: "home.registrar.clearBody",
              icon: "check",
            }}
          />
        ) : view.hasSuperuser ? (
          <StateCard
            card={{
              tone: "ok",
              titleKey: "home.admin.clearTitle",
              bodyKey: "home.admin.clearBody",
              icon: "check",
            }}
          />
        ) : null
      ) : null}

      {view.hasSuperuser ? (
        <section className="home-system-card" aria-labelledby="home-system-title">
          <div>
            <h2 id="home-system-title">{t("home.admin.systemTitle")}</h2>
            <p>{t("home.admin.systemBody")}</p>
          </div>
          <Link
            className="button button-small button-secondary"
            to="/admin/system"
          >
            {t("home.admin.systemLink")}
          </Link>
        </section>
      ) : null}
    </div>
  );
}
