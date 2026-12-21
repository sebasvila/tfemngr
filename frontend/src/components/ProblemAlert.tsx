import { ApiRequestError } from "../api/client";
import { LocalizedError } from "../errors";
import { useI18n } from "../i18n";
import { localizedFieldError, localizedProblemMessage } from "../i18n/problems";

type ProblemAlertProps = {
  error: Error;
  /**
   * Action-specific copy written from the user's point of view. Use this when
   * the generic problem-code copy would not explain what the user was doing.
   */
  message?: string;
  /**
   * Include the raw server detail inside the opt-in technical disclosure. It
   * is never used as the primary message.
   */
  showTechnicalDetails?: boolean;
  /**
   * Localized field-level details to list under the primary action message.
   */
  details?: string[];
};

export function ProblemAlert({
  error,
  message,
  showTechnicalDetails = false,
  details = [],
}: ProblemAlertProps) {
  const { t } = useI18n();
  const problem = error instanceof ApiRequestError ? error.problem : undefined;
  const primaryMessage = message
    ? message
    : problem
      ? localizedProblemMessage(t, problem)
      : error instanceof LocalizedError
        ? error.message
        : t("problem.UNKNOWN");
  return (
    <div className="inline-error" role="alert">
      <p>{primaryMessage}</p>
      {details.length ? (
        <ul className="problem-errors">
          {details.map((detail, index) => (
            <li key={`${index}-${detail}`}>{detail}</li>
          ))}
        </ul>
      ) : null}
      {problem?.errors.length ? (
        <ul className="problem-errors">
          {problem.errors.map((item) => (
            <li key={`${item.field}-${item.message}`}>
              {localizedFieldError(t, item.field, item.message)}
            </li>
          ))}
        </ul>
      ) : null}
      {problem ? (
        <details className="problem-technical">
          <summary>{t("problem.technicalDetails")}</summary>
          <p className="trace">
            {t("problem.codeLabel")} <code>{problem.code}</code> ·{" "}
            {t("problem.traceLabel")} <code>{problem.trace_id}</code>
          </p>
          {showTechnicalDetails ? <code>{problem.detail}</code> : null}
        </details>
      ) : null}
    </div>
  );
}
