import type { ReactNode } from "react";

import type { components } from "../api/schema";
import { useI18n } from "../i18n";
import {
  replacementReasons,
  type ReplacementDiagnostic,
} from "../features/committees/replacementDiagnostics";

type Audience = "vice" | "clerk" | "creator";

type ReplacementStatusNoticeProps = {
  diagnostics: ReplacementDiagnostic[];
  mode?: components["schemas"]["CommitteeReplacementMode"];
  audience: Audience;
  children?: ReactNode;
};

export function ReplacementStatusNotice({
  diagnostics,
  mode,
  audience,
  children,
}: ReplacementStatusNoticeProps) {
  const { t } = useI18n();
  const reasons = replacementReasons(diagnostics, t);

  const nextSteps: string[] = [];
  if (audience === "vice") {
    nextSteps.push(t("p27.replacementStatus.nextVice"));
  } else {
    nextSteps.push(t("p27.replacementStatus.nextReview"));
    if (audience === "clerk" && mode === "POST_SCHEDULING_FIXED") {
      nextSteps.push(t("p27.replacementStatus.nextMovable"));
    }
    if (audience === "clerk") {
      nextSteps.push(t("p27.replacementStatus.nextReject"));
    }
    if (audience === "creator") {
      nextSteps.push(t("p27.replacementStatus.nextQueue"));
    }
  }

  return (
    <section className="replacement-status-notice" role="status">
      <h3>{t("p27.replacementStatus.title")}</h3>
      <p>{t("p27.replacementStatus.description")}</p>
      <p className="replacement-status-label">
        {t("p27.replacementStatus.whyTitle")}
      </p>
      <ul>
        {reasons.map((reason, index) => (
          <li key={`${reason}-${index}`}>{reason}</li>
        ))}
      </ul>
      <p className="replacement-status-label">
        {t("p27.replacementStatus.nextTitle")}
      </p>
      <ul>
        {nextSteps.map((step, index) => (
          <li key={`${step}-${index}`}>{step}</li>
        ))}
      </ul>
      {children}
      {diagnostics.length > 0 ? (
        <details className="diagnostics-disclosure">
          <summary>{t("p27.replacementStatus.technical")}</summary>
          <ul>
            {diagnostics.map((diagnostic, index) => (
              <li key={`${diagnostic.code}-${index}`}>
                <strong>{diagnostic.code}</strong> · {diagnostic.message}
                {diagnostic.blocking_rules.length > 0 ? (
                  <span className="cell-subtitle">
                    {diagnostic.blocking_rules.join(", ")}
                  </span>
                ) : null}
              </li>
            ))}
          </ul>
        </details>
      ) : null}
    </section>
  );
}
