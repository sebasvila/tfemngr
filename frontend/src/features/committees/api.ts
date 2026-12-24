import type { QueryClient } from "@tanstack/react-query";

import { api } from "../../api/client";
import { unwrap } from "../../api/request";
import type { components } from "../../api/schema";

type CommitteeIssueCreate = components["schemas"]["CommitteeIssueCreate"];
type CommitteeIssueRead = components["schemas"]["CommitteeIssueRead"];
type CommitteeIssueDecision = components["schemas"]["CommitteeIssueDecision"];
type CommitteeIssueDismiss = components["schemas"]["CommitteeIssueDismiss"];
type CommitteeIssueDecisionRead =
  components["schemas"]["CommitteeIssueDecisionRead"];
type CommitteeReplacementCreate =
  components["schemas"]["CommitteeReplacementCreate"];
type CommitteeReplacementRetry =
  components["schemas"]["CommitteeReplacementRetry"];
type CommitteeReplacementReject =
  components["schemas"]["CommitteeReplacementReject"];
type CommitteeReplacementRead =
  components["schemas"]["CommitteeReplacementRead"];
type CommitteeIssueList = components["schemas"]["CommitteeIssueList"];
type CommitteeReplacementList =
  components["schemas"]["CommitteeReplacementList"];
type CommitteeReplacementCandidateList =
  components["schemas"]["CommitteeReplacementCandidateList"];
type CommitteeCallList = components["schemas"]["CommitteeCallList"];
type CommitteeConsoleRead = components["schemas"]["CommitteeConsoleRead"];
type CommitteeRunList = components["schemas"]["CommitteeRunList"];
type CommitteeRunRead = components["schemas"]["CommitteeRunRead"];
type CommitteeRunStatus = components["schemas"]["CommitteeRunStatus"];
type CommitteeSummaryList = components["schemas"]["CommitteeSummaryList"];
type CommitteeRead = components["schemas"]["CommitteeRead"];
type CommitteeStatus = components["schemas"]["CommitteeStatus"];
type MyCommitteeList = components["schemas"]["MyCommitteeList"];
type CommitteeIssueStatus = components["schemas"]["CommitteeIssueStatus"];
type CommitteeReplacementStatus =
  components["schemas"]["CommitteeReplacementStatus"];
type CommitteeReplacementMode =
  components["schemas"]["CommitteeReplacementMode"];

export async function listMyCommittees(
  { limit = 100, offset = 0 }: { limit?: number; offset?: number } = {},
): Promise<MyCommitteeList> {
  return unwrap(
    await api.GET("/api/v1/me/committees", {
      params: { query: { limit, offset } },
    }),
  );
}

export async function listCommitteeCalls(): Promise<CommitteeCallList> {
  return unwrap(await api.GET("/api/v1/committee-calls"));
}

export async function getCommitteeConsole(): Promise<CommitteeConsoleRead> {
  return unwrap(await api.GET("/api/v1/committee-console"));
}

export async function listCommitteeCallsWithConsole(
  queryClient: QueryClient,
): Promise<CommitteeCallList> {
  const data = await getCommitteeConsole();
  if (data.default_call_id) {
    queryClient.setQueryData(
      ["committees", "runs", data.default_call_id, "", 0],
      data.runs,
    );
    queryClient.setQueryData(
      ["committees", "list", data.default_call_id, "", 0],
      data.committees,
    );
  }
  return data.calls;
}

export async function prefetchCommitteeConsole(
  queryClient: QueryClient,
): Promise<void> {
  await queryClient.prefetchQuery({
    queryKey: ["committees", "calls"],
    queryFn: () => listCommitteeCallsWithConsole(queryClient),
  });
}

export async function listCommitteeRuns(
  callId: string,
  status?: CommitteeRunStatus,
  { limit = 25, offset = 0 }: { limit?: number; offset?: number } = {},
): Promise<CommitteeRunList> {
  return unwrap(
    await api.GET("/api/v1/defence-calls/{call_id}/committee-runs", {
      params: {
        path: { call_id: callId },
        query: { status, limit, offset },
      },
    }),
  );
}

export async function createCommitteeRun(
  callId: string,
): Promise<CommitteeRunRead> {
  return unwrap(
    await api.POST("/api/v1/defence-calls/{call_id}/committee-runs", {
      params: { path: { call_id: callId } },
      body: { scope: "CALL", trigger: "MAIN" },
    }),
  );
}

export async function getCommitteeRun(
  runId: string,
): Promise<CommitteeRunRead> {
  return unwrap(
    await api.GET("/api/v1/committee-runs/{run_id}", {
      params: { path: { run_id: runId } },
    }),
  );
}

