import { useQuery } from "@tanstack/react-query";

import {
  getMyThesis,
  getThesis,
  getTopic,
  getTopicFormOptions,
  listAcademicYears,
  listConfidentialityRequests,
  listOverviewTopics,
  listRegistrarTasks,
  listTheses,
  listTopicRequests,
  listTopics,
  type ConfidentialityStatus,
  type RegistrarTaskStatus,
  type ThesisProgressScope,
  type TopicRequestWorkspace,
} from "./api";
import { tfeKeys } from "./queryKeys";

type QueryOptions = {
  enabled?: boolean;
  limit?: number;
  offset?: number;
};

type TopicRequestQueryOptions = QueryOptions & { topicId?: string };

export function useTopicRequests(
  workspace: TopicRequestWorkspace,
  { enabled = true, limit = 100, offset = 0, topicId }: TopicRequestQueryOptions = {},
) {
  return useQuery({
    queryKey: tfeKeys.topicRequests(workspace, limit, offset, topicId),
    enabled,
    queryFn: () => listTopicRequests(workspace, { limit, offset, topicId }),
  });
}

export function useThesis(
  thesisId: string,
  { enabled = true }: Pick<QueryOptions, "enabled"> = {},
) {
  return useQuery({
    queryKey: tfeKeys.thesis(thesisId),
    enabled: enabled && Boolean(thesisId),
    queryFn: () => getThesis(thesisId),
  });
}

export function useTopic(
  topicId: string,
  { enabled = true }: Pick<QueryOptions, "enabled"> = {},
) {
  return useQuery({
    queryKey: tfeKeys.topic(topicId),
    enabled: enabled && Boolean(topicId),
    queryFn: () => getTopic(topicId),
  });
}

export function useMyThesis({ enabled = true }: Pick<QueryOptions, "enabled"> = {}) {
  return useQuery({
    queryKey: tfeKeys.myThesis,
    enabled,
    queryFn: getMyThesis,
  });
}

export function useTheses(
  scope: ThesisProgressScope,
  { enabled = true, limit = 100, offset = 0 }: QueryOptions = {},
) {
  return useQuery({
    queryKey: tfeKeys.theses(scope, limit, offset),
    enabled,
    queryFn: () => listTheses(scope, { limit, offset }),
  });
}

export function useTopics({ enabled = true, limit = 100, offset = 0 }: QueryOptions = {}) {
  return useQuery({
    queryKey: tfeKeys.topics(limit, offset),
    enabled,
    queryFn: () => listTopics({ limit, offset }),
  });
}

export function useStudentTopics({
  enabled = true,
  limit = 100,
  offset = 0,
}: QueryOptions = {}) {
  return useQuery({
    queryKey: tfeKeys.studentTopics(limit, offset),
    enabled,
    queryFn: () => listTopics({ limit, offset }),
  });
}

export function useTopicFormOptions({ enabled = true }: Pick<QueryOptions, "enabled"> = {}) {
  return useQuery({
    queryKey: tfeKeys.topicFormOptions,
    enabled,
    queryFn: getTopicFormOptions,
  });
}

export function useOverviewTopics({
  enabled = true,
  limit = 100,
  offset = 0,
}: QueryOptions = {}) {
  return useQuery({
    queryKey: tfeKeys.overviewTopics(limit, offset),
    enabled,
    queryFn: () => listOverviewTopics({ limit, offset }),
  });
}

export function useConfidentialityRequests(
  status: ConfidentialityStatus,
  { enabled = true, limit = 100, offset = 0 }: QueryOptions = {},
) {
  return useQuery({
    queryKey: tfeKeys.confidentiality(status, limit, offset),
    enabled,
    queryFn: () => listConfidentialityRequests(status, { limit, offset }),
  });
}

export function useRegistrarTasks(
  status: RegistrarTaskStatus | "",
  { enabled = true, limit = 100, offset = 0 }: QueryOptions = {},
) {
  return useQuery({
    queryKey: tfeKeys.registrar(status, limit, offset),
    enabled,
    queryFn: () => listRegistrarTasks(status, { limit, offset }),
  });
}

export function useAcademicYears({
  enabled = true,
  limit = 100,
  offset = 0,
}: QueryOptions = {}) {
  return useQuery({
    queryKey: tfeKeys.academicYears(limit, offset),
    enabled,
    queryFn: () => listAcademicYears({ limit, offset }),
  });
}
