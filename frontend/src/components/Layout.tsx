import { Suspense, useEffect, useRef, useState } from "react";
import { useQuery } from "@tanstack/react-query";
import { Outlet, useLocation, useNavigate } from "react-router-dom";

import { isSuperuser, nextStepPath, useAuth } from "../auth/session";
import { useDialogFocus } from "./useDialogFocus";
import { useI18n } from "../i18n";
import {
  activeCommitteeMemberships,
  myCommitteesQueryKey,
} from "../features/committees/active";
import {
  listCommitteeIssues,
  listCommitteeReplacements,
  listMyCommittees,
} from "../features/committees/api";
import { useApproverQueueSummary } from "../features/reviews/queries";
import { useConfidentialityRequests, useTopicRequests } from "../features/tfe/queries";
import type { TranslationKey } from "../i18n/resources";
import { ROUTE_META, canSeeNav, routeLabelKey } from "../app/routeMeta";
import { PageErrorBoundary } from "./PageErrorBoundary";
import { AppTopbar } from "./layout/AppTopbar";
import { AuthenticatedSidebar } from "./layout/AuthenticatedSidebar";
import { PublicShell } from "./layout/PublicShell";
import { SecurityShell } from "./layout/SecurityShell";
import type { LayoutNavModel } from "./layout/layoutTypes";

