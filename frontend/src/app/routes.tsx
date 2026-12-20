import type { ReactNode } from "react";
import { createBrowserRouter, Navigate, type RouteObject } from "react-router-dom";

import {
  RequireCompleteSession,
  RequireRoles,
  RequireSession,
} from "../components/RequireAuth";
import { Layout } from "../components/Layout";
import { HomePage } from "../pages/HomePage";
import { LoginPage } from "../pages/LoginPage";
import { NotFoundPage } from "../pages/NotFoundPage";
import { RouteErrorPage } from "../pages/RouteErrorPage";
import {
  AccessLogPage,
  AccountPage,
  AccountPasswordPage,
  ApproverReviewPage,
  ApproverSubmissionsPage,
  CommitteeDossierPage,
  ConfidentialityPage,
  ExceptionalApprovalPage,
  DirectoryPage,
  EvaluationSchemesPage,
  ForgotPasswordPage,
  MfaSetupPage,
  MfaVerifyPage,
  MyThesisRedirect,
  MyThesisWorkspacePage,
  OutboxPage,
  OverviewPage,
  PeoplePolicyPage,
  ReferenceDataPage,
  RegistrarPage,
  RegistrarImportsPage,
  CommitteesPage,
  CommitteeDefenceOverviewPage,
  RequestsPage,
  SettingsPage,
  SlotsPage,
  SystemPage,
  ThesisPage,
  ThesesInProgressPage,
  TokenPasswordPage,
  TopicsPage,
  SchedulingPage,
  MyDefencePage,
  CommitteeReviewPage,
  CommitteeReplacementsPage,
} from "./lazyPages";
import { ROUTE_META } from "./routeMeta";

function protectedPage(path: string, element: ReactNode): ReactNode {
  const access = ROUTE_META[path].access;
  if (access === "public") return element;
  let node = element;
  if (Array.isArray(access)) {
    node = <RequireRoles roles={[...access]}>{node}</RequireRoles>;
  }
  if (access === "complete" || Array.isArray(access)) {
    node = <RequireCompleteSession>{node}</RequireCompleteSession>;
  }
  return <RequireSession>{node}</RequireSession>;
}

export const routes: RouteObject[] = [
  {
    path: "/",
    element: <Layout />,
    errorElement: <RouteErrorPage />,
    children: [
      { index: true, element: <HomePage /> },
      { path: "login", element: <LoginPage /> },
      { path: "activate", element: <TokenPasswordPage mode="activate" /> },
      { path: "reset-password", element: <TokenPasswordPage mode="reset" /> },
      { path: "forgot-password", element: <ForgotPasswordPage /> },
      { path: "mfa", element: protectedPage("/mfa", <MfaVerifyPage />) },
      { path: "mfa/setup", element: protectedPage("/mfa/setup", <MfaSetupPage />) },
      { path: "account", element: protectedPage("/account", <AccountPage />) },
      {
        path: "account/password",
        element: protectedPage("/account/password", <AccountPasswordPage />),
      },
      {
        path: "account/mfa",
        element: protectedPage(
          "/account/mfa",
          <Navigate to="/account" replace />,
        ),
      },
      { path: "topics", element: protectedPage("/topics", <TopicsPage />) },
      {
        path: "topics/assigned/requests",
        element: protectedPage("/topics/assigned/requests", <RequestsPage />),
      },
      { path: "requests", element: protectedPage("/requests", <RequestsPage />) },
      {
        path: "theses-in-progress",
        element: protectedPage("/theses-in-progress", <ThesesInProgressPage />),
      },
      { path: "overview", element: protectedPage("/overview", <OverviewPage />) },
      {
        path: "committee-defence",
        element: protectedPage(
          "/committee-defence",
          <CommitteeDefenceOverviewPage />,
        ),
      },
      {
        path: "theses/:thesisId/workspace",
        element: protectedPage(
          "/theses/:thesisId/workspace",
          <MyThesisWorkspacePage />,
        ),
      },
      {
        path: "my-thesis",
        element: protectedPage("/my-thesis", <MyThesisRedirect />),
      },
      {
        path: "theses/:thesisId",
        element: protectedPage("/theses/:thesisId", <ThesisPage />),
      },
      {
        path: "confidentiality",
        element: protectedPage("/confidentiality", <ConfidentialityPage />),
      },
      { path: "registrar", element: protectedPage("/registrar", <RegistrarPage />) },
      {
        path: "registrar/imports",
        element: protectedPage("/registrar/imports", <RegistrarImportsPage />),
      },
      {
        path: "admin/settings",
        element: protectedPage("/admin/settings", <SettingsPage />),
      },
      {
        path: "admin/system",
        element: protectedPage("/admin/system", <SystemPage />),
      },
      {
        path: "admin/users",
        element: <Navigate to="/admin/people" replace />,
      },
      {
        path: "admin/reference",
        element: protectedPage("/admin/reference", <ReferenceDataPage />),
      },
      {
        path: "admin/people-policy",
        element: protectedPage("/admin/people-policy", <PeoplePolicyPage />),
      },
      {
        path: "admin/slots",
        element: protectedPage("/admin/slots", <SlotsPage />),
      },
      {
        path: "admin/people",
        element: protectedPage("/admin/people", <DirectoryPage />),
      },
      {
        path: "admin/outbox",
        element: protectedPage("/admin/outbox", <OutboxPage />),
      },
      {
        path: "admin/evaluation-schemes",
        element: protectedPage(
          "/admin/evaluation-schemes",
          <EvaluationSchemesPage />,
        ),
      },
      {
        path: "my-defence",
        element: protectedPage("/my-defence", <MyDefencePage />),
      },
      {
        path: "my-defence/dossier/:attemptId",
        element: protectedPage(
          "/my-defence/dossier/:attemptId",
          <CommitteeDossierPage />,
        ),
      },
      {
        path: "approver/submissions",
        element: protectedPage(
          "/approver/submissions",
          <ApproverSubmissionsPage />,
        ),
      },
      {
        path: "approver/submissions/:versionId",
        element: protectedPage(
          "/approver/submissions/:versionId",
          <ApproverReviewPage />,
        ),
      },
      {
        path: "submission-versions/:versionId/exceptional-approval",
        element: protectedPage(
          "/submission-versions/:versionId/exceptional-approval",
          <ExceptionalApprovalPage />,
        ),
      },
      {
        path: "submission-versions/:versionId/access-log",
        element: protectedPage(
          "/submission-versions/:versionId/access-log",
          <AccessLogPage />,
        ),
      },
      {
        path: "scheduling",
        element: protectedPage("/scheduling", <SchedulingPage />),
      },
      {
        path: "committees",
        element: protectedPage("/committees", <CommitteesPage />),
      },
      {
        path: "committee-review",
        element: protectedPage("/committee-review", <CommitteeReviewPage />),
      },
      {
        path: "committee-replacements",
        element: protectedPage(
          "/committee-replacements",
          <CommitteeReplacementsPage />,
        ),
      },
      { path: "*", element: <NotFoundPage /> },
    ],
  },
];

export function createAppRouter() {
  return createBrowserRouter(routes);
}
