import { ApiRequestError } from "../api/client";
import { useI18n } from "../i18n";
import { isTranslationKey } from "../i18n/resources";

export function ProblemAlert({ error }: { error: Error }) {
  const { t } = useI18n();
  const problem = error instanceof ApiRequestError ? error.problem : undefined;
  const problemKey = problem ? `problem.${problem.code}` : null;
  const localized =
    problemKey && isTranslationKey(problemKey) ? t(problemKey) : undefined;
  return (
    <div className="inline-error" role="alert">
      <p>{localized ?? problem?.detail ?? error.message}</p>
      {problem?.errors.length ? (
        <ul className="problem-errors">
          {problem.errors.map((item) => (
            <li key={`${item.field}-${item.message}`}>{item.message}</li>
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
