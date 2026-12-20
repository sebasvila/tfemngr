import type { components } from "../../api/schema";
import { formatSchoolDateTime } from "../../i18n/format";
import type { I18nContextValue } from "../../i18n/I18nContext";
import {
  CONFIDENTIALITY_REASON_KEYS,
  MODALITY_KEYS,
  type HomeScope,
} from "../../i18n/labels";
import type { Locale, TranslationKey } from "../../i18n/resources";

type Thesis = components["schemas"]["ThesisRead"];
type ThesisOverview = components["schemas"]["ThesisOverviewRead"];
type Topic = components["schemas"]["TopicRead"];
type TopicRequest = components["schemas"]["TopicRequestRead"];
type Confidentiality = components["schemas"]["ConfidentialityRead"];
type RegistrarTask = components["schemas"]["RegistrarTaskRead"];
type ApproverSubmission = components["schemas"]["ApproverSubmissionRead"];

export type HomeTask = {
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

export type HomeStateCard = {
  tone: "ok" | "pending" | "neutral";
  titleKey: TranslationKey;
  bodyKey: TranslationKey;
  bodyVars?: Record<string, string>;
  actionKey?: TranslationKey;
  actionHref?: string;
  actionSecondary?: boolean;
  icon: "check" | "clock" | "search";
};

export const MAX_TASKS = 3;

type HomeViewInput = {
  hasStudent: boolean;
  hasTeacher: boolean;
  hasViceDean: boolean;
  hasClerk: boolean;
  hasSuperuser: boolean;
  studentThesis: Thesis | undefined;
  studentPendingRequest: TopicRequest | undefined;
  teacherPendingRequests: readonly TopicRequest[];
  teacherPendingRequestCount?: number;
  teacherTheses: readonly ThesisOverview[];
  approverSubmissions?: readonly ApproverSubmission[];
  approverSubmissionCount?: number;
  activeCommitteeCount?: number;
  confidentialityRequests: readonly Confidentiality[];
  registrarTasks: readonly RegistrarTask[];
  teacherTopics: readonly Topic[];
  teacherTopicTotal?: number;
  teacherTopicCounts?: { open: number; draft: number; assigned: number };
  locale?: Locale;
  t: I18nContextValue["t"];
};

export type HomeView = {
  tasks: HomeTask[];
  visibleTasks: HomeTask[];
  taskCount: number;
  overflowCount: number;
  showScope: boolean;
  overflowTasks: HomeTask[];
  overflowQueues: Array<[string, string]>;
  topicCounts: { open: number; draft: number; assigned: number };
  studentStateCard: HomeStateCard | null;
  genericEmpty: HomeStateCard | null;
  actionSummary: string;
  studentSummaryVisible: boolean;
  teacherContextVisible: boolean;
  teacherNeedsOnboarding: boolean;
  teacherClear: boolean;
  activeCommitteeCount: number;
  hasStudent: boolean;
  hasTeacher: boolean;
  hasViceDean: boolean;
  hasClerk: boolean;
  hasSuperuser: boolean;
};

function thesisDegreeCodes(thesis: Thesis): string {
  return thesis.degrees.map((degree) => degree.code).join(" · ");
}

export function buildHomeView({
  hasStudent,
  hasTeacher,
  hasViceDean,
  hasClerk,
  hasSuperuser,
  studentThesis,
  studentPendingRequest,
  teacherPendingRequests,
  teacherPendingRequestCount = teacherPendingRequests.length,
  teacherTheses,
  approverSubmissions = [],
  approverSubmissionCount = approverSubmissions.length,
  activeCommitteeCount = 0,
  confidentialityRequests,
  registrarTasks,
  teacherTopics,
  teacherTopicTotal = teacherTopics.length,
  teacherTopicCounts,
  locale = "en",
  t,
}: HomeViewInput): HomeView {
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
        meta: [
          thesisDegreeCodes(studentThesis),
          t(MODALITY_KEYS[studentThesis.modality]),
        ]
          .filter(Boolean)
          .join(" · "),
        statusKey: "home.status.studentAgreement",
        actionKey: "home.action.reviewAgreement",
        href: `/theses/${studentThesis.id}/workspace`,
        priority: 10,
        createdAt: studentThesis.updated_at,
      });
    }
  }

  for (const submission of approverSubmissions) {
    tasks.push({
      id: `approver-submission-${submission.submission_version_id}`,
      scope: "TEACHER",
      title: submission.thesis_title,
      meta: [
        submission.student_display_name,
        submission.degree_code,
        submission.call_code,
        `v${submission.version_number}`,
        t("home.meta.deadline", {
          date: formatSchoolDateTime(submission.submission_deadline, locale),
        }),
      ]
        .filter(Boolean)
        .join(" · "),
      statusKey: "home.status.approverSubmission",
      actionKey: "home.action.reviewSubmission",
      href: `/approver/submissions/${submission.submission_version_id}`,
      priority: 15,
      createdAt: submission.submission_deadline,
    });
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

  for (const thesis of teacherTheses) {
    if (thesis.your_role !== "ADVISOR" && thesis.your_role !== "TUTOR") continue;
    // Assignment already records the advisor's acceptance, so only a draft
    // without it needs the teacher (see ThesisService.accept_agreement).
    if (thesis.status === "DRAFT" && !thesis.approver_accepted_at) {
      tasks.push({
        id: `teacher-thesis-${thesis.id}`,
        scope: "TEACHER",
        title: thesis.title,
        meta: [thesis.student_name, thesis.degree_codes.join(" · ")]
          .filter(Boolean)
          .join(" · "),
        statusKey: "home.status.teacherAgreement",
        actionKey: "home.action.reviewAgreement",
        href: `/theses/${thesis.id}`,
        priority: 25,
        createdAt: thesis.updated_at,
      });
    }
  }

  for (const request of confidentialityRequests) {
    tasks.push({
      id: `confidentiality-${request.id}`,
      scope: "VICEDEAN",
      title: request.topic_title,
      meta: `${request.owner_name} · ${t(
        CONFIDENTIALITY_REASON_KEYS[request.reason],
      )}`,
      statusKey: "home.status.confidentiality",
      actionKey: "home.action.reviewConfidentiality",
      href: "/confidentiality",
      priority: 40,
      createdAt: request.created_at,
    });
  }

  for (const task of registrarTasks) {
    if (task.task_type !== "THESIS_INSCRIPTION") continue;
    tasks.push({
      id: `registrar-pending-${task.id}`,
      scope: "REGISTRAR",
      title: task.title ?? task.task_type,
      meta: [task.student_name, task.degree_codes.join(" · ")]
        .filter(Boolean)
        .join(" · "),
      statusKey: "home.status.registrar",
      actionKey: "home.action.recordOutcome",
      href: "/registrar",
      priority: 50,
      createdAt: task.created_at,
    });
  }

  tasks.sort(
    (left, right) =>
      left.priority - right.priority ||
      right.createdAt.localeCompare(left.createdAt),
  );
  const unloadedTeacherRequests = Math.max(
    0,
    teacherPendingRequestCount - teacherPendingRequests.length,
  );
  const unloadedApproverSubmissions = Math.max(
    0,
    approverSubmissionCount - approverSubmissions.length,
  );
  const taskCount =
    tasks.length + unloadedTeacherRequests + unloadedApproverSubmissions;
  const visibleTasks = tasks.slice(0, MAX_TASKS);
  const overflowCount = Math.max(0, taskCount - visibleTasks.length);
  const taskScopes = new Set(tasks.map((task) => task.scope));
  if (unloadedTeacherRequests > 0 || unloadedApproverSubmissions > 0) {
    taskScopes.add("TEACHER");
  }
  const showScope = taskScopes.size > 1;
  const overflowTasks = tasks.slice(MAX_TASKS);
  const overflowQueueMap = new Map(
    overflowTasks.map((task) => {
      if (task.actionKey === "home.action.reviewSubmission") {
        return [
          "/approver/submissions",
          t("home.queue.approverSubmissions"),
        ];
      }
      if (task.scope === "VICEDEAN") {
        return ["/confidentiality", t("home.queue.confidentiality")];
      }
      if (task.scope === "REGISTRAR") {
        return ["/registrar", t("home.queue.registrar")];
      }
      return ["/requests", t("home.queue.requests")];
    }),
  );
  if (unloadedTeacherRequests > 0) {
    overflowQueueMap.set("/requests", t("home.queue.requests"));
  }
  if (unloadedApproverSubmissions > 0) {
    overflowQueueMap.set(
      "/approver/submissions",
      t("home.queue.approverSubmissions"),
    );
  }
  const overflowQueues = Array.from(overflowQueueMap.entries());

  const topicCounts = teacherTopicCounts ?? {
    open: teacherTopics.filter((topic) => topic.status === "OPEN").length,
    draft: teacherTopics.filter((topic) => topic.status === "DRAFT").length,
    assigned: teacherTopics.filter((topic) => topic.status === "ASSIGNED")
      .length,
  };

  const studentStateCard: HomeStateCard | null = (() => {
    if (!hasStudent || studentAgreementTask) return null;
    if (studentThesis) {
      const title = studentThesis.title;
      if (
        studentThesis.status === "PENDING_REGISTRAR_INSCRIPTION" ||
        studentThesis.status === "AGREED"
      ) {
        return {
          tone: "pending",
          titleKey: "home.student.waitingRegistrarTitle",
          bodyKey: "home.student.waitingRegistrarBody",
          actionKey: "home.student.viewThesis",
          actionHref: `/theses/${studentThesis.id}/workspace`,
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
          actionHref: `/theses/${studentThesis.id}/workspace`,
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
          actionHref: `/theses/${studentThesis.id}/workspace`,
          actionSecondary: true,
          icon: "clock",
        };
      }
      if (studentThesis.status === "CANCELLED") {
        if (studentThesis.registrar_rejection) {
          return {
            tone: "pending",
            titleKey: "home.student.registrarRejectedTitle",
            bodyKey: "home.student.registrarRejectedBody",
            bodyVars: { title },
            actionKey: "home.student.viewThesis",
            actionHref: `/theses/${studentThesis.id}/workspace`,
            actionSecondary: true,
            icon: "clock",
          };
        }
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
    !hasViceDean &&
    !hasClerk &&
    !hasSuperuser &&
    taskCount === 0;
  const genericEmpty: HomeStateCard | null = showGenericEmpty
    ? {
        tone: "neutral",
        titleKey: "home.coordinator.emptyTitle",
        bodyKey: "home.coordinator.emptyBody",
        icon: "search",
      }
    : null;

  const actionSummary =
    taskCount === 0
      ? t("home.summary.none")
      : taskCount === 1
        ? t("home.summary.one")
        : t("home.summary.many", { count: taskCount });

  const studentSummaryVisible = Boolean(studentThesis && studentAgreementTask);
  const teacherContextVisible =
    hasTeacher && (teacherTopicTotal > 0 || taskCount === 0);
  const teacherNeedsOnboarding =
    hasTeacher && teacherTopicTotal === 0 && taskCount === 0;
  const teacherClear =
    hasTeacher && teacherTopicTotal > 0 && taskCount === 0;

  return {
    tasks,
    visibleTasks,
    taskCount,
    overflowCount,
    showScope,
    overflowTasks,
    overflowQueues,
    topicCounts,
    studentStateCard,
    genericEmpty,
    actionSummary,
    studentSummaryVisible,
    teacherContextVisible,
    teacherNeedsOnboarding,
    teacherClear,
    activeCommitteeCount,
    hasStudent,
    hasTeacher,
    hasViceDean,
    hasClerk,
    hasSuperuser,
  };
}
