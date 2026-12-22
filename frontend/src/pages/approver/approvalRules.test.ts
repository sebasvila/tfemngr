import { describe, expect, it } from "vitest";

import {
  collectScores,
  scoreInputError,
  validateScore,
} from "./approvalRules";

describe("rubric score decimal rules", () => {
  it("accepts both decimal separators in any locale and sends dot strings", () => {
    expect(validateScore("8,5")).toEqual({
      ok: true,
      value: 8.5,
      normalized: "8.5",
    });
    expect(validateScore("8.50")).toEqual({
      ok: true,
      value: 8.5,
      normalized: "8.50",
    });
    expect(validateScore(" 10 ")).toEqual({
      ok: true,
      value: 10,
      normalized: "10",
    });
  });

  it("keeps precision, range, and empty-field failures explicit", () => {
    expect(validateScore("")).toEqual({ ok: false, error: "required" });
    expect(validateScore("8,555")).toEqual({ ok: false, error: "decimals" });
    expect(validateScore("10,01")).toEqual({ ok: false, error: "range" });
    expect(validateScore("8,5.2")).toEqual({ ok: false, error: "format" });
    expect(scoreInputError("")).toBeNull();
    expect(scoreInputError("8,5")).toBeNull();
    expect(scoreInputError("12")).toBe("range");
  });

  it("normalizes collected score payloads to dot form", () => {
    const rows = [
      {
        dimension_id: "dimension-1",
        position: 1,
        title: "Analysis",
        description: "Analyse",
        weight_percent: 100,
      },
    ];
    expect(
      collectScores(rows, { "dimension-1": "8,50" }, { requireAll: true }),
    ).toEqual({
      scores: [{ dimension_id: "dimension-1", score: "8.50" }],
      errors: {},
    });
  });
});
