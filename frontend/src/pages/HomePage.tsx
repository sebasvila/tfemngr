import { useQueries, useQuery } from "@tanstack/react-query";
import { Link } from "react-router-dom";

import { api } from "../api/client";
import { unwrap } from "../api/request";
import type { components } from "../api/schema";
import { canCorrectRegistrar, isSuperuser, useAuth } from "../auth/session";
import { ProblemAlert } from "../components/ProblemAlert";
import { useI18n } from "../i18n";
import type { TranslationKey } from "../i18n/resources";

type Thesis = components["schemas"]["ThesisRead"];
type Topic = components["schemas"]["TopicRead"];

type HomeScope = "STUDENT" | "TEACHER" | "VICEDEAN" | "REGISTRAR";

type HomeTask = {
  id: string;
  scope: HomeScope;
  title: string;
  meta: string;
  statusKey: TranslationKey;
  actionKey: TranslationKey;
  href: string;
  priority: number;
  createdAt: string;
};

type HomeStateCard = {
  tone: "ok" | "pending" | "neutral";
  titleKey: TranslationKey;
  bodyKey: TranslationKey;
  bodyVars?: Record<string, string>;
  actionKey?: TranslationKey;
  actionHref?: string;
  actionSecondary?: boolean;
  icon: "check" | "clock" | "search";
};

const MAX_TASKS = 3;
const MAX_TEACHER_THESES = 10;

function scopeLabelKey(scope: HomeScope): TranslationKey {
  return `home.scope.${scope}` as TranslationKey;
}

function thesisDegreeCodes(thesis: Thesis): string {
  return thesis.degrees.map((degree) => degree.code).join(" · ");
}

function StateIcon({ kind }: { kind: HomeStateCard["icon"] }) {
  if (kind === "check") {
    return (
      <svg viewBox="0 0 24 24" aria-hidden="true">
        <path d="m5 12 4 4L19 6" />
      </svg>
    );
  }
  if (kind === "clock") {
    return (
      <svg viewBox="0 0 24 24" aria-hidden="true">
        <circle cx="12" cy="12" r="8" />
        <path d="M12 7v5l3 2" />
      </svg>
    );
  }
  return (
    <svg viewBox="0 0 24 24" aria-hidden="true">
      <path d="M5 4h11a3 3 0 0 1 3 3v13H8a3 3 0 0 1-3-3z" />
      <path d="M8 4v16" />
    </svg>
  );
}

function TaskCard({
  task,
  primary,
  showScope,
}: {
  task: HomeTask;
  primary: boolean;
  showScope: boolean;
}) {
  const { t } = useI18n();
  const kindKey: TranslationKey = task.actionKey === "home.action.reviewRequest"
    ? "home.kind.request"
    : task.actionKey === "home.action.reviewConfidentiality"
      ? "home.kind.confidentiality"
      : task.actionKey === "home.action.recordOutcome" ||
          task.actionKey === "home.action.correctRegistrar"
        ? "home.kind.registrar"
        : "home.kind.agreement";
  return (
    <article className={`home-task-card${primary ? " home-task-card-primary" : ""}`}>
      <div className="home-task-main">
        <div className="home-task-kicker">
          <span>{t(kindKey)}</span>
          {showScope ? <span className="home-scope-chip">{t(scopeLabelKey(task.scope))}</span> : null}
        </div>
        <h3>{task.title}</h3>
        <p>{task.meta}</p>
      </div>
      <div className="home-task-side">
        <span className="status-badge status-badge-pending">{t(task.statusKey)}</span>
        <Link
          className={`button button-small${primary ? "" : " button-secondary"}`}
          to={task.href}
        >
          {t(task.actionKey)}
        </Link>
      </div>
    </article>
  );
}

function StateCard({ card }: { card: HomeStateCard }) {
  const { t } = useI18n();
  return (
    <section className={`panel home-state-card home-state-card-${card.tone}`}>
      <div className="home-state-icon">
        <StateIcon kind={card.icon} />
      </div>
      <div className="home-state-copy">
        <h2>{t(card.titleKey)}</h2>
        <p>{t(card.bodyKey, card.bodyVars)}</p>
      </div>
      {card.actionKey && card.actionHref ? (
        <Link
          className={`button${card.actionSecondary ? " button-secondary" : ""}`}
          to={card.actionHref}
        >
          {t(card.actionKey)}
        </Link>
      ) : null}
    </section>
  );
}

