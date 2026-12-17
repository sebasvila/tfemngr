import { useInfiniteQuery, useQuery } from "@tanstack/react-query";

import { nextPageOffset } from "../paging";
import {
  getCommitteeDefenceHistory,
  getMyThesis,
  getThesis,
  getTopic,
  getTopicFormOptions,
  listAcademicYears,
  listCommitteeDefenceOverview,
  listConfidentialityRequests,
  listOverviewTopics,
  listRegistrarTasks,
  listTheses,
  listTopicRequests,
  listTopics,
  type CommitteeDefenceAppointmentFilter,
  type CommitteeDefenceFilter,
  type CommitteeDefenceQuery,
  type ConfidentialityStatus,
  type DefenceCallKind,
  type OverviewConfidentialityFilter,
  type OverviewTopicQuery,
  type RegistrarTaskStatus,
  type ThesisOverviewQuery,
  type ThesisProgressScope,
  type ThesisTopicStatus,
  type ThesisVisibleState,
  type TopicListQuery,
  type TopicRequestStatus,
  type TopicRequestWorkspace,
} from "./api";
import { tfeKeys } from "./queryKeys";

type QueryOptions = {
  enabled?: boolean;
  limit?: number;
  offset?: number;
};

type TopicRequestQueryOptions = QueryOptions & {
  topicId?: string;
  status?: TopicRequestStatus;
  topicStatus?: ThesisTopicStatus;
  active?: boolean;
};

type TopicRequestInfiniteOptions = Omit<TopicRequestQueryOptions, "offset">;

type ThesisInfiniteOptions = {
  enabled?: boolean;
  limit?: number;
  search?: string;
  degreeCode?: string;
  confidentiality?: OverviewConfidentialityFilter;
  callKind?: DefenceCallKind;
  academicYearCode?: string;
  termCode?: string;
  noCall?: boolean;
  visibleState?: ThesisVisibleState;
};

type TopicInfiniteOptions = {
  enabled?: boolean;
  limit?: number;
} & Omit<OverviewTopicQuery, "limit" | "offset">;

export function useTopicRequests(
  workspace: TopicRequestWorkspace,
  {
    enabled = true,
    limit = 100,
    offset = 0,
    topicId,
    status,
    topicStatus,
    active,
  }: TopicRequestQueryOptions = {},
) {
  return useQuery({
    queryKey: tfeKeys.topicRequests(
      workspace,
      limit,
      offset,
      topicId,
      status,
      topicStatus,
      active,
    ),
    enabled,
    queryFn: () =>
      listTopicRequests(workspace, {
        limit,
        offset,
        topicId,
        status,
        topicStatus,
        active,
      }),
  });
}

