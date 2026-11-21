import { api } from "../../api/client";
import { unwrap } from "../../api/request";
import type { components } from "../../api/schema";

type CommitteeIssueCreate = components["schemas"]["CommitteeIssueCreate"];
type CommitteeIssueRead = components["schemas"]["CommitteeIssueRead"];
type CommitteeReplacementCreate =
  components["schemas"]["CommitteeReplacementCreate"];
type CommitteeReplacementApprove =
  components["schemas"]["CommitteeReplacementApprove"];
type CommitteeReplacementRead =
  components["schemas"]["CommitteeReplacementRead"];
type CommitteeIssueList = components["schemas"]["CommitteeIssueList"];
type CommitteeReplacementList =
  components["schemas"]["CommitteeReplacementList"];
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

export async function approveCommitteeReplacement(
  replacementId: string,
  body: CommitteeReplacementApprove,
): Promise<CommitteeReplacementRead> {
  return unwrap(
    await api.POST("/api/v1/committee-replacements/{replacement_id}/approve", {
      params: { path: { replacement_id: replacementId } },
      body,
    }),
  );
}

export async function listCommitteeIssues(
  params: { status?: CommitteeIssueStatus; committeeId?: string } = {},
): Promise<CommitteeIssueList> {
  return unwrap(
    await api.GET("/api/v1/committee-issues", {
      params: {
        query: {
          limit: 100,
          offset: 0,
          status: params.status,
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
  } = {},
): Promise<CommitteeReplacementList> {
  return unwrap(
    await api.GET("/api/v1/committee-replacements", {
      params: {
        query: {
          limit: 100,
          offset: 0,
          status: params.status,
          committee_id: params.committeeId,
          mode: params.mode,
        },
      },
    }),
  );
}
