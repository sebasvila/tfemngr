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
    expect(english["p35.approver.noticeTitle"]).toBe(
      "Private notice for the committee",
    );
    expect(catalan["p35.approver.noticeTitle"]).toBe(
      "Informe privat pel tribunal",
    );
    expect(english["problem.SUBMISSION_DOSSIER_NOT_AVAILABLE"]).toBe(
      "The defence dossier is not available yet.",
    );
    expect(catalan["problem.SUBMISSION_DOSSIER_NOT_AVAILABLE"]).toBe(
      "El dossier de defensa encara no és disponible.",
    );
    expect(english["p35.submission.downloadFile"]).toContain("{{filename}}");
    expect(catalan["p35.dossier.downloadFile"]).toContain("{{filename}}");
    expect(english["p35.submission.callLabel"]).toBe("Call · {{call}}");
    expect(catalan["p35.submission.callLabel"]).toBe(
      "Convocatòria · {{call}}",
    );
    const englishSubmissionCopy = Object.entries(englishP35).filter(([key]) =>
      key.startsWith("p35.submission."),
    );
    expect(
      englishSubmissionCopy.filter(([, value]) => /\battempt\b/i.test(value)),
    ).toEqual([]);
    const catalanSubmissionCopy = Object.entries(catalanP35).filter(([key]) =>
      key.startsWith("p35.submission."),
    );
    expect(
      catalanSubmissionCopy.filter(([, value]) => /intent/i.test(value)),
    ).toEqual([]);
    expect(english["p35.exceptional.originalApproverMissing"]).toBe(
      "Not recorded",
    );
    expect(catalan["p35.exceptional.originalApproverMissing"]).toBe("No consta");
    expect(english["p35.exceptional.previousStatus"]).toBe(
      "Previous submission status",
    );
    expect(catalan["p35.exceptional.previousStatus"]).toBe(
      "Estat anterior del lliurament",
    );
    expect("p35.exceptional.attemptStatus" in englishP35).toBe(false);
    expect("p35.exceptional.attemptStatus" in catalanP35).toBe(false);
    expect(english["p35.dossier.metadataTitle"]).toBe("Dossier metadata");
    expect(catalan["p35.dossier.metadataTitle"]).toBe(
      "Metadades del dossier",
    );
    expect(english["p35.dossier.appointmentConfirmed"]).toBe("Confirmed");
    expect(catalan["p35.dossier.appointmentConfirmed"]).toBe("Confirmat");
    expect(english["p35.dossier.files"]).toBe("Manuscript and auxiliary material");
    expect(catalan["p35.dossier.files"]).toBe("Memòria i material complementari");
    expect(english["p35.dossier.filesDescription"]).toBe("Files of the approved version.");
    expect(catalan["p35.dossier.filesDescription"]).toBe("Fitxers de la versió aprovada.");
    expect(english["p35.dossier.action"]).toBe("Open dossier");
    expect(catalan["p35.dossier.action"]).toBe("Obrir el dossier");
    expect(english["p35.dossier.committee"]).toBe("Committee");
    expect(catalan["p35.dossier.committee"]).toBe("Tribunal");
    expect("p35.common.sha256" in englishP35).toBe(false);
    expect("p35.common.sha256" in catalanP35).toBe(false);
    expect("p35.dossier.confirmedAt" in englishP35).toBe(false);
    expect("p35.dossier.confirmedAt" in catalanP35).toBe(false);
  });

  it("uses Memòria and Material complementari for submission files", () => {
    expect(catalan["p35.common.kind.MANUSCRIPT"]).toBe("Memòria");
    expect(catalan["p35.common.kind.AUXILIARY"]).toBe("Material complementari");
    expect(catalan["p35.submission.manuscript"]).toBe("Memòria (PDF)");
    expect(catalan["p35.submission.auxiliary"]).toBe(
      "Material complementari",
    );
    expect(catalan["field.manuscript"]).toBe("Memòria");
    expect(catalan["field.auxiliary"]).toBe("Material complementari");
    expect(catalan["p35.submission.manuscriptRequired"]).toContain(
      "la memòria PDF",
    );
    expect(catalan["problem.SUBMISSION_VALIDATION_FAILED"]).toContain(
      "la memòria i el material complementari",
    );
    expect(catalan["tfe.myThesis.forkNotApproved"]).toContain(
      "la memòria ordinària",
    );
    const obsolete = Object.entries(catalan).filter(([, value]) =>
      /manuscrit|fitxer auxiliar|arxiu auxiliar/i.test(value),
    );
    expect(obsolete).toEqual([]);
  });

  it("uses informe privat consistently in Catalan approval and dossier copy", () => {
    const obsolete = Object.entries(catalan).filter(([, value]) =>
      /avís privat|avis privat/i.test(value),
    );
    expect(obsolete).toEqual([]);
    const noticeKeys = [
      "p35.approver.notice",
      "p35.approver.noticeKicker",
      "p35.approver.noticeTitle",
      "p35.approver.noticeDescription",
      "p35.approver.saveNotice",
      "p35.approver.clearNotice",
      "p35.approver.noticeSaved",
      "p35.approver.noticeCleared",
      "p35.approver.noticeFailed",
      "p35.approver.noticeFrozen",
      "p35.approver.decisionDescription",
      "p35.approver.savedNotice",
      "p35.exceptional.noticeReusableNote",
      "p35.dossier.privateNotice",
      "p35.dossier.privateNoticeEmpty",
      "field.private_notice",
      "problem.PRIVATE_NOTICE_EXISTS",
    ] as const;
    for (const key of noticeKeys) {
      expect(catalan[key].toLocaleLowerCase("ca")).toContain("informe");
    }
  });

  it("publishes the approval field limits and required/optional markers", () => {
    expect(english["form.required"]).toBe("Required");
    expect(english["form.optional"]).toBe("Optional");
    expect(catalan["form.required"]).toBe("Obligatori");
    expect(catalan["form.optional"]).toBe("Opcional");
    expect(english["p35.approver.notesHelp"]).not.toMatch(/300/);
    expect(catalan["p35.approver.notesHelp"]).not.toMatch(/300/);
    expect(english["p35.exceptional.reasonHelp"]).not.toMatch(/300/);
    expect(catalan["p35.exceptional.reasonHelp"]).not.toMatch(/300/);
    expect(english["p35.approver.noticeDescription"]).not.toMatch(/2,500/);
    expect(catalan["p35.approver.noticeDescription"]).not.toMatch(/2\.500/);
    expect(english["p35.approver.noticeHelp"]).not.toMatch(/2,500/);
    expect(catalan["p35.approver.noticeHelp"]).not.toMatch(/2\.500/);
  });

  it("keeps requirement state in field markers instead of labels and help", () => {
    expect("p35.common.required" in englishP35).toBe(false);
    expect("p35.common.optional" in catalanP35).toBe(false);
    expect("p35.common.allRequired" in englishP35).toBe(false);
    expect("p35.common.allRequired" in catalanP35).toBe(false);
    expect("p35.approver.checksRequired" in englishP35).toBe(false);
    expect("p35.approver.checksRequired" in catalanP35).toBe(false);

    const cleanedKeys = [
      "p35.submission.description",
      "p35.submission.uploadDescription",
      "p35.submission.manuscriptHelp",
      "p35.submission.auxiliaryHelp",
      "p35.approver.noticeDescription",
      "p35.exceptional.description",
      "p35.exceptional.missingChecksDescription",
    ] as const;
    for (const key of cleanedKeys) {
      expect(english[key]).not.toMatch(/\b(optional|required|mandatory)\b/i);
      expect(catalan[key]).not.toMatch(/\b(opcional|obligatori)\b/i);
    }
    expect(english["p35.submission.auxiliary"]).toBe("Auxiliary file");
    expect(catalan["p35.submission.auxiliary"]).toBe(
      "Material complementari",
    );
    expect(english["reference.area.descriptionPlaceholder"]).toBe(
      "Description",
    );
    expect(catalan["reference.area.descriptionPlaceholder"]).toBe("Descripció");

    for (const catalogue of [english, catalan]) {
      const parenthetical = Object.entries(catalogue).filter(([, value]) =>
        /\((?:optional|opcional)\)/i.test(value),
      );
      expect(parenthetical).toEqual([]);
    }
  });

  it("keeps the page title separate from panel headings", () => {
    expect(englishP35["p35.approver.reviewTitle"]).toBe("Review submission");
    expect(catalanP35["p35.approver.reviewTitle"]).toBe(
      "Revisió del lliurament",
    );
    expect("p35.approver.reviewKicker" in englishP35).toBe(false);
    expect("p35.approver.reviewKicker" in catalanP35).toBe(false);
  });

  it("publishes localized shared check acknowledgement copy", () => {
    expect(english["p35.common.ack.PLAGIARISM"]).toBe(
      "I confirm the plagiarism check found no issue.",
    );
    expect(catalan["p35.common.ack.PLAGIARISM"]).toBe(
      "Confirmo que la comprovació de plagi no ha trobat cap incidència.",
    );
    expect(english["p35.common.ack.FORMAT"]).toBe(
      "I confirm the format check passed.",
    );
    expect(catalan["p35.common.ack.FORMAT"]).toBe(
      "Confirmo que la comprovació de format s'ha superat.",
    );
    expect(english["p35.approver.ackRequired"]).toBe(
      "Confirm this declaration before saving.",
    );
    expect(catalan["p35.approver.ackRequired"]).toBe(
      "Confirmeu aquesta declaració abans de desar.",
    );
    expect(english["p35.approver.ackSummary"]).toContain("{{check}}");
    expect(catalan["p35.approver.ackSummary"]).toContain("{{check}}");
  });

  it("publishes localized rubric score validation messages", () => {
    expect(english["p35.approver.scoreRequired"]).toBe(
      "Enter a score from 0.00 to 10.00.",
    );
    expect(catalan["p35.approver.scoreRequired"]).toBe(
      "Introduïu una puntuació de 0,00 a 10,00.",
    );
    expect(english["p35.approver.scoreFormat"]).toBe(
      "Enter a numeric score between 0.00 and 10.00.",
    );
    expect(catalan["p35.approver.scoreFormat"]).toBe(
      "Introduïu una puntuació numèrica entre 0,00 i 10,00.",
    );
    expect(english["p35.approver.scoreRange"]).toBe(
      "Use a score between 0.00 and 10.00.",
    );
    expect(catalan["p35.approver.scoreRange"]).toBe(
      "Utilitzeu una puntuació entre 0,00 i 10,00.",
    );
    expect(english["p35.approver.scoreDecimals"]).toBe(
      "Use at most two decimals.",
    );
    expect(catalan["p35.approver.scoreDecimals"]).toBe(
      "Utilitzeu com a màxim dos decimals.",
    );
  });
});