export async function listCallCommittees(
  callId: string,
  status?: CommitteeStatus,
  { limit = 50, offset = 0 }: { limit?: number; offset?: number } = {},
): Promise<CommitteeSummaryList> {
  return unwrap(
    await api.GET("/api/v1/defence-calls/{call_id}/committees", {
      params: {
        path: { call_id: callId },
        query: { status, limit, offset },
      },
    }),
  );
}

export async function getCommittee(
  committeeId: string,
): Promise<CommitteeRead> {
  return unwrap(
    await api.GET("/api/v1/committees/{committee_id}", {
      params: { path: { committee_id: committeeId } },
    }),
  );
}

export async function fileCommitteeIssue(
  committeeId: string,
  body: CommitteeIssueCreate,
): Promise<CommitteeIssueRead> {
  return unwrap(
    await api.POST("/api/v1/committees/{committee_id}/issues", {
      params: { path: { committee_id: committeeId } },
      body,
    }),
  );
}

export async function acceptCommitteeIssue(
  issueId: string,
  body: CommitteeIssueDecision,
): Promise<CommitteeIssueDecisionRead> {
  return unwrap(
    await api.POST("/api/v1/committee-issues/{issue_id}/accept", {
      params: { path: { issue_id: issueId } },
      body,
    }),
  );
}

export async function dismissCommitteeIssue(
  issueId: string,
  body: CommitteeIssueDismiss,
): Promise<CommitteeIssueRead> {
  return unwrap(
    await api.POST("/api/v1/committee-issues/{issue_id}/dismiss", {
      params: { path: { issue_id: issueId } },
      body,
    }),
  );
}

export async function requestCommitteeReplacement(
  committeeId: string,
  body: CommitteeReplacementCreate,
): Promise<CommitteeReplacementRead> {
  return unwrap(
    await api.POST("/api/v1/committees/{committee_id}/replacements", {
      params: { path: { committee_id: committeeId } },
      body,
    }),
  );
}

export async function listCommitteeReplacementCandidates(
  committeeId: string,
  params: {
    replacedMemberId: string;
    mode?: CommitteeReplacementMode;
    search?: string;
    limit?: number;
    offset?: number;
  },
): Promise<CommitteeReplacementCandidateList> {
  return unwrap(
    await api.GET(
      "/api/v1/committees/{committee_id}/replacement-candidates",
      {
        params: {
          path: { committee_id: committeeId },
          query: {
            replaced_member_id: params.replacedMemberId,
            mode: params.mode,
            search: params.search || undefined,
            limit: params.limit ?? 20,
            offset: params.offset ?? 0,
          },
        },
      },
    ),
  );
}

export async function retryCommitteeReplacement(
  replacementId: string,
  body: CommitteeReplacementRetry,
): Promise<CommitteeReplacementRead> {
  return unwrap(
    await api.POST("/api/v1/committee-replacements/{replacement_id}/retry", {
      params: { path: { replacement_id: replacementId } },
      body,
    }),
  );
}

export async function rejectCommitteeReplacement(
  replacementId: string,
  body: CommitteeReplacementReject,
): Promise<CommitteeReplacementRead> {
  return unwrap(
    await api.POST("/api/v1/committee-replacements/{replacement_id}/reject", {
      params: { path: { replacement_id: replacementId } },
      body,
    }),
  );
}

export async function getCommitteeReplacement(
  replacementId: string,
): Promise<CommitteeReplacementRead> {
  return unwrap(
    await api.GET("/api/v1/committee-replacements/{replacement_id}", {
      params: { path: { replacement_id: replacementId } },
    }),
  );
}

export async function listCommitteeIssues(
  params: {
    status?: CommitteeIssueStatus;
    unresolved?: boolean;
    committeeId?: string;
    limit?: number;
    offset?: number;
  } = {},
): Promise<CommitteeIssueList> {
  return unwrap(
    await api.GET("/api/v1/committee-issues", {
      params: {
        query: {
          limit: params.limit ?? 100,
          offset: params.offset ?? 0,
          status: params.status,
          unresolved: params.unresolved,
          committee_id: params.committeeId,
        },
      },
    }),
  );
}

export async function listCommitteeReplacements(
  params: {
    status?: CommitteeReplacementStatus;
    committeeId?: string;
    mode?: CommitteeReplacementMode;
    limit?: number;
    offset?: number;
  } = {},
): Promise<CommitteeReplacementList> {
  return unwrap(
    await api.GET("/api/v1/committee-replacements", {
      params: {
        query: {
          limit: params.limit ?? 100,
          offset: params.offset ?? 0,
          status: params.status,
          committee_id: params.committeeId,
          mode: params.mode,
        },
      },
    }),
  );
}
