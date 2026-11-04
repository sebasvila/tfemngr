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
   * Show the raw server detail only as secondary support information. It is
   * never used as the primary message.
   */
  showTechnicalDetails?: boolean;
};

export function ProblemAlert({
  error,
  message,
  showTechnicalDetails = false,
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
        <p className="trace">
          {t("problem.codeLabel")} <code>{problem.code}</code> · {t("problem.traceLabel")}{" "}
          <code>{problem.trace_id}</code>
        </p>
      ) : null}
      {problem && showTechnicalDetails ? (
        <details className="problem-technical">
          <summary>{t("problem.technicalDetails")}</summary>
          <code>{problem.detail}</code>
        </details>
      ) : null}
    </div>
  );
}
