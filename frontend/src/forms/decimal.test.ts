import { describe, expect, it } from "vitest";

import { parseDecimalInput } from "./decimal";

describe("parseDecimalInput", () => {
  it("accepts dot and comma separators and normalizes to dot form", () => {
    expect(parseDecimalInput("8.5")).toEqual({
      ok: true,
      value: 8.5,
      normalized: "8.5",
    });
    expect(parseDecimalInput("8,5")).toEqual({
      ok: true,
      value: 8.5,
      normalized: "8.5",
    });
    expect(parseDecimalInput(" 8,50 ")).toEqual({
      ok: true,
      value: 8.5,
      normalized: "8.50",
    });
    expect(parseDecimalInput("10")).toEqual({
      ok: true,
      value: 10,
      normalized: "10",
    });
    expect(parseDecimalInput(",5")).toEqual({
      ok: true,
      value: 0.5,
      normalized: "0.5",
    });
    expect(parseDecimalInput("8,")).toEqual({
      ok: true,
      value: 8,
      normalized: "8",
    });
  });

  it("reports required, malformed, precision, and mixed-separator failures", () => {
    expect(parseDecimalInput("")).toEqual({ ok: false, error: "required" });
    expect(parseDecimalInput("abc")).toEqual({ ok: false, error: "format" });
    expect(parseDecimalInput("8,5.2")).toEqual({
      ok: false,
      error: "format",
    });
    expect(parseDecimalInput("8.5,2")).toEqual({
      ok: false,
      error: "format",
    });
    expect(parseDecimalInput("8,5,0")).toEqual({
      ok: false,
      error: "format",
    });
    expect(parseDecimalInput("8 5")).toEqual({
      ok: false,
      error: "format",
    });
    expect(parseDecimalInput("8,555")).toEqual({
      ok: false,
      error: "decimals",
    });
  });
});
