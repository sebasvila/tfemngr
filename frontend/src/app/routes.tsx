import { createBrowserRouter, Navigate, type RouteObject } from "react-router-dom";

import {
  RequireAdmin,
  RequireCompleteSession,
  RequireFoundationReader,
  RequireRoles,
  RequireSession,
} from "../components/RequireAuth";
import { Layout } from "../components/Layout";
import { AccountMfaPage } from "../pages/AccountMfaPage";
import { AccountPasswordPage } from "../pages/AccountPasswordPage";
import { DirectoryPage } from "../pages/DirectoryPage";
import { ForgotPasswordPage } from "../pages/ForgotPasswordPage";
import { ReferenceDataPage } from "../pages/foundation/ReferenceDataPage";
import { HomePage } from "../pages/HomePage";
import { LoginPage } from "../pages/LoginPage";
import { MfaSetupPage } from "../pages/MfaSetupPage";
import { MfaVerifyPage } from "../pages/MfaVerifyPage";
import { NotFoundPage } from "../pages/NotFoundPage";
import { OutboxPage } from "../pages/OutboxPage";
import { RouteErrorPage } from "../pages/RouteErrorPage";
import { TokenPasswordPage } from "../pages/TokenPasswordPage";
import { ConfidentialityPage } from "../pages/tfe/ConfidentialityPage";
import { MyThesisRedirect } from "../pages/tfe/MyThesisPage";
import { MyThesisWorkspacePage } from "../pages/tfe/MyThesisWorkspacePage";
import { OverviewPage } from "../pages/tfe/OverviewPage";
import { RegistrarPage } from "../pages/tfe/RegistrarPage";
import { RequestsPage } from "../pages/tfe/RequestsPage";
import { SettingsPage } from "../pages/tfe/SettingsPage";
import { SystemPage } from "../pages/SystemPage";
import { ThesisPage } from "../pages/tfe/ThesisPage";
import { ThesesInProgressPage } from "../pages/tfe/ThesesInProgressPage";
import { TopicsPage } from "../pages/tfe/TopicsPage";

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
      {
        path: "mfa",
        element: (
          <RequireSession>
            <MfaVerifyPage />
          </RequireSession>
        ),
      },
      {
        path: "mfa/setup",
        element: (
          <RequireSession>
            <MfaSetupPage />
          </RequireSession>
        ),
      },
      {
        path: "account/password",
        element: (
          <RequireSession>
            <AccountPasswordPage />
          </RequireSession>
        ),
      },
      {
        path: "account/mfa",
        element: (
          <RequireSession>
            <RequireCompleteSession>
              <AccountMfaPage />
            </RequireCompleteSession>
          </RequireSession>
        ),
      },
      {
        path: "topics",
        element: (
          <RequireSession>
            <RequireCompleteSession>
              <RequireRoles roles={["TEACHER", "STUDENT"]}>
                <TopicsPage />
              </RequireRoles>
            </RequireCompleteSession>
          </RequireSession>
        ),
      },
      {
        path: "requests",
        element: (
          <RequireSession>
            <RequireCompleteSession>
              <RequireRoles roles={["TEACHER", "STUDENT"]}>
                <RequestsPage />
              </RequireRoles>
            </RequireCompleteSession>
          </RequireSession>
        ),
      },
      {
        path: "theses-in-progress",
        element: (
          <RequireSession>
            <RequireCompleteSession>
              <RequireRoles roles={["TEACHER"]}>
                <ThesesInProgressPage />
              </RequireRoles>
            </RequireCompleteSession>
          </RequireSession>
        ),
      },
      {
        path: "overview",
        element: (
          <RequireSession>
            <RequireCompleteSession>
              <RequireRoles
                roles={["TEACHER", "VICEDEAN", "CLERK_ADMIN", "CLERK_PLAIN", "SUPERUSER"]}
              >
                <OverviewPage />
              </RequireRoles>
            </RequireCompleteSession>
          </RequireSession>
        ),
      },
      {
        path: "theses/:thesisId/workspace",
        element: (
          <RequireSession>
            <RequireCompleteSession>
              <RequireRoles roles={["STUDENT"]}>
                <MyThesisWorkspacePage />
              </RequireRoles>
            </RequireCompleteSession>
          </RequireSession>
        ),
      },
      {
        path: "my-thesis",
        element: (
          <RequireSession>
            <RequireCompleteSession>
              <RequireRoles roles={["STUDENT"]}>
                <MyThesisRedirect />
              </RequireRoles>
            </RequireCompleteSession>
          </RequireSession>
        ),
      },
      {
        path: "theses/:thesisId",
        element: (
          <RequireSession>
            <RequireCompleteSession>
              <RequireRoles roles={["TEACHER", "STUDENT"]}>
                <ThesisPage />
              </RequireRoles>
            </RequireCompleteSession>
          </RequireSession>
        ),
      },
      {
        path: "confidentiality",
        element: (
          <RequireSession>
            <RequireCompleteSession>
              <RequireRoles roles={["VICEDEAN", "SUPERUSER"]}>
                <ConfidentialityPage />
              </RequireRoles>
            </RequireCompleteSession>
          </RequireSession>
        ),
      },
      {
        path: "registrar",
        element: (
          <RequireSession>
            <RequireCompleteSession>
              <RequireRoles roles={["CLERK_ADMIN", "CLERK_PLAIN", "SUPERUSER"]}>
                <RegistrarPage />
              </RequireRoles>
            </RequireCompleteSession>
          </RequireSession>
        ),
      },
      {
        path: "admin/settings",
        element: (
          <RequireSession>
            <RequireCompleteSession>
              <RequireRoles roles={["SUPERUSER", "CLERK_ADMIN"]}>
                <SettingsPage />
              </RequireRoles>
            </RequireCompleteSession>
          </RequireSession>
        ),
      },
      {
        path: "admin/system",
        element: (
          <RequireSession>
            <RequireCompleteSession>
              <RequireRoles roles={["SUPERUSER"]}>
                <SystemPage />
              </RequireRoles>
            </RequireCompleteSession>
          </RequireSession>
        ),
      },
      { path: "admin/users", element: <Navigate to="/admin/people" replace /> },
      {
        path: "admin/reference",
        element: (
          <RequireSession>
            <RequireCompleteSession>
              <RequireFoundationReader>
                <ReferenceDataPage />
              </RequireFoundationReader>
            </RequireCompleteSession>
          </RequireSession>
        ),
      },
      {
        path: "admin/people",
        element: (
          <RequireSession>
            <RequireCompleteSession>
              <RequireFoundationReader>
                <DirectoryPage />
              </RequireFoundationReader>
            </RequireCompleteSession>
          </RequireSession>
        ),
      },
      {
        path: "admin/outbox",
        element: (
          <RequireSession>
            <RequireCompleteSession>
              <RequireAdmin>
                <OutboxPage />
              </RequireAdmin>
            </RequireCompleteSession>
          </RequireSession>
        ),
      },
      { path: "*", element: <NotFoundPage /> },
    ],
  },
];

export function createAppRouter() {
  return createBrowserRouter(routes);
}
