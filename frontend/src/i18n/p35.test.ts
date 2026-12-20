import { describe, expect, it } from "vitest";

import { p35 as catalanP35 } from "./messages/ca/p35";
import { p35 as englishP35 } from "./messages/en/p35";
import { catalan, english } from "./resources";

const placeholders = (value: string) =>
  [...value.matchAll(/\{\{([^}]+)\}\}/g)].map((match) => match[1]).sort();

describe("P3.5 bilingual catalogues", () => {
  it("keeps the same keys and interpolation placeholders in English and Catalan", () => {
    expect(Object.keys(catalanP35).sort()).toEqual(
      Object.keys(englishP35).sort(),
    );
    for (const key of Object.keys(englishP35) as Array<
      keyof typeof englishP35
    >) {
      expect(catalanP35[key].trim().length).toBeGreaterThan(0);
      expect(placeholders(catalanP35[key])).toEqual(
        placeholders(englishP35[key]),
      );
    }
  });

  it("registers localized copy and problem messages in both languages", () => {
    expect(english["p35.submission.title"]).toBe("Submission and versions");
    expect(catalan["p35.submission.title"]).toBe("Lliurament i versions");
    expect(english["p35.approver.queueTitle"]).toBe("Submissions to review");
    expect(catalan["p35.approver.queueTitle"]).toBe("Lliuraments per revisar");
    expect(catalan["p35.approver.noticeTitle"]).toContain("Avís");
    expect(english["problem.SUBMISSION_DOSSIER_NOT_AVAILABLE"]).toBe(
      "The defence dossier is not available yet.",
    );
    expect(catalan["problem.SUBMISSION_DOSSIER_NOT_AVAILABLE"]).toBe(
      "El dossier de defensa encara no és disponible.",
    );
    expect(english["p35.submission.downloadFile"]).toContain("{{filename}}");
    expect(catalan["p35.dossier.downloadFile"]).toContain("{{filename}}");
  });
});