export function useTopicRequestsInfinite(
  workspace: TopicRequestWorkspace,
  {
    enabled = true,
    limit = 50,
    topicId,
    status,
    topicStatus,
    active,
  }: TopicRequestInfiniteOptions = {},
) {
  return useInfiniteQuery({
    queryKey: tfeKeys.topicRequestsInfinite(workspace, limit, {
      topicId,
      status,
      topicStatus,
      active,
    }),
    enabled,
    initialPageParam: 0,
    queryFn: ({ pageParam }) =>
      listTopicRequests(workspace, {
        limit,
        offset: pageParam,
        topicId,
        status,
        topicStatus,
        active,
      }),
    getNextPageParam: nextPageOffset,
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
  { enabled = true, limit = 100, offset = 0, ...filters }: QueryOptions & Omit<ThesisOverviewQuery, "limit" | "offset"> = {},
) {
  return useQuery({
    queryKey: tfeKeys.theses(scope, limit, offset),
    enabled,
    queryFn: () => listTheses(scope, { limit, offset, ...filters }),
  });
}

export function useThesesInfinite(
  scope: ThesisProgressScope,
  {
    enabled = true,
    limit = 50,
    search,
    degreeCode,
    confidentiality,
    callKind,
    academicYearCode,
    termCode,
    noCall,
    visibleState,
  }: ThesisInfiniteOptions = {},
) {
  const filters = {
    search: search || undefined,
    degreeCode: degreeCode || undefined,
    confidentiality,
    callKind,
    academicYearCode: academicYearCode || undefined,
    termCode: termCode || undefined,
    noCall: noCall || undefined,
    visibleState,
  };
  return useInfiniteQuery({
    queryKey: tfeKeys.thesesInfinite(scope, limit, filters),
    enabled,
    initialPageParam: 0,
    queryFn: ({ pageParam }) =>
      listTheses(scope, { limit, offset: pageParam, ...filters }),
    getNextPageParam: nextPageOffset,
  });
}

export function useCommitteeDefenceOverview(
  {
    search = "",
    degreeId = "",
    callId = "",
    committee = "ANY",
    appointment = "ANY",
    limit = 100,
    offset = 0,
  }: CommitteeDefenceQuery = {},
  { enabled = true }: Pick<QueryOptions, "enabled"> = {},
) {
  return useQuery({
    queryKey: tfeKeys.committeeDefence(
      search,
      degreeId,
      callId,
      committee as CommitteeDefenceFilter,
      appointment as CommitteeDefenceAppointmentFilter,
      limit,
      offset,
    ),
    enabled,
    placeholderData: (previousData) => previousData,
    queryFn: () =>
      listCommitteeDefenceOverview({
        search,
        degreeId,
        callId,
        committee: committee as CommitteeDefenceFilter,
        appointment: appointment as CommitteeDefenceAppointmentFilter,
        limit,
        offset,
      }),
  });
}

export function useCommitteeDefenceOverviewInfinite(
  {
    search = "",
    degreeId = "",
    callId = "",
    committee = "ANY",
    appointment = "ANY",
    limit = 100,
  }: Omit<CommitteeDefenceQuery, "offset"> = {},
  { enabled = true }: Pick<QueryOptions, "enabled"> = {},
) {
  return useInfiniteQuery({
    queryKey: tfeKeys.committeeDefenceInfinite(
      search,
      degreeId,
      callId,
      committee as CommitteeDefenceFilter,
      appointment as CommitteeDefenceAppointmentFilter,
      limit,
    ),
    enabled,
    initialPageParam: 0,
    queryFn: ({ pageParam }) =>
      listCommitteeDefenceOverview({
        search,
        degreeId,
        callId,
        committee: committee as CommitteeDefenceFilter,
        appointment: appointment as CommitteeDefenceAppointmentFilter,
        limit,
        offset: pageParam,
      }),
    getNextPageParam: nextPageOffset,
  });
}

export function useCommitteeDefenceHistory(
  thesisId: string,
  { enabled = true }: Pick<QueryOptions, "enabled"> = {},
) {
  return useQuery({
    queryKey: tfeKeys.committeeDefenceHistory(thesisId),
    enabled: enabled && Boolean(thesisId),
    queryFn: () => getCommitteeDefenceHistory(thesisId),
  });
}

export function useTopics({
  enabled = true,
  limit = 100,
  offset = 0,
  search,
  status,
  assigned,
}: QueryOptions & TopicListQuery = {}) {
  return useQuery({
    queryKey: tfeKeys.topics(
      limit,
      offset,
      search ?? "",
      status ?? "",
      assigned ?? null,
    ),
    enabled,
    queryFn: () => listTopics({ search, status, assigned, limit, offset }),
  });
}

export function useStudentTopics({
  enabled = true,
  limit = 25,
  offset = 0,
  search,
}: QueryOptions & TopicListQuery = {}) {
  return useQuery({
    queryKey: tfeKeys.studentTopics(limit, offset, search ?? ""),
    enabled,
    queryFn: () => listTopics({ search, status: "OPEN", limit, offset }),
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
  search,
  degreeCode,
  confidentiality,
}: QueryOptions & OverviewTopicQuery = {}) {
  return useQuery({
    queryKey: tfeKeys.overviewTopics(
      limit,
      offset,
      search ?? "",
      degreeCode ?? "",
      confidentiality ?? "",
    ),
    enabled,
    queryFn: () =>
      listOverviewTopics({
        search,
        degreeCode,
        confidentiality,
        limit,
        offset,
      }),
  });
}

export function useOverviewTopicsInfinite({
  enabled = true,
  limit = 100,
  search,
  degreeCode,
  confidentiality,
}: TopicInfiniteOptions = {}) {
  const filters = {
    search: search || undefined,
    degreeCode: degreeCode || undefined,
    confidentiality,
  };
  return useInfiniteQuery({
    queryKey: tfeKeys.overviewTopicsInfinite(limit, filters),
    enabled,
    initialPageParam: 0,
    queryFn: ({ pageParam }) =>
      listOverviewTopics({
        limit,
        offset: pageParam,
        ...filters,
      }),
    getNextPageParam: nextPageOffset,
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