export function Layout() {
  const { session, logout } = useAuth();
  const { t } = useI18n();
  const navigate = useNavigate();
  const location = useLocation();
  const [signingOut, setSigningOut] = useState(false);
  const [signOutRequested, setSignOutRequested] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [mobileNavOpen, setMobileNavOpen] = useState(false);
  const sidebarRef = useRef<HTMLElement>(null);
  const sidebarCloseRef = useRef<HTMLButtonElement>(null);
  const menuButtonRef = useRef<HTMLButtonElement>(null);
  useDialogFocus({
    active: mobileNavOpen,
    containerRef: sidebarRef,
    onClose: () => setMobileNavOpen(false),
    initialFocusRef: sidebarCloseRef,
    triggerRef: menuButtonRef,
  });

  useEffect(() => {
    setMobileNavOpen(false);
  }, [location.pathname]);

  useEffect(() => {
    if (!signOutRequested || session) {
      return;
    }
    setSignOutRequested(false);
    navigate("/login", { replace: true });
  }, [navigate, session, signOutRequested]);

  async function signOut() {
    setSigningOut(true);
    setSignOutRequested(true);
    setError(null);
    try {
      await logout();
    } catch {
      setSignOutRequested(false);
      setError(t("auth.signOutFailed"));
    } finally {
      setSigningOut(false);
    }
  }

  const superuser = session ? isSuperuser(session.user) : false;
  const topicWorkspace = Boolean(
    session?.user.roles.some(
      (role) => role === "TEACHER" || role === "STUDENT",
    ),
  );
  const teacherWorkspace = Boolean(session?.user.roles.includes("TEACHER"));
  const studentWorkspace = Boolean(session?.user.roles.includes("STUDENT"));
  const dualWorkspace = teacherWorkspace && studentWorkspace;
  const overviewReader = canSeeNav(session, ROUTE_META["/overview"]);
  const committeeDefenceReader = canSeeNav(
    session,
    ROUTE_META["/committee-defence"],
  );
  const approverQueueReader = canSeeNav(session, ROUTE_META["/approver/submissions"]);
  const confidentialityReader = canSeeNav(
    session,
    ROUTE_META["/confidentiality"],
  );
  const schedulingReader = canSeeNav(session, ROUTE_META["/scheduling"]);
  const committeeConsoleReader = canSeeNav(
    session,
    ROUTE_META["/committees"],
  );
  const committeeReviewReader = canSeeNav(
    session,
    ROUTE_META["/committee-review"],
  );
  const replacementQueueReader = canSeeNav(
    session,
    ROUTE_META["/committee-replacements"],
  );
  const registrarReader = canSeeNav(session, ROUTE_META["/registrar"]);
  const foundationReader = canSeeNav(session, ROUTE_META["/admin/people"]);
  const adminReader = canSeeNav(session, ROUTE_META["/admin/outbox"]);
  const evaluationSchemesReader = canSeeNav(
    session,
    ROUTE_META["/admin/evaluation-schemes"],
  );
  const settingsReader = canSeeNav(session, ROUTE_META["/admin/settings"]);
  const requestsLabel = teacherWorkspace
    ? t("nav.requests")
    : t("tfe.student.requestsTitle");
  const topicsLabel = dualWorkspace
    ? t("nav.topicsNeutral")
    : studentWorkspace
      ? t("nav.studentCatalogue")
      : t("nav.topics");
  const stepPath = session ? nextStepPath(session.next_step) : "/";
  const fullSession = Boolean(session && !session.next_step);
  // The slim rail is the student workspace; staff keep the full rail.
  const hasStaffRole =
    session?.user.roles.some((role) => role !== "STUDENT") ?? false;
  const compact = Boolean(session && studentWorkspace && !hasStaffRole);
  const securityGate = Boolean(session && location.pathname === "/mfa/setup");
  // The page title follows the rail label, with the two role-sensitive
  // destinations resolved first.
  const pageLabel: TranslationKey =
    location.pathname === "/topics"
      ? dualWorkspace
        ? "nav.topicsNeutral"
        : studentWorkspace
          ? "nav.studentCatalogue"
          : "nav.topics"
      : location.pathname === "/requests"
        ? teacherWorkspace
          ? "nav.requests"
          : "tfe.student.requestsTitle"
        : location.pathname === "/topics/assigned/requests"
          ? "tfe.requests.historyTitle"
          : location.pathname.startsWith("/theses/")
          ? location.pathname.endsWith("/workspace")
            ? "nav.myThesis"
            : "nav.thesis"
          : location.pathname.startsWith("/approver/submissions/")
            ? "p35.approver.reviewTitle"
            : location.pathname.startsWith("/my-defence/dossier/")
              ? "p35.dossier.title"
              : location.pathname.endsWith("/exceptional-approval")
                ? "p35.exceptional.title"
                : location.pathname.endsWith("/access-log")
                  ? "p35.accessLog.title"
                  : (routeLabelKey(location.pathname) ?? "notFound.title");
  useEffect(() => {
    document.title = `${t(pageLabel)} · ${t("app.name")}`;
  }, [pageLabel, t]);
  const accountLabel = session?.user.display_name ?? "";
  const separateWorkspace = location.pathname.endsWith("/workspace");
  const activeCommitteesQuery = useQuery({
    queryKey: myCommitteesQueryKey(session?.user.id),
    queryFn: () => listMyCommittees(),
    enabled: Boolean(fullSession && teacherWorkspace),
  });
  const activeCommitteeCount = activeCommitteeMemberships(
    activeCommitteesQuery.data?.items ?? [],
  ).length;
  const approverQueueQuery = useApproverQueueSummary({
    enabled: Boolean(fullSession && approverQueueReader),
  });
  const pendingApproverCount = approverQueueQuery.data?.total ?? 0;
  const unresolvedIssuesQuery = useQuery({
    queryKey: ["committee-review", "issues", "unresolved", "count"],
    queryFn: () => listCommitteeIssues({ unresolved: true, limit: 1 }),
    enabled: Boolean(fullSession && committeeReviewReader),
  });
  const pendingReplacementsQuery = useQuery({
    queryKey: ["committee-replacements", "pending", "count"],
    queryFn: () => listCommitteeReplacements({ status: "PENDING", limit: 1 }),
    enabled: Boolean(fullSession && replacementQueueReader),
  });
  const pendingConfidentialityQuery = useConfidentialityRequests("PENDING", {
    enabled: Boolean(fullSession && confidentialityReader),
    limit: 1,
  });
  const unresolvedIssueCount = unresolvedIssuesQuery.data?.total ?? 0;
  const pendingReplacementCount = pendingReplacementsQuery.data?.total ?? 0;
  const pendingConfidentialityCount = pendingConfidentialityQuery.data?.total ?? 0;
  const studentRequestsQuery = useTopicRequests("STUDENT", {
    enabled: Boolean(
      fullSession &&
        studentWorkspace &&
        !teacherWorkspace &&
        !separateWorkspace,
    ),
    active: true,
    limit: 100,
  });
  const teacherRequestsQuery = useTopicRequests("TEACHER", {
    enabled: Boolean(fullSession && teacherWorkspace),
    status: "PENDING",
    topicStatus: "OPEN",
    limit: 1,
  });
  const pendingDecisionCount = teacherRequestsQuery.data?.total ?? 0;
  const studentHasActiveRequest =
    studentRequestsQuery.data?.items.some(
      (request) =>
        request.status === "PENDING" || request.status === "ACCEPTED",
    ) ?? false;
  const studentHasActiveThesis =
    studentRequestsQuery.data?.items.some(
      (request) =>
        (request.status === "PENDING" || request.status === "ACCEPTED") &&
        request.thesis_id !== null,
    ) ?? false;
  const showTopicsNav = teacherWorkspace || !studentHasActiveRequest;
  const myThesisHref = location.pathname.startsWith("/theses/")
    ? location.pathname.endsWith("/workspace")
      ? location.pathname
      : `${location.pathname}/workspace`
    : "/my-thesis";

  const navModel: LayoutNavModel = {
    compact,
    fullSession,
    topicWorkspace,
    studentWorkspace,
    teacherWorkspace,
    approverQueueReader,
    pendingApproverCount,
    activeCommitteeCount,
    pendingDecisionCount,
    unresolvedIssueCount,
    pendingReplacementCount,
    pendingConfidentialityCount,
    studentHasActiveThesis,
    showTopicsNav,
    overviewReader,
    committeeDefenceReader,
    confidentialityReader,
    schedulingReader,
    committeeConsoleReader,
    committeeReviewReader,
    replacementQueueReader,
    registrarReader,
    foundationReader,
    adminReader,
    evaluationSchemesReader,
    settingsReader,
    superuser,
    stepPath,
    myThesisHref,
    topicsLabel,
    requestsLabel,
    hasNextStep: Boolean(session?.next_step),
  };

  const routeContent = (
    <PageErrorBoundary key={location.key}>
      <Suspense
        fallback={
          <p className="loading-line" role="status">
            {t("common.loading")}
          </p>
        }
      >
        <Outlet />
      </Suspense>
    </PageErrorBoundary>
  );

  if (session && securityGate) {
    return (
      <SecurityShell
        error={error}
        accountLabel={accountLabel}
        loginId={session.user.login_id}
        signingOut={signingOut}
        onSignOut={() => void signOut()}
      >
        {routeContent}
      </SecurityShell>
    );
  }

  if (!session) {
    return (
      <PublicShell
        error={error}
        showSignIn={location.pathname !== "/login"}
      >
        {routeContent}
      </PublicShell>
    );
  }

  return (
    <div className={`app-shell${compact ? " is-compact" : ""}`}>
      <a className="skip-link" href="#main-content">
        {t("nav.skip")}
      </a>
      <div
        className={`nav-overlay${mobileNavOpen ? " is-open" : ""}`}
        aria-hidden="true"
        onClick={() => setMobileNavOpen(false)}
      />
      <AuthenticatedSidebar
        model={navModel}
        mobileNavOpen={mobileNavOpen}
        sidebarRef={sidebarRef}
        sidebarCloseRef={sidebarCloseRef}
        accountLabel={accountLabel}
        loginId={session.user.login_id}
        signingOut={signingOut}
        onClose={() => setMobileNavOpen(false)}
        onSignOut={() => void signOut()}
      />

      <div className="app-main">
        <AppTopbar
          mobileNavOpen={mobileNavOpen}
          menuButtonRef={menuButtonRef}
          onToggleMenu={() => setMobileNavOpen((current) => !current)}
          pageLabel={pageLabel}
          accountLabel={accountLabel}
          email={session.user.email}
          mfaTitle={location.pathname === "/mfa"}
        />
        {error ? (
          <p className="header-error" role="alert">
            {error}
          </p>
        ) : null}
        <main id="main-content" className="main-content">
          {routeContent}
        </main>
        <footer className="site-footer">
          <p>{t("app.footerPhase")}</p>
        </footer>
      </div>
    </div>
  );
}
