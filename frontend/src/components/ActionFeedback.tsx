import type { ReactNode } from "react";

import { useI18n } from "../i18n";
import { ProblemAlert } from "./ProblemAlert";

type ActionFeedbackProps = {
  error?: Error | null;
  /** Action-specific copy for the error, from the user's point of view. */
  errorMessage?: string;
  notice?: ReactNode;
  busy?: boolean;
  busyLabel?: ReactNode;
};

/**
 * The standard error, success and busy presentation for page actions.
 *
 * It renders no wrapper, so callers keep their own layout gaps and ordering.
 */
export function ActionFeedback({
  error,
  errorMessage,
  notice,
  busy = false,
  busyLabel,
}: ActionFeedbackProps) {
  const { t } = useI18n();
  return (
    <>
      {error ? <ProblemAlert error={error} message={errorMessage} /> : null}
      {notice ? (
        <p className="form-success" role="status">
          {notice}
        </p>
      ) : null}
      {busy ? (
        <p className="loading-line" role="status">
          {busyLabel ?? t("common.loading")}
        </p>
      ) : null}
    </>
  );
}
