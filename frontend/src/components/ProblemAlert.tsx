import { ApiRequestError } from "../api/client";
import { LocalizedError } from "../errors";
import { useI18n } from "../i18n";
import { localizedFieldError, localizedProblemMessage } from "../i18n/problems";

export function ProblemAlert({ error }: { error: Error }) {
  const { t } = useI18n();
  const problem = error instanceof ApiRequestError ? error.problem : undefined;
  const message = problem
    ? localizedProblemMessage(t, problem)
    : error instanceof LocalizedError
      ? error.message
      : t("problem.UNKNOWN");
  return (
    <div className="inline-error" role="alert">
      <p>{message}</p>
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
    </div>
  );
}
