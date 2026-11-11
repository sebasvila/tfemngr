import type { components } from "../../api/schema";
import { isSuperuser, useAuth } from "../../auth/session";
import {
  useConfidentialityRequests,
  useRegistrarTasks,
  useTheses,
  useThesis,
  useTopicRequests,
  useTopics,
} from "../../features/tfe/queries";
import { useI18n } from "../../i18n";
import { buildHomeView } from "./homeView";

type Thesis = components["schemas"]["ThesisRead"];
type TopicRequest = components["schemas"]["TopicRequestRead"];

export function useHomeView() {
  const { session } = useAuth();
  const { t } = useI18n();
  const user = session?.user;
  const roles = user?.roles ?? [];
  const hasStudent = roles.includes("STUDENT");
  const hasTeacher = roles.includes("TEACHER");
  const hasViceDean = roles.includes("VICEDEAN");
  const hasClerk =
    roles.includes("CLERK_ADMIN") || roles.includes("CLERK_PLAIN");
  const hasSuperuser = user ? isSuperuser(user) : false;

  const studentRequestsQuery = useTopicRequests("STUDENT", {
    enabled: Boolean(user && hasStudent),
  });
  const studentRequests = studentRequestsQuery.data?.items ?? [];
  const studentThesisRequest =
    studentRequests.find(
      (request) =>
        request.status === "ACCEPTED" && request.thesis_id !== null,
    ) ?? studentRequests.find((request) => request.thesis_id !== null);
  const studentPendingRequest: TopicRequest | undefined =
    studentRequests.find((request) => request.status === "PENDING");
  const studentThesisId = studentThesisRequest?.thesis_id ?? "";
  const studentThesisQuery = useThesis(studentThesisId, {
    enabled: Boolean(user && hasStudent && studentThesisId),
  });
  const studentThesis: Thesis | undefined = studentThesisQuery.data;

  const teacherRequestsQuery = useTopicRequests("TEACHER", {
    enabled: Boolean(user && hasTeacher),
  });
  const teacherTopicsQuery = useTopics({
    enabled: Boolean(user && hasTeacher),
  });
  const teacherThesesQuery = useTheses("MINE", {
    enabled: Boolean(user && hasTeacher),
  });
  const teacherPendingRequests =
    teacherRequestsQuery.data?.items.filter(
      (request) =>
        request.status === "PENDING" && request.topic_status === "OPEN",
    ) ?? [];

  const confidentialityQuery = useConfidentialityRequests("PENDING", {
    enabled: Boolean(user && hasViceDean),
  });
  const registrarPendingQuery = useRegistrarTasks("PENDING", {
    enabled: Boolean(user && hasClerk),
  });

  const view = user
    ? buildHomeView({
        hasStudent,
        hasTeacher,
        hasViceDean,
        hasClerk,
        hasSuperuser,
        studentThesis,
        studentPendingRequest,
        teacherPendingRequests,
        teacherTheses: teacherThesesQuery.data?.items ?? [],
        confidentialityRequests: confidentialityQuery.data?.items ?? [],
        registrarTasks: registrarPendingQuery.data?.items ?? [],
        teacherTopics: teacherTopicsQuery.data?.items ?? [],
        t,
      })
    : null;

  const queryErrors = [
    studentRequestsQuery.error,
    studentThesisQuery.error,
    teacherRequestsQuery.error,
    teacherTopicsQuery.error,
    teacherThesesQuery.error,
    confidentialityQuery.error,
    registrarPendingQuery.error,
  ].filter(Boolean);
  const homeError = queryErrors[0] as Error | undefined;
  const isLoading =
    studentRequestsQuery.isLoading ||
    studentThesisQuery.isLoading ||
    teacherRequestsQuery.isLoading ||
    teacherTopicsQuery.isLoading ||
    teacherThesesQuery.isLoading ||
    confidentialityQuery.isLoading ||
    registrarPendingQuery.isLoading;

  return { user, view, studentThesis, homeError, isLoading };
}
