import { describe, expect, it } from "vitest";

import { formatSchoolDateTime, SCHOOL_TIMEZONE } from "./format";

describe("school time", () => {
  it("uses the Manresa time zone", () => {
    expect(SCHOOL_TIMEZONE).toBe("Europe/Madrid");
  });

  it("formats winter and summer offsets correctly", () => {
    expect(formatSchoolDateTime("2026-01-15T12:00:00Z", "en")).toContain("13:00");
    expect(formatSchoolDateTime("2026-07-15T12:00:00Z", "en")).toContain("14:00");
  });
});
