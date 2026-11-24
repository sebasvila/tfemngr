import { describe, expect, it } from "vitest";

import type { TranslationKey } from "../../i18n/resources";
import { translate } from "../../i18n/translate";
import {
  replacementReasons,
  replacementRuleKey,
  type ReplacementDiagnostic,
} from "./replacementDiagnostics";

const t = (key: TranslationKey, params?: Record<string, string | number>) =>
  translate("en", key, params);

function diagnostic(blockingRules: string[]): ReplacementDiagnostic {
  return {
    code: "COMMITTEE_REPLACEMENT_INFEASIBLE",
    attempt_id: null,
    thesis_id: "thesis-1",
    message: "Technical backend message.",
    blocking_rules: blockingRules,
  };
}

describe("replacement diagnostics", () => {
  it("maps role-specific area rules to the shared role-area explanation", () => {
    expect(replacementRuleKey("SECOND_VOCAL_AREA")).toBe(
      "p27.replacementWhy.roleArea",
    );
  });

  it("deduplicates and localizes blocking rules", () => {
    expect(
      replacementReasons(
        [
          diagnostic([
            "MAIN_AREA_COVERAGE",
            "TEACHER_UNAVAILABLE",
            "MAIN_AREA_COVERAGE",
          ]),
        ],
        t,
      ),
    ).toEqual([
      "The remaining committee would no longer cover the thesis’s main area.",
      "The teacher is unavailable for this call or term.",
    ]);
  });

  it("falls back to the no-candidate explanation", () => {
    expect(replacementReasons([], t)).toEqual([
      "No teacher in the current pool meets all the rules.",
    ]);
  });

  it("does not expose unknown codes as primary copy", () => {
    expect(replacementReasons([diagnostic(["UNKNOWN_RULE"])], t)).toEqual([
      "A committee rule is blocking the replacement.",
    ]);
  });

  it("explains a teacher excluded by committee replacement history", () => {
    expect(replacementReasons([diagnostic(["PREVIOUS_MEMBER_EXCLUDED"])], t)).toEqual([
      "The teacher was removed from this committee by an earlier replacement and cannot return.",
    ]);
  });
});
