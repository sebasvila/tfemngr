import { createBrowserRouter, Navigate, type RouteObject } from "react-router-dom";

import {
  RequireAdmin,
  RequireCompleteSession,
  RequireFoundationReader,
  RequireRoles,
  RequireSession,
} from "../components/RequireAuth";
import { Layout } from "../components/Layout";
import { HomePage } from "../pages/HomePage";
import { LoginPage } from "../pages/LoginPage";
import { NotFoundPage } from "../pages/NotFoundPage";
import { RouteErrorPage } from "../pages/RouteErrorPage";
import {
  AccountPage,
  AccountPasswordPage,
  ConfidentialityPage,
  DirectoryPage,
  ForgotPasswordPage,
  MfaSetupPage,
  MfaVerifyPage,
  MyThesisRedirect,
  MyThesisWorkspacePage,
  OutboxPage,
  OverviewPage,
  ReferenceDataPage,
  RegistrarPage,
  RequestsPage,
  SettingsPage,
  SystemPage,
  ThesisPage,
  ThesesInProgressPage,
  TokenPasswordPage,
  TopicsPage,
} from "./lazyPages";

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
        path: "account",
        element: (
          <RequireSession>
            <RequireCompleteSession>
              <AccountPage />
            </RequireCompleteSession>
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
              <Navigate to="/account" replace />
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
