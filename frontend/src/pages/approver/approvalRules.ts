import type { TranslationKey } from "../../i18n/resources";
import type {
  AdvisorEvaluationRead,
  CheckOutcome,
  EvaluationSchemeRead,
  SubmissionCheckType,
} from "../../features/reviews/api";
import {
  parseDecimalInput,
  type DecimalFailure,
} from "../../forms/decimal";
import {
  CHECK_NOTES_MAX_CHARS,
  EXCEPTIONAL_REASON_MAX_CHARS,
  PRIVATE_NOTICE_MAX_CHARS,
} from "../../forms/textLimits";

export {
  CHECK_NOTES_MAX_CHARS,
  EXCEPTIONAL_REASON_MAX_CHARS,
  PRIVATE_NOTICE_MAX_CHARS,
};

export type RubricRow = {
  dimension_id: string;
  position: number;
  title: string;
  description: string;
  weight_percent: number;
  score?: string | null;
};

export const REQUIRED_CHECKS: readonly {
  checkType: SubmissionCheckType;
  outcome: CheckOutcome;
}[] = [
  { checkType: "PLAGIARISM", outcome: "NO_ISSUE" },
  { checkType: "FORMAT", outcome: "PASSED" },
];

export function expectedOutcome(checkType: SubmissionCheckType): CheckOutcome {
  return checkType === "PLAGIARISM" ? "NO_ISSUE" : "PASSED";
}

export function rowsFromEvaluation(
  evaluation: AdvisorEvaluationRead | null | undefined,
  scheme: EvaluationSchemeRead | undefined,
): RubricRow[] {
  if (evaluation?.dimensions?.length) {
    return evaluation.dimensions.map((dimension) => ({
      dimension_id: dimension.dimension_id,
      position: dimension.position,
      title: dimension.title,
      description: dimension.description,
      weight_percent: dimension.weight_percent,
      score: dimension.score,
    }));
  }
  return (
    (scheme?.advisor_rubric.dimensions ?? []).map((dimension) => ({
      dimension_id: dimension.id,
      position: dimension.position,
      title: dimension.title,
      description: dimension.description,
      weight_percent: dimension.weight_percent,
      score: null,
    })) ?? []
  );
}

export type ScoreFailure = DecimalFailure;

export type ScoreValidation =
  | { ok: true; value: number; normalized: string }
  | { ok: false; error: ScoreFailure };

export function validateScore(raw: string): ScoreValidation {
  const parsed = parseDecimalInput(raw);
  if (!parsed.ok) return { ok: false, error: parsed.error };
  if (parsed.value < 0 || parsed.value > 10) {
    return { ok: false, error: "range" };
  }
  return { ok: true, value: parsed.value, normalized: parsed.normalized };
}

export function scoreInputError(raw: string): ScoreFailure | null {
  if (!raw.trim()) return null;
  const result = validateScore(raw);
  return result.ok ? null : result.error;
}

export function parseScore(raw: string): number | null {
  const result = validateScore(raw);
  return result.ok ? result.value : null;
}

export function scoreErrorKey(error: ScoreFailure): TranslationKey {
  switch (error) {
    case "required":
      return "p35.approver.scoreRequired";
    case "decimals":
      return "p35.approver.scoreDecimals";
    case "range":
      return "p35.approver.scoreRange";
    case "format":
      return "p35.approver.scoreFormat";
  }
}

export function collectScores(
  rows: RubricRow[],
  values: Record<string, string>,
  options: { requireAll: boolean },
): {
  scores: { dimension_id: string; score: string }[];
  errors: Record<string, ScoreFailure>;
} {
  const scores: { dimension_id: string; score: string }[] = [];
  const errors: Record<string, ScoreFailure> = {};
  for (const row of rows) {
    const raw = values[row.dimension_id] ?? "";
    if (!raw.trim()) {
      if (options.requireAll) errors[row.dimension_id] = "required";
      continue;
    }
    const result = validateScore(raw);
    if (!result.ok) {
      errors[row.dimension_id] = result.error;
      continue;
    }
    scores.push({ dimension_id: row.dimension_id, score: result.normalized });
  }
  return { scores, errors };
}
