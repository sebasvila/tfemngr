import { describe, expect, it } from "vitest";

import {
  CONFIDENTIALITY_REASON_KEYS,
  DEGREE_LEVEL_KEYS,
  HOME_SCOPE_KEYS,
  LANGUAGE_KEYS,
  MODALITY_KEYS,
  REGISTRAR_REASON_KEYS,
  ROLE_DESCRIPTION_KEYS,
  STATUS_KEYS,
  SUPERVISOR_KEYS,
  statusKey,
} from "./labels";
import { catalan, english, isTranslationKey } from "./resources";

const maps = [
  CONFIDENTIALITY_REASON_KEYS,
  DEGREE_LEVEL_KEYS,
  HOME_SCOPE_KEYS,
  LANGUAGE_KEYS,
  MODALITY_KEYS,
  REGISTRAR_REASON_KEYS,
  ROLE_DESCRIPTION_KEYS,
  STATUS_KEYS,
  SUPERVISOR_KEYS,
];

describe("translation label maps", () => {
  it("points every typed label map at an existing translation key", () => {
    for (const map of maps) {
      for (const key of Object.values(map)) {
        expect(isTranslationKey(key)).toBe(true);
      }
    }
  });

  it("resolves known statuses and falls back for unknown values", () => {
    expect(statusKey("PENDING")).toBe("status.PENDING");
    expect(statusKey("DEAD_LETTER")).toBe("status.DEAD_LETTER");
    expect(statusKey("EXPIRED")).toBe("status.EXPIRED");
    expect(statusKey("UNDER_REVIEW")).toBe("status.UNDER_REVIEW");
    expect(statusKey("APPROVED_FOR_DEFENCE")).toBe(
      "status.APPROVED_FOR_DEFENCE",
    );
    expect(statusKey("SOMETHING_NEW")).toBe("status.unknown");
  });

  it("uses the approved terminology for roles, committees, defence, and evaluation", () => {
    expect(catalan["home.scope.VICEDEAN"]).toBe("Vicedegà");
    expect(catalan["adminUsers.mfaPolicyHelp"]).toContain("el vicedegà");
    expect(catalan["reference.call.consecutiveServiceHelp"]).toContain("del tribunal");
    expect(catalan["people.policy.lede"]).toContain("els tribunals");
    expect(catalan["status.APPROVED_FOR_DEFENCE"]).toBe("Autoritzat per a defensa");
    expect(catalan["tfe.visibleState.APPROVED_FOR_DEFENCE"]).toBe(
      "Autoritzat per a defensa",
    );
    expect(catalan["tfe.myThesis.stageNotApproved"]).toBe("No autoritzat per a defensa");
    expect(catalan["tfe.thesis.noteApprovedForDefence"]).toContain(
      "autoritzat per a defensa",
    );
    expect(english["tfe.thesis.stampApproval"]).toBe(
      "Advisor or tutor acceptance",
    );
    expect(catalan["tfe.thesis.stampApproval"]).toBe(
      "Acceptació del director o tutor",
    );
    expect(english["tfe.thesis.stampApprovalForDefence"]).toBe(
      "Approval for defence",
    );
    expect(catalan["tfe.thesis.stampApprovalForDefence"]).toBe(
      "Aprovació per a la defensa",
    );
    expect(english["tfe.thesis.stampApprovalForDefenceNote"]).toContain(
      "{{call}}",
    );
    expect(catalan["tfe.thesis.stampApprovalForDefenceNote"]).toContain(
      "{{call}}",
    );
    expect(english["tfe.committeeDefence.kicker"]).toBe(
      "Committee and defence",
    );
    expect(catalan["tfe.committeeDefence.kicker"]).toBe(
      "Tribunals i defenses",
    );
    expect(english["nav.oversightGroup"]).toBe("Oversight");
    expect(catalan["nav.oversightGroup"]).toBe("Supervisió");
    expect(english["nav.committeeService"]).toBe("Committee participation");
    expect(english["nav.agenda"]).toBe("Agenda");
    expect(catalan["nav.agenda"]).toBe("Agenda");
    expect(english["tfe.thesis.thesisStatus"]).toBe("Thesis status");
    expect(catalan["tfe.thesis.thesisStatus"]).toBe("Estat del treball");
    expect(english["tfe.thesis.submission"]).toBe("Submission");
    expect(catalan["tfe.thesis.submission"]).toBe("Lliurament");
    expect(english["p27.home.staffTitle"]).toBe("Committee participation");
    expect(english["tfe.thesis.backCommitteeService"]).toBe(
      "Back to Committee participation",
    );
    expect(
      Object.values(catalan).some((value) =>
        /vicerectorat|comissió|aprovat per a defensa/i.test(value),
      ),
    ).toBe(false);
    expect(
      Object.values(english).some((value) =>
        value.toLowerCase().includes("committee service"),
      ),
    ).toBe(false);
    expect(catalan["p27.committees.fileIssue"]).toBe("Informar incidència");
    expect(catalan["p27.committees.reportIssueFor"]).toBe(
      "Informar incidència: {{thesis}}",
    );
    expect(catalan["p27.committees.fileIssueTitle"]).toBe(
      "Informar incidència sobre la vostra participació",
    );
    expect(
      Object.values(catalan).some((value) =>
        value.includes("Informar d'una incidència"),
      ),
    ).toBe(false);
  });
});