export function HomePage() {
  const { session } = useAuth();
  const { t } = useI18n();
  const user = session?.user;
  const roles = user?.roles ?? [];
  const hasStudent = roles.includes("STUDENT");
  const hasTeacher = roles.includes("TEACHER");
  const hasViceDean = roles.includes("VICEDEAN");
  const hasClerk = roles.includes("CLERK_ADMIN") || roles.includes("CLERK_PLAIN");
  const hasSuperuser = user ? isSuperuser(user) : false;
  const canCorrect = user ? canCorrectRegistrar(user) : false;

  const studentRequestsQuery = useQuery({
    queryKey: ["home", "student-requests"],
    enabled: Boolean(user && hasStudent),
    queryFn: async () =>
      unwrap(
        await api.GET("/api/v1/topic-requests", {
          params: { query: { workspace: "STUDENT", limit: 100, offset: 0 } },
        }),
      ),
  });
  const studentAcceptedRequest = studentRequestsQuery.data?.items.find(
    (request) => request.status === "ACCEPTED" && request.thesis_id !== null,
  );
  const studentPendingRequest = studentRequestsQuery.data?.items.find(
    (request) => request.status === "PENDING",
  );
  const studentThesisId = studentAcceptedRequest?.thesis_id ?? "";
  const studentThesisQuery = useQuery({
    queryKey: ["tfe", "thesis", studentThesisId],
    enabled: Boolean(user && hasStudent && studentThesisId),
    queryFn: async () =>
      unwrap(
        await api.GET("/api/v1/theses/{thesis_id}", {
          params: { path: { thesis_id: studentThesisId } },
        }),
      ),
  });
  const studentThesis: Thesis | undefined = studentThesisQuery.data;

  const teacherRequestsQuery = useQuery({
    queryKey: ["home", "teacher-requests"],
    enabled: Boolean(user && hasTeacher),
    queryFn: async () =>
      unwrap(
        await api.GET("/api/v1/topic-requests", {
          params: { query: { workspace: "TEACHER", limit: 100, offset: 0 } },
        }),
      ),
  });
  const teacherTopicsQuery = useQuery({
    queryKey: ["home", "teacher-topics"],
    enabled: Boolean(user && hasTeacher),
    queryFn: async () =>
      unwrap(
        await api.GET("/api/v1/topics", {
          params: { query: { limit: 100, offset: 0 } },
        }),
      ),
  });
  const teacherPendingRequests =
    teacherRequestsQuery.data?.items.filter((request) => request.status === "PENDING") ?? [];
  const teacherAcceptedRequests =
    teacherRequestsQuery.data?.items
      .filter((request) => request.status === "ACCEPTED" && request.thesis_id !== null)
      .slice(0, MAX_TEACHER_THESES) ?? [];
  const teacherThesisQueries = useQueries({
    queries: teacherAcceptedRequests.map((request) => ({
      queryKey: ["tfe", "thesis", request.thesis_id],
      queryFn: async () =>
        unwrap(
          await api.GET("/api/v1/theses/{thesis_id}", {
            params: { path: { thesis_id: request.thesis_id ?? "" } },
          }),
        ),
    })),
  });

  const confidentialityQuery = useQuery({
    queryKey: ["home", "confidentiality"],
    enabled: Boolean(user && hasViceDean),
    queryFn: async () =>
      unwrap(
        await api.GET("/api/v1/confidentiality-requests", {
          params: { query: { status: "PENDING", limit: 100, offset: 0 } },
        }),
      ),
  });
  const registrarPendingQuery = useQuery({
    queryKey: ["home", "registrar-pending"],
    enabled: Boolean(user && hasClerk),
    queryFn: async () =>
      unwrap(
        await api.GET("/api/v1/registrar/tasks", {
          params: { query: { status: "PENDING", limit: 100, offset: 0 } },
        }),
      ),
  });
  const registrarFailedQuery = useQuery({
    queryKey: ["home", "registrar-failed"],
    enabled: Boolean(user && hasClerk && canCorrect),
    queryFn: async () =>
      unwrap(
        await api.GET("/api/v1/registrar/tasks", {
          params: { query: { status: "FAILED", limit: 100, offset: 0 } },
        }),
      ),
  });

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

  const tasks: HomeTask[] = [];
  let studentAgreementTask = false;

  if (studentThesis) {
    if (
      studentThesis.status === "DRAFT" &&
      !studentThesis.agreement?.student_accepted_at
    ) {
      studentAgreementTask = true;
      tasks.push({
        id: `student-agreement-${studentThesis.id}`,
        scope: "STUDENT",
        title: studentThesis.title,
        meta: [thesisDegreeCodes(studentThesis), t(`tfe.modality.${studentThesis.modality}` as never)]
          .filter(Boolean)
          .join(" · "),
        statusKey: "home.status.studentAgreement",
        actionKey: "home.action.reviewAgreement",
        href: `/theses/${studentThesis.id}`,
        priority: 10,
        createdAt: studentThesis.updated_at,
      });
    }
  }

  for (const request of teacherPendingRequests) {
    tasks.push({
      id: `teacher-request-${request.id}`,
      scope: "TEACHER",
      title: request.topic_title,
      meta: `${request.student_name} · ${request.degree_code}`,
      statusKey: "home.status.teacherRequest",
      actionKey: "home.action.reviewRequest",
      href: "/requests",
      priority: 20,
      createdAt: request.created_at,
    });
  }

  for (const query of teacherThesisQueries) {
    const thesis: Thesis | undefined = query.data;
    if (
      thesis &&
      thesis.status === "DRAFT" &&
      !thesis.agreement?.approver_accepted_at
    ) {
      tasks.push({
        id: `teacher-agreement-${thesis.id}`,
        scope: "TEACHER",
        title: thesis.title,
        meta: `${thesis.student_name} · ${thesisDegreeCodes(thesis)}`,
        statusKey: "home.status.teacherAgreement",
        actionKey: "home.action.reviewAgreement",
        href: `/theses/${thesis.id}`,
        priority: 25,
        createdAt: thesis.updated_at,
      });
    }
  }

  for (const request of confidentialityQuery.data?.items ?? []) {
    tasks.push({
      id: `confidentiality-${request.id}`,
      scope: "VICEDEAN",
      title: request.topic_title,
      meta: `${request.owner_name} · ${t(
        `tfe.confidentiality.reason.${request.reason}` as TranslationKey,
      )}`,
      statusKey: "home.status.confidentiality",
      actionKey: "home.action.reviewConfidentiality",
      href: "/confidentiality",
      priority: 40,
      createdAt: request.created_at,
    });
  }

  for (const task of registrarFailedQuery.data?.items ?? []) {
    tasks.push({
      id: `registrar-correction-${task.id}`,
      scope: "REGISTRAR",
      title: task.title,
      meta: `${task.student_name} · ${task.degree_codes.join(" · ")}`,
      statusKey: "home.status.registrarCorrection",
      actionKey: "home.action.correctRegistrar",
      href: "/registrar?status=FAILED",
      priority: 45,
      createdAt: task.updated_at,
    });
  }

  for (const task of registrarPendingQuery.data?.items ?? []) {
    tasks.push({
      id: `registrar-pending-${task.id}`,
      scope: "REGISTRAR",
      title: task.title,
      meta: `${task.student_name} · ${task.degree_codes.join(" · ")}`,
      statusKey: "home.status.registrar",
      actionKey: "home.action.recordOutcome",
      href: "/registrar",
      priority: 50,
      createdAt: task.created_at,
    });
  }

  tasks.sort(
    (left, right) =>
      left.priority - right.priority || right.createdAt.localeCompare(left.createdAt),
  );
  const visibleTasks = tasks.slice(0, MAX_TASKS);
  const taskScopes = new Set(tasks.map((task) => task.scope));
  const showScope = taskScopes.size > 1;
  const overflowTasks = tasks.slice(MAX_TASKS);
  const overflowQueues = Array.from(
    new Map(
      overflowTasks.map((task) => {
        if (task.scope === "VICEDEAN") {
          return ["/confidentiality", t("home.queue.confidentiality")];
        }
        if (task.scope === "REGISTRAR") {
          return ["/registrar", t("home.queue.registrar")];
        }
        return ["/requests", t("home.queue.requests")];
      }),
    ).entries(),
  );

  const topicItems: Topic[] = teacherTopicsQuery.data?.items ?? [];
  const topicCounts = {
    open: topicItems.filter((topic) => topic.status === "OPEN").length,
    draft: topicItems.filter((topic) => topic.status === "DRAFT").length,
    assigned: topicItems.filter((topic) => topic.status === "ASSIGNED").length,
  };

  const studentStateCard: HomeStateCard | null = (() => {
    if (!hasStudent || studentAgreementTask) return null;
    if (studentThesis) {
      const title = studentThesis.title;
      if (studentThesis.status === "DRAFT") {
        return {
          tone: "pending",
          titleKey: "home.student.waitingApproverTitle",
          bodyKey: "home.student.waitingApproverBody",
          actionKey: "home.student.viewThesis",
          actionHref: `/theses/${studentThesis.id}`,
          actionSecondary: true,
          icon: "clock",
        };
      }
      if (
        studentThesis.status === "PENDING_REGISTRAR_INSCRIPTION" ||
        studentThesis.status === "AGREED"
      ) {
        return {
          tone: "pending",
          titleKey: "home.student.waitingRegistrarTitle",
          bodyKey: "home.student.waitingRegistrarBody",
          actionKey: "home.student.viewThesis",
          actionHref: `/theses/${studentThesis.id}`,
          actionSecondary: true,
          icon: "clock",
        };
      }
      if (studentThesis.status === "INSCRIBED") {
        return {
          tone: "ok",
          titleKey: "home.student.clearTitle",
          bodyKey: "home.student.clearBody",
          bodyVars: { title },
          actionKey: "home.student.viewThesis",
          actionHref: `/theses/${studentThesis.id}`,
          actionSecondary: true,
          icon: "check",
        };
      }
      if (studentThesis.status === "REGISTRAR_INSCRIPTION_REJECTED") {
        return {
          tone: "pending",
          titleKey: "home.student.registrarRejectedTitle",
          bodyKey: "home.student.registrarRejectedBody",
          actionKey: "home.student.viewThesis",
          actionHref: `/theses/${studentThesis.id}`,
          actionSecondary: true,
          icon: "clock",
        };
      }
      if (studentThesis.status === "CANCELLED") {
        return {
          tone: "neutral",
          titleKey: "home.student.cancelledTitle",
          bodyKey: "home.student.cancelledBody",
          bodyVars: { title },
          actionKey: "home.student.openTopics",
          actionHref: "/topics",
          icon: "search",
        };
      }
    }
    if (studentPendingRequest) {
      return {
        tone: "pending",
        titleKey: "home.student.pendingRequestTitle",
        bodyKey: "home.student.pendingRequestBody",
        bodyVars: { title: studentPendingRequest.topic_title },
        actionKey: "home.student.viewRequest",
        actionHref: "/requests",
        actionSecondary: true,
        icon: "clock",
      };
    }
    return {
      tone: "neutral",
      titleKey: "home.student.noThesisTitle",
      bodyKey: "home.student.noThesisBody",
      actionKey: "home.student.openTopics",
      actionHref: "/topics",
      icon: "search",
    };
  })();

  const showGenericEmpty =
    !studentStateCard &&
    !hasTeacher &&
    !tasks.length &&
    !hasViceDean &&
    !hasClerk &&
    !hasSuperuser;
  const genericEmpty: HomeStateCard | null = showGenericEmpty
    ? {
        tone: "neutral",
        titleKey: "home.coordinator.emptyTitle",
        bodyKey: "home.coordinator.emptyBody",
        icon: "search",
      }
    : null;

  const actionSummary = (() => {
    if (tasks.length === 0) return t("home.summary.none");
    if (tasks.length === 1) return t("home.summary.one");
    return t("home.summary.many", { count: tasks.length });
  })();

  const studentSummaryVisible = Boolean(studentThesis && studentAgreementTask);
  const teacherContextVisible = hasTeacher && (topicItems.length > 0 || !tasks.length);
  const teacherNeedsOnboarding = hasTeacher && topicItems.length === 0 && !tasks.length;
  const teacherClear = hasTeacher && topicItems.length > 0 && !tasks.length;

  const queryErrors = [
    studentRequestsQuery.error,
    studentThesisQuery.error,
    teacherRequestsQuery.error,
    teacherTopicsQuery.error,
    ...teacherThesisQueries.map((query) => query.error),
    confidentialityQuery.error,
    registrarPendingQuery.error,
    registrarFailedQuery.error,
  ].filter(Boolean);
  const homeError = queryErrors[0] as Error | undefined;
  const isLoading =
    studentRequestsQuery.isLoading ||
    studentThesisQuery.isLoading ||
    teacherRequestsQuery.isLoading ||
    teacherTopicsQuery.isLoading ||
    teacherThesisQueries.some((query) => query.isLoading) ||
    confidentialityQuery.isLoading ||
    registrarPendingQuery.isLoading ||
    registrarFailedQuery.isLoading;

  const greetingName = user.first_name || user.display_name;

  return (
    <div className="page-stack home-page">
      <header className="home-intro">
        <p className="home-greeting">{t("home.greeting", { name: greetingName })}</p>
        <p className="home-intro-line">{actionSummary}</p>
      </header>

      {homeError ? <ProblemAlert error={homeError} message={t("home.loadFailed")} /> : null}

      {isLoading ? <p className="loading-line">{t("home.loadingTasks")}</p> : null}

      {!isLoading && tasks.length > 0 ? (
        <section className="home-section" aria-labelledby="home-pending-title">
          <div className="home-section-line">
            <h2 id="home-pending-title">{t("home.pendingTitle")}</h2>
            <span className="home-count">{tasks.length}</span>
          </div>
          <div className="home-task-list">
            {visibleTasks.map((task, index) => (
              <TaskCard
                key={task.id}
                task={task}
                primary={index === 0}
                showScope={showScope}
              />
            ))}
          </div>
          {overflowQueues.length > 0 ? (
            <p className="home-overflow">
              {overflowTasks.length === 1
                ? t("home.moreActions.one")
                : t("home.moreActions.many", { count: overflowTasks.length })}{" "}
              {overflowQueues.map(([href, label], index) => (
                <span key={href}>
                  {index > 0 ? " · " : ""}
                  <Link to={href}>{label}</Link>
                </span>
              ))}
            </p>
          ) : null}
        </section>
      ) : null}

      {!isLoading && !homeError && studentStateCard ? <StateCard card={studentStateCard} /> : null}

      {!isLoading && !homeError && studentSummaryVisible && studentThesis ? (
        <section className="home-section" aria-labelledby="home-student-thesis-title">
          <div className="home-section-line">
            <h2 id="home-student-thesis-title">{t("home.student.thesisTitle")}</h2>
          </div>
          <div className="home-summary-grid">
            <div>
              <span>{t("tfe.thesis.modality")}</span>
              <strong>{t(`tfe.modality.${studentThesis.modality}` as never)}</strong>
            </div>
            <div>
              <span>{t("tfe.thesis.degrees")}</span>
              <strong>{thesisDegreeCodes(studentThesis)}</strong>
            </div>
            <div>
              <span>{t("home.student.director")}</span>
              <strong>
                {studentThesis.supervisors.find(
                  (supervisor) =>
                    supervisor.role === "ADVISOR" || supervisor.role === "TUTOR",
                )?.display_name ?? t("home.student.notAvailable")}
              </strong>
            </div>
          </div>
        </section>
      ) : null}

      {!isLoading && !homeError && teacherNeedsOnboarding ? (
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

      {!isLoading && !homeError && teacherClear ? (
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

      {!isLoading && !homeError && teacherContextVisible && !teacherNeedsOnboarding ? (
        <section className="home-section" aria-labelledby="home-teacher-topics-title">
          <div className="home-section-line">
            <h2 id="home-teacher-topics-title">{t("home.teacher.topicsTitle")}</h2>
            {!teacherClear ? (
              <Link className="home-quiet-link" to="/topics">
                {t("home.teacher.manageTopics")}
              </Link>
            ) : null}
          </div>
          <div className="home-summary-grid">
            <div>
              <span>{t("home.teacher.openCount")}</span>
              <strong>{topicCounts.open}</strong>
            </div>
            <div>
              <span>{t("home.teacher.draftCount")}</span>
              <strong>{topicCounts.draft}</strong>
            </div>
            <div>
              <span>{t("home.teacher.assignedCount")}</span>
              <strong>{topicCounts.assigned}</strong>
            </div>
          </div>
        </section>
      ) : null}

      {!isLoading && !homeError && !hasStudent && !hasTeacher && !tasks.length ? (
        genericEmpty ? (
          <StateCard card={genericEmpty} />
        ) : hasViceDean ? (
          <StateCard
            card={{
              tone: "ok",
              titleKey: "home.vice.clearTitle",
              bodyKey: "home.vice.clearBody",
              icon: "check",
            }}
          />
        ) : hasClerk ? (
          <StateCard
            card={{
              tone: "ok",
              titleKey: "home.registrar.clearTitle",
              bodyKey: "home.registrar.clearBody",
              icon: "check",
            }}
          />
        ) : hasSuperuser ? (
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

      {hasSuperuser ? (
        <section className="home-system-card" aria-labelledby="home-system-title">
          <div>
            <h2 id="home-system-title">{t("home.admin.systemTitle")}</h2>
            <p>{t("home.admin.systemBody")}</p>
          </div>
          <Link className="button button-small button-secondary" to="/admin/system">
            {t("home.admin.systemLink")}
          </Link>
        </section>
      ) : null}
    </div>
  );
}
