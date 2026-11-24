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
type MyCommitteeList = components["schemas"]["MyCommitteeList"];
type CommitteeIssueStatus = components["schemas"]["CommitteeIssueStatus"];
type CommitteeReplacementStatus =
  components["schemas"]["CommitteeReplacementStatus"];
type CommitteeReplacementMode =
  components["schemas"]["CommitteeReplacementMode"];

export async function listMyCommittees(): Promise<MyCommitteeList> {
  return unwrap(
    await api.GET("/api/v1/me/committees", {
      params: { query: { limit: 100, offset: 0 } },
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
