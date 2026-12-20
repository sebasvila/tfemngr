import { useQueryClient } from "@tanstack/react-query";
import { NavLink } from "react-router-dom";

import { prefetchCommitteesPage, prefetchSchedulingPage } from "../../app/lazyPages";
import { prefetchCommitteeConsole } from "../../features/committees/api";
import { prefetchSchedulingConsole } from "../../features/scheduling/api";
import { useI18n } from "../../i18n";
import { CompactNavIcon } from "./CompactNavIcon";
import type { LayoutNavModel } from "./layoutTypes";

const navLink = ({ isActive }: { isActive: boolean }) =>
  `nav-link${isActive ? " is-active" : ""}`;

export function PrimaryNavigation({ model }: { model: LayoutNavModel }) {
  const { t } = useI18n();
  const queryClient = useQueryClient();
  const {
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
    hasNextStep,
  } = model;

  return (
    <nav
      id="app-sidebar-nav"
      className={`app-nav${compact ? " compact" : ""}`}
      aria-label={t("nav.primary")}
    >
      {!compact ? <p className="nav-group-label">{t("nav.workspace")}</p> : null}
      <NavLink
        to="/"
        end
        className={navLink}
        title={compact ? t("nav.home") : undefined}
      >
        {compact ? <CompactNavIcon name="home" /> : null}
        <span>{t("nav.home")}</span>
      </NavLink>

      {fullSession && topicWorkspace ? (
        <>
          {!compact ? (
            <p className="nav-group-label">{t("nav.tfeGroup")}</p>
          ) : null}
          {studentWorkspace && studentHasActiveThesis ? (
            <NavLink
              to={myThesisHref}
              className={navLink}
              title={compact ? t("nav.myThesis") : undefined}
            >
              {compact ? <CompactNavIcon name="thesis" /> : null}
              <span>{t("nav.myThesis")}</span>
            </NavLink>
          ) : null}
          {showTopicsNav ? (
            <NavLink
              to="/topics"
              className={navLink}
              title={compact ? topicsLabel : undefined}
            >
              {compact ? <CompactNavIcon name="topics" /> : null}
              <span>{topicsLabel}</span>
            </NavLink>
          ) : null}
          <NavLink
            to="/requests"
            className={navLink}
            title={compact ? requestsLabel : undefined}
          >
            {compact ? <CompactNavIcon name="requests" /> : null}
            <span>{requestsLabel}</span>
            {pendingDecisionCount > 0 ? (
              <span className="nav-count">{pendingDecisionCount}</span>
            ) : null}
          </NavLink>
          {teacherWorkspace ? (
            <NavLink
              to="/theses-in-progress"
              className={navLink}
              title={compact ? t("nav.myTheses") : undefined}
            >
              {compact ? <CompactNavIcon name="topics" /> : null}
              <span>{t("nav.myTheses")}</span>
            </NavLink>
          ) : null}
          {teacherWorkspace ? (
            <NavLink
              to="/my-defence"
              className={navLink}
              title={compact ? t("nav.committeeService") : undefined}
            >
              {compact ? <CompactNavIcon name="thesis" /> : null}
              <span>{t("nav.committeeService")}</span>
              {activeCommitteeCount > 0 ? (
                <span className="nav-count">{activeCommitteeCount}</span>
              ) : null}
            </NavLink>
          ) : null}
          {approverQueueReader ? (
            <NavLink
              to="/approver/submissions"
              className={navLink}
              title={compact ? t("nav.approverQueue") : undefined}
            >
              {compact ? <CompactNavIcon name="topics" /> : null}
              <span>{t("nav.approverQueue")}</span>
              {pendingApproverCount > 0 ? (
                <span className="nav-count">{pendingApproverCount}</span>
              ) : null}
            </NavLink>
          ) : null}
        </>
      ) : null}

      {fullSession &&
      (overviewReader ||
        committeeDefenceReader ||
        confidentialityReader ||
        schedulingReader ||
        committeeConsoleReader ||
        committeeReviewReader ||
        replacementQueueReader) ? (
        <>
          {!compact ? (
            <p className="nav-group-label">{t("nav.oversightGroup")}</p>
          ) : null}
          {overviewReader ? (
            <NavLink
              to="/overview"
              className={navLink}
              title={compact ? t("nav.tfeOverview") : undefined}
            >
              {compact ? <CompactNavIcon name="topics" /> : null}
              <span>{t("nav.tfeOverview")}</span>
            </NavLink>
          ) : null}
          {committeeDefenceReader ? (
            <NavLink
              to="/committee-defence"
              className={navLink}
              title={compact ? t("nav.committeeDefenceOverview") : undefined}
            >
              {compact ? <CompactNavIcon name="topics" /> : null}
              <span>{t("nav.committeeDefenceOverview")}</span>
            </NavLink>
          ) : null}
          {confidentialityReader ? (
            <NavLink
              to="/confidentiality"
              className={navLink}
              title={compact ? t("nav.confidentiality") : undefined}
            >
              {compact ? <CompactNavIcon name="topics" /> : null}
              <span>{t("nav.confidentiality")}</span>
              {pendingConfidentialityCount > 0 ? (
                <span className="nav-count">{pendingConfidentialityCount}</span>
              ) : null}
            </NavLink>
          ) : null}
          {schedulingReader ? (
            <NavLink
              to="/scheduling"
              className={navLink}
              title={compact ? t("nav.scheduling") : undefined}
              onMouseEnter={() => {
                prefetchSchedulingPage();
                void prefetchSchedulingConsole(queryClient);
              }}
              onFocus={() => {
                prefetchSchedulingPage();
                void prefetchSchedulingConsole(queryClient);
              }}
            >
              {compact ? <CompactNavIcon name="topics" /> : null}
              <span>{t("nav.scheduling")}</span>
            </NavLink>
          ) : null}
          {committeeConsoleReader ? (
            <NavLink
              to="/committees"
              className={navLink}
              title={compact ? t("nav.committeeManagement") : undefined}
              onMouseEnter={() => {
                prefetchCommitteesPage();
                void prefetchCommitteeConsole(queryClient);
              }}
              onFocus={() => {
                prefetchCommitteesPage();
                void prefetchCommitteeConsole(queryClient);
              }}
            >
              {compact ? <CompactNavIcon name="topics" /> : null}
              <span>{t("nav.committeeManagement")}</span>
            </NavLink>
          ) : null}
          {committeeReviewReader ? (
            <NavLink
              to="/committee-review"
              className={navLink}
              title={compact ? t("nav.committeeReview") : undefined}
            >
              {compact ? <CompactNavIcon name="topics" /> : null}
              <span>{t("nav.committeeReview")}</span>
              {unresolvedIssueCount > 0 ? (
                <span className="nav-count">{unresolvedIssueCount}</span>
              ) : null}
            </NavLink>
          ) : null}
          {replacementQueueReader ? (
            <NavLink
              to="/committee-replacements"
              className={navLink}
              title={compact ? t("nav.committeeReplacements") : undefined}
            >
              {compact ? <CompactNavIcon name="topics" /> : null}
              <span>{t("nav.committeeReplacements")}</span>
              {pendingReplacementCount > 0 ? (
                <span className="nav-count">{pendingReplacementCount}</span>
              ) : null}
            </NavLink>
          ) : null}
        </>
      ) : null}

      {fullSession && registrarReader ? (
        <NavLink
          to="/registrar"
          className={navLink}
          title={compact ? t("nav.registrar") : undefined}
        >
          {compact ? <CompactNavIcon name="registrar" /> : null}
          <span>{t("nav.registrar")}</span>
        </NavLink>
      ) : null}

      {hasNextStep ? (
        <NavLink to={stepPath} className={navLink}>
          {compact ? <CompactNavIcon name="home" /> : null}
          <span>{t("nav.securitySetup")}</span>
        </NavLink>
      ) : null}

      {fullSession && foundationReader ? (
        <>
          {!compact ? (
            <p className="nav-group-label">{t("nav.adminSections")}</p>
          ) : null}
          <NavLink to="/admin/people" className={navLink}>
            <span>{t("nav.directory")}</span>
          </NavLink>
          <NavLink to="/admin/reference" className={navLink}>
            <span>{t("nav.reference")}</span>
          </NavLink>
        </>
      ) : null}

      {fullSession && adminReader ? (
        <>
          <NavLink to="/admin/outbox" className={navLink}>
            <span>{t("nav.outbox")}</span>
          </NavLink>
        </>
      ) : null}

      {fullSession && evaluationSchemesReader ? (
        <>
          <NavLink to="/admin/evaluation-schemes" className={navLink}>
            <span>{t("nav.evaluationSchemes")}</span>
          </NavLink>
        </>
      ) : null}

      {fullSession && settingsReader ? (
        <>
          <NavLink to="/admin/people-policy" className={navLink}>
            <span>{t("nav.peoplePolicy")}</span>
          </NavLink>
          <NavLink to="/admin/slots" className={navLink}>
            <span>{t("nav.slots")}</span>
          </NavLink>
          <NavLink
            to="/admin/settings"
            className={navLink}
            title={compact ? t("nav.settings") : undefined}
          >
            {compact ? <CompactNavIcon name="settings" /> : null}
            <span>{t("nav.settings")}</span>
          </NavLink>
        </>
      ) : null}

      {superuser ? (
        <a className="nav-link nav-api-link" href="/api/docs">
          <span>{t("nav.api")}</span>
        </a>
      ) : null}
    </nav>
  );
}
