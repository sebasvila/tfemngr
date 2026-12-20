import { Link } from "react-router-dom";

import { useI18n } from "../../i18n";
import { HOME_SCOPE_KEYS } from "../../i18n/labels";
import type { TranslationKey } from "../../i18n/resources";
import type { HomeStateCard, HomeTask } from "./homeView";

function StateIcon({ kind }: { kind: HomeStateCard["icon"] }) {
  if (kind === "check") {
    return (
      <svg viewBox="0 0 24 24" aria-hidden="true">
        <path d="m5 12 4 4L19 6" />
      </svg>
    );
  }
  if (kind === "clock") {
    return (
      <svg viewBox="0 0 24 24" aria-hidden="true">
        <circle cx="12" cy="12" r="8" />
        <path d="M12 7v5l3 2" />
      </svg>
    );
  }
  return (
    <svg viewBox="0 0 24 24" aria-hidden="true">
      <path d="M5 4h11a3 3 0 0 1 3 3v13H8a3 3 0 0 1-3-3z" />
      <path d="M8 4v16" />
    </svg>
  );
}

export function TaskCard({
  task,
  primary,
  showScope,
}: {
  task: HomeTask;
  primary: boolean;
  showScope: boolean;
}) {
  const { t } = useI18n();
  const kindKey: TranslationKey =
    task.actionKey === "home.action.reviewSubmission"
      ? "home.kind.submissionReview"
      : task.actionKey === "home.action.reviewRequest"
        ? "home.kind.request"
        : task.actionKey === "home.action.reviewConfidentiality"
          ? "home.kind.confidentiality"
          : task.actionKey === "home.action.recordOutcome"
            ? "home.kind.registrar"
            : "home.kind.agreement";
  return (
    <article
      className={`home-task-card${primary ? " home-task-card-primary" : ""}`}
    >
      <div className="home-task-main">
        <div className="home-task-kicker">
          <span>{t(kindKey)}</span>
          {showScope ? (
            <span className="home-scope-chip">
              {t(HOME_SCOPE_KEYS[task.scope])}
            </span>
          ) : null}
        </div>
        <h3>{task.title}</h3>
        <p>{task.meta}</p>
      </div>
      <div className="home-task-side">
        <span className="status-badge status-badge-pending">
          {t(task.statusKey)}
        </span>
        <Link
          className={`button button-small${primary ? "" : " button-secondary"}`}
          to={task.href}
        >
          {t(task.actionKey)}
        </Link>
      </div>
    </article>
  );
}

export function StateCard({ card }: { card: HomeStateCard }) {
  const { t } = useI18n();
  return (
    <section className={`panel home-state-card home-state-card-${card.tone}`}>
      <div className="home-state-icon">
        <StateIcon kind={card.icon} />
      </div>
      <div className="home-state-copy">
        <h2>{t(card.titleKey)}</h2>
        <p>{t(card.bodyKey, card.bodyVars)}</p>
      </div>
      {card.actionKey && card.actionHref ? (
        <Link
          className={`button${card.actionSecondary ? " button-secondary" : ""}`}
          to={card.actionHref}
        >
          {t(card.actionKey)}
        </Link>
      ) : null}
    </section>
  );
}
