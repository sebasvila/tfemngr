import { Link } from "react-router-dom";

import { Icon } from "../../components/Icon";
import type { IconName } from "../../components/iconRegistry";
import { useI18n } from "../../i18n";
import { HOME_SCOPE_KEYS } from "../../i18n/labels";
import type { TranslationKey } from "../../i18n/resources";
import type { HomeStateCard, HomeTask } from "./homeView";

const STATE_ICONS: Record<HomeStateCard["icon"], IconName> = {
  check: "check",
  clock: "clock",
  search: "search",
};

function StateIcon({ kind }: { kind: HomeStateCard["icon"] }) {
  return <Icon name={STATE_ICONS[kind]} />;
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
