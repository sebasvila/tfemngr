import { describe, expect, it } from "vitest";

import type { Role } from "../auth/session";
import { makeSession, makeUser } from "../test/fixtures";
import { canAccess, canSeeNav, ROUTE_META } from "./routeMeta";

function sessionFor(roles: Role[], nextStep: "MFA_SETUP" | null = null) {
  return makeSession(makeUser({ roles }), { next_step: nextStep });
}

describe("route access metadata", () => {
  it("separates public, session and complete-session routes", () => {
    expect(canAccess(null, ROUTE_META["/login"].access)).toBe(true);
    expect(canAccess(null, ROUTE_META["/account"].access)).toBe(false);
    expect(canAccess(sessionFor(["STUDENT"]), ROUTE_META["/account"].access)).toBe(true);
    expect(
      canAccess(sessionFor(["STUDENT"], "MFA_SETUP"), ROUTE_META["/account"].access),
    ).toBe(false);
  });

  it("enforces role-gated routes", () => {
    expect(canAccess(sessionFor(["STUDENT"]), ROUTE_META["/topics"].access)).toBe(true);
    expect(canAccess(sessionFor(["STUDENT"]), ROUTE_META["/admin/people"].access)).toBe(false);
    expect(canAccess(sessionFor(["SUPERUSER"]), ROUTE_META["/admin/people"].access)).toBe(true);
    expect(canAccess(sessionFor(["CLERK_PLAIN"]), ROUTE_META["/admin/outbox"].access)).toBe(false);
    expect(canAccess(sessionFor(["CLERK_ADMIN"]), ROUTE_META["/admin/outbox"].access)).toBe(true);
  });

  it("splits committee issues and replacements by role", () => {
    expect(canSeeNav(sessionFor(["VICEDEAN"]), ROUTE_META["/committee-review"])).toBe(
      true,
    );
    expect(
      canSeeNav(sessionFor(["VICEDEAN"]), ROUTE_META["/committee-replacements"]),
    ).toBe(false);
    expect(
      canSeeNav(sessionFor(["CLERK_ADMIN"]), ROUTE_META["/committee-review"]),
    ).toBe(false);
    expect(
      canSeeNav(sessionFor(["CLERK_ADMIN"]), ROUTE_META["/committee-replacements"]),
    ).toBe(true);
    expect(
      canSeeNav(sessionFor(["CLERK_PLAIN"]), ROUTE_META["/committee-review"]),
    ).toBe(false);
    expect(
      canSeeNav(sessionFor(["CLERK_PLAIN"]), ROUTE_META["/committee-replacements"]),
    ).toBe(false);
    expect(
      canSeeNav(sessionFor(["SUPERUSER"]), ROUTE_META["/committee-review"]),
    ).toBe(true);
    expect(
      canSeeNav(sessionFor(["SUPERUSER"]), ROUTE_META["/committee-replacements"]),
    ).toBe(true);
    expect(canSeeNav(sessionFor(["TEACHER"]), ROUTE_META["/committee-review"])).toBe(
      false,
    );
    expect(
      canSeeNav(sessionFor(["STUDENT"]), ROUTE_META["/committee-replacements"]),
    ).toBe(false);
  });

  it("shows the registrar console to clerks and superusers", () => {
    for (const role of ["CLERK_ADMIN", "CLERK_PLAIN", "SUPERUSER"] as const) {
      expect(canSeeNav(sessionFor([role]), ROUTE_META["/registrar"])).toBe(
        true,
      );
    }
    for (const role of [
      "TEACHER",
      "VICEDEAN",
      "DEGREE_COORDINATOR",
      "STUDENT",
    ] as const) {
      expect(canSeeNav(sessionFor([role]), ROUTE_META["/registrar"])).toBe(
        false,
      );
    }
  });

  it("gates registrar imports to clerks and superusers", () => {
    for (const role of ["CLERK_ADMIN", "CLERK_PLAIN", "SUPERUSER"] as const) {
      expect(
        canAccess(sessionFor([role]), ROUTE_META["/registrar/imports"].access),
      ).toBe(true);
    }
    for (const role of [
      "TEACHER",
      "VICEDEAN",
      "DEGREE_COORDINATOR",
      "STUDENT",
    ] as const) {
      expect(
        canAccess(sessionFor([role]), ROUTE_META["/registrar/imports"].access),
      ).toBe(false);
    }
  });

  it("keeps the operative consoles for clerks and superusers", () => {
    for (const role of ["CLERK_ADMIN", "CLERK_PLAIN", "SUPERUSER"] as const) {
      expect(canSeeNav(sessionFor([role]), ROUTE_META["/committees"])).toBe(
        true,
      );
      expect(canSeeNav(sessionFor([role]), ROUTE_META["/scheduling"])).toBe(
        true,
      );
    }
    for (const role of [
      "VICEDEAN",
      "DEGREE_COORDINATOR",
      "TEACHER",
      "STUDENT",
    ] as const) {
      expect(canSeeNav(sessionFor([role]), ROUTE_META["/committees"])).toBe(
        false,
      );
      expect(canSeeNav(sessionFor([role]), ROUTE_META["/scheduling"])).toBe(
        false,
      );
      expect(
        canAccess(sessionFor([role]), ROUTE_META["/committees"].access),
      ).toBe(false);
      expect(
        canAccess(sessionFor([role]), ROUTE_META["/scheduling"].access),
      ).toBe(false);
    }
  });

  it("gates the committee and defence overview to oversight roles", () => {
    for (const role of ["VICEDEAN", "DEGREE_COORDINATOR", "SUPERUSER"] as const) {
      expect(
        canAccess(sessionFor([role]), ROUTE_META["/committee-defence"].access),
      ).toBe(true);
      expect(
        canSeeNav(sessionFor([role]), ROUTE_META["/committee-defence"]),
      ).toBe(true);
    }
    for (const role of ["TEACHER", "CLERK_PLAIN", "STUDENT"] as const) {
      expect(
        canAccess(sessionFor([role]), ROUTE_META["/committee-defence"].access),
      ).toBe(false);
      expect(
        canSeeNav(sessionFor([role]), ROUTE_META["/committee-defence"]),
      ).toBe(false);
    }
  });

  it("gates the overview to oversight readers only", () => {
    expect(canSeeNav(sessionFor(["VICEDEAN"]), ROUTE_META["/overview"])).toBe(true);
    expect(canSeeNav(sessionFor(["DEGREE_COORDINATOR"]), ROUTE_META["/overview"])).toBe(true);
    expect(canSeeNav(sessionFor(["CLERK_PLAIN"]), ROUTE_META["/overview"])).toBe(true);
    expect(canSeeNav(sessionFor(["TEACHER"]), ROUTE_META["/overview"])).toBe(false);
    expect(canSeeNav(sessionFor(["STUDENT"]), ROUTE_META["/overview"])).toBe(false);
    expect(canSeeNav(sessionFor(["VICEDEAN"]), ROUTE_META["/confidentiality"])).toBe(true);
    expect(canSeeNav(sessionFor(["SUPERUSER"]), ROUTE_META["/confidentiality"])).toBe(true);
    expect(canSeeNav(sessionFor(["STUDENT"]), ROUTE_META["/confidentiality"])).toBe(false);
    expect(canAccess(sessionFor(["CLERK_PLAIN"]), ROUTE_META["/theses/:thesisId"].access)).toBe(
      true,
    );
    expect(
      canAccess(sessionFor(["DEGREE_COORDINATOR"]), ROUTE_META["/theses/:thesisId"].access),
    ).toBe(true);
  });


  it("gates Phase 3 role surfaces and keeps exceptional approval VICEDEAN-only", () => {
    expect(
      canAccess(sessionFor(["VICEDEAN"]), ROUTE_META["/theses/:thesisId"].access),
    ).toBe(true);

    for (const role of ["TEACHER", "SUPERUSER"] as const) {
      expect(
        canAccess(sessionFor([role]), ROUTE_META["/approver/submissions"].access),
      ).toBe(true);
      expect(
        canAccess(
          sessionFor([role]),
          ROUTE_META["/approver/submissions/:versionId"].access,
        ),
      ).toBe(true);
    }
    for (const role of [
      "TEACHER",
      "VICEDEAN",
      "DEGREE_COORDINATOR",
      "SUPERUSER",
    ] as const) {
      expect(
        canAccess(
          sessionFor([role]),
          ROUTE_META["/my-defence/dossier/:attemptId"].access,
        ),
      ).toBe(true);
    }
    for (const role of [
      "VICEDEAN",
      "DEGREE_COORDINATOR",
      "CLERK_ADMIN",
      "CLERK_PLAIN",
      "STUDENT",
    ] as const) {
      expect(
        canAccess(sessionFor([role]), ROUTE_META["/approver/submissions"].access),
      ).toBe(false);
      expect(
        canAccess(
          sessionFor([role]),
          ROUTE_META["/approver/submissions/:versionId"].access,
        ),
      ).toBe(false);
    }
    for (const role of ["CLERK_ADMIN", "CLERK_PLAIN", "STUDENT"] as const) {
      expect(
        canAccess(
          sessionFor([role]),
          ROUTE_META["/my-defence/dossier/:attemptId"].access,
        ),
      ).toBe(false);
    }
    expect(
      canSeeNav(sessionFor(["TEACHER"]), ROUTE_META["/approver/submissions"]),
    ).toBe(true);
    for (const role of [
      "VICEDEAN",
      "DEGREE_COORDINATOR",
      "CLERK_ADMIN",
      "STUDENT",
      "SUPERUSER",
    ] as const) {
      expect(
        canSeeNav(sessionFor([role]), ROUTE_META["/approver/submissions"]),
      ).toBe(false);
    }

    expect(
      canAccess(
        sessionFor(["VICEDEAN"]),
        ROUTE_META["/submission-versions/:versionId/exceptional-approval"].access,
      ),
    ).toBe(true);
    for (const role of [
      "TEACHER",
      "SUPERUSER",
      "CLERK_ADMIN",
      "DEGREE_COORDINATOR",
      "STUDENT",
    ] as const) {
      expect(
        canAccess(
          sessionFor([role]),
          ROUTE_META["/submission-versions/:versionId/exceptional-approval"].access,
        ),
      ).toBe(false);
    }

    for (const role of ["VICEDEAN", "CLERK_ADMIN", "SUPERUSER"] as const) {
      expect(
        canAccess(
          sessionFor([role]),
          ROUTE_META["/submission-versions/:versionId/access-log"].access,
        ),
      ).toBe(true);
    }
    for (const role of [
      "TEACHER",
      "CLERK_PLAIN",
      "DEGREE_COORDINATOR",
      "STUDENT",
    ] as const) {
      expect(
        canAccess(
          sessionFor([role]),
          ROUTE_META["/submission-versions/:versionId/access-log"].access,
        ),
      ).toBe(false);
    }
  });

  it("restricts evaluation-scheme administration to superusers", () => {
    expect(
      canAccess(
        sessionFor(["SUPERUSER"]),
        ROUTE_META["/admin/evaluation-schemes"].access,
      ),
    ).toBe(true);
    expect(
      canSeeNav(
        sessionFor(["SUPERUSER"]),
        ROUTE_META["/admin/evaluation-schemes"],
      ),
    ).toBe(true);
    for (const role of [
      "CLERK_ADMIN",
      "CLERK_PLAIN",
      "TEACHER",
      "VICEDEAN",
      "DEGREE_COORDINATOR",
      "STUDENT",
    ] as const) {
      expect(
        canAccess(
          sessionFor([role]),
          ROUTE_META["/admin/evaluation-schemes"].access,
        ),
      ).toBe(false);
      expect(
        canSeeNav(
          sessionFor([role]),
          ROUTE_META["/admin/evaluation-schemes"],
        ),
      ).toBe(false);
    }
  });

  it("has a page label for every navigation destination", () => {
    for (const meta of Object.values(ROUTE_META)) {
      expect(meta.labelKey).toBeTruthy();
      if (meta.nav) {
        expect(meta.nav.group).toBeTruthy();
      }
    }
  });
});
