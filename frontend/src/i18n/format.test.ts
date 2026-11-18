import { describe, expect, it } from "vitest";

import {
  formatSchoolDate,
  formatSchoolDateTime,
  formatSchoolWeekdayDate,
  SCHOOL_TIMEZONE,
} from "./format";

describe("school time", () => {
  it("uses the Manresa time zone", () => {
    expect(SCHOOL_TIMEZONE).toBe("Europe/Madrid");
  });

  it("formats winter and summer offsets correctly", () => {
    expect(formatSchoolDateTime("2026-01-15T12:00:00Z", "en")).toContain("13:00");
    expect(formatSchoolDateTime("2026-07-15T12:00:00Z", "en")).toContain("14:00");
  });

  it("formats a known date with its weekday", () => {
    expect(formatSchoolDate("2026-12-01", "en")).toContain("1 Dec 2026");
    expect(formatSchoolWeekdayDate("2026-12-01", "en")).toContain("Tue");
    expect(formatSchoolWeekdayDate("2026-12-01", "ca")).toContain("dt.");
  });
});
