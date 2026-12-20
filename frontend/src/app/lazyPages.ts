import { lazy } from "react";

export const AccountPage = lazy(() =>
  import("../pages/AccountPage").then((module) => ({ default: module.AccountPage })),
);
export const AccountPasswordPage = lazy(() =>
  import("../pages/AccountPasswordPage").then((module) => ({ default: module.AccountPasswordPage })),
);
export const DirectoryPage = lazy(() =>
  import("../pages/DirectoryPage").then((module) => ({ default: module.DirectoryPage })),
);
export const EvaluationSchemesPage = lazy(() =>
  import("../pages/EvaluationSchemesPage").then((module) => ({
    default: module.EvaluationSchemesPage,
  })),
);
export const ForgotPasswordPage = lazy(() =>
  import("../pages/ForgotPasswordPage").then((module) => ({ default: module.ForgotPasswordPage })),
);
export const PeoplePolicyPage = lazy(() =>
  import("../pages/PeoplePolicyPage").then((module) => ({ default: module.PeoplePolicyPage })),
);
export const ReferenceDataPage = lazy(() =>
  import("../pages/foundation/ReferenceDataPage").then((module) => ({ default: module.ReferenceDataPage })),
);
export const MfaSetupPage = lazy(() =>
  import("../pages/MfaSetupPage").then((module) => ({ default: module.MfaSetupPage })),
);
export const MfaVerifyPage = lazy(() =>
  import("../pages/MfaVerifyPage").then((module) => ({ default: module.MfaVerifyPage })),
);
export const OutboxPage = lazy(() =>
  import("../pages/OutboxPage").then((module) => ({ default: module.OutboxPage })),
);
export const TokenPasswordPage = lazy(() =>
  import("../pages/TokenPasswordPage").then((module) => ({ default: module.TokenPasswordPage })),
);
export const CommitteeDefenceOverviewPage = lazy(() =>
  import("../pages/tfe/CommitteeDefenceOverviewPage").then((module) => ({
    default: module.CommitteeDefenceOverviewPage,
  })),
);
export const ConfidentialityPage = lazy(() =>
  import("../pages/tfe/ConfidentialityPage").then((module) => ({ default: module.ConfidentialityPage })),
);
export const MyThesisRedirect = lazy(() =>
  import("../pages/tfe/MyThesisPage").then((module) => ({ default: module.MyThesisRedirect })),
);
export const MyThesisWorkspacePage = lazy(() =>
  import("../pages/tfe/MyThesisWorkspacePage").then((module) => ({ default: module.MyThesisWorkspacePage })),
);
export const OverviewPage = lazy(() =>
  import("../pages/tfe/OverviewPage").then((module) => ({ default: module.OverviewPage })),
);
export const RegistrarPage = lazy(() =>
  import("../pages/tfe/RegistrarPage").then((module) => ({ default: module.RegistrarPage })),
);
const loadCommitteesPage = () => import("../pages/tfe/CommitteesPage");
export const CommitteesPage = lazy(() =>
  loadCommitteesPage().then((module) => ({
    default: module.CommitteesPage,
  })),
);
export function prefetchCommitteesPage(): void {
  void loadCommitteesPage();
}
export const RegistrarImportsPage = lazy(() =>
  import("../pages/tfe/RegistrarImportsPage").then((module) => ({
    default: module.RegistrarImportsPage,
  })),
);
export const RequestsPage = lazy(() =>
  import("../pages/tfe/RequestsPage").then((module) => ({ default: module.RequestsPage })),
);
export const SettingsPage = lazy(() =>
  import("../pages/tfe/SettingsPage").then((module) => ({ default: module.SettingsPage })),
);
export const SlotsPage = lazy(() =>
  import("../pages/SlotsPage").then((module) => ({ default: module.SlotsPage })),
);
export const SystemPage = lazy(() =>
  import("../pages/SystemPage").then((module) => ({ default: module.SystemPage })),
);
export const ThesisPage = lazy(() =>
  import("../pages/tfe/ThesisPage").then((module) => ({ default: module.ThesisPage })),
);
export const ThesesInProgressPage = lazy(() =>
  import("../pages/tfe/ThesesInProgressPage").then((module) => ({ default: module.ThesesInProgressPage })),
);
export const TopicsPage = lazy(() =>
  import("../pages/tfe/TopicsPage").then((module) => ({ default: module.TopicsPage })),
);

const loadSchedulingPage = () => import("../pages/SchedulingPage");
export const SchedulingPage = lazy(() =>
  loadSchedulingPage().then((module) => ({ default: module.SchedulingPage })),
);
export function prefetchSchedulingPage(): void {
  void loadSchedulingPage();
}
export const MyDefencePage = lazy(() =>
  import("../pages/MyDefencePage").then((module) => ({ default: module.MyDefencePage })),
);
export const CommitteeReviewPage = lazy(() =>
  import("../pages/CommitteeReviewPage").then((module) => ({ default: module.CommitteeReviewPage })),
);
export const CommitteeReplacementsPage = lazy(() =>
  import("../pages/CommitteeReplacementsPage").then((module) => ({
    default: module.CommitteeReplacementsPage,
  })),
);
export const ApproverSubmissionsPage = lazy(() =>
  import("../pages/approver/ApproverSubmissionsPage").then((module) => ({
    default: module.ApproverSubmissionsPage,
  })),
);
export const ApproverReviewPage = lazy(() =>
  import("../pages/approver/ApproverReviewPage").then((module) => ({
    default: module.ApproverReviewPage,
  })),
);
export const ExceptionalApprovalPage = lazy(() =>
  import("../pages/approver/ExceptionalApprovalPage").then((module) => ({
    default: module.ExceptionalApprovalPage,
  })),
);
export const CommitteeDossierPage = lazy(() =>
  import("../pages/CommitteeDossierPage").then((module) => ({
    default: module.CommitteeDossierPage,
  })),
);
export const AccessLogPage = lazy(() =>
  import("../pages/AccessLogPage").then((module) => ({
    default: module.AccessLogPage,
  })),
);
