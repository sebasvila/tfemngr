import { createBrowserRouter, type RouteObject } from "react-router-dom";

import {
  RequireAdmin,
  RequireCompleteSession,
  RequireFoundationReader,
  RequireSession,
} from "../components/RequireAuth";
import { Layout } from "../components/Layout";
import { AccountMfaPage } from "../pages/AccountMfaPage";
import { AccountPasswordPage } from "../pages/AccountPasswordPage";
import { AdminUsersPage } from "../pages/AdminUsersPage";
import { PeoplePage } from "../pages/foundation/PeoplePage";
import { ReferenceDataPage } from "../pages/foundation/ReferenceDataPage";
import { HomePage } from "../pages/HomePage";
import { LoginPage } from "../pages/LoginPage";
import { MfaVerifyPage } from "../pages/MfaVerifyPage";
import { NotFoundPage } from "../pages/NotFoundPage";
import { OutboxPage } from "../pages/OutboxPage";
import { RouteErrorPage } from "../pages/RouteErrorPage";
import { TokenPasswordPage } from "../pages/TokenPasswordPage";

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
      {
        path: "mfa",
        element: (
          <RequireSession>
            <MfaVerifyPage />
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
            <AccountMfaPage />
          </RequireSession>
        ),
      },
      {
        path: "admin/users",
        element: (
          <RequireSession>
            <RequireCompleteSession>
              <RequireAdmin>
                <AdminUsersPage />
              </RequireAdmin>
            </RequireCompleteSession>
          </RequireSession>
        ),
      },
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
                <PeoplePage />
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
