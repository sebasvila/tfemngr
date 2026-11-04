import { describe, expect, it } from "vitest";

import type { ApiProblem } from "../api/client";
import { localizedFieldError, localizedProblemMessage } from "./problems";
import { translate } from "./translate";

const t = (key: Parameters<typeof translate>[1], params?: Parameters<typeof translate>[2]) =>
  translate("ca", key, params);

function problem(code: string): ApiProblem {
  return {
    type: "urn:tfemngr:test",
    title: "Test",
    status: 422,
    detail: "Server detail must not be rendered",
    instance: "/api/v1/test",
    code,
    trace_id: "trace-test",
    errors: [],
  };
}

describe("problem localisation", () => {
  it("translates stable problem codes instead of exposing server detail", () => {
    expect(localizedProblemMessage(t, problem("VALIDATION_ERROR"))).toBe(
      "Reviseu els camps destacats i torneu-ho a provar.",
    );
    expect(localizedProblemMessage(t, problem("UNKNOWN_CODE"))).toBe(
      "No s'ha pogut completar la sol·licitud. Torneu-ho a provar o citeu l'identificador de traça.",
    );
  });

  it("translates field labels and known/dynamic field messages", () => {
    expect(
      localizedFieldError(t, "body.ends_on", "The end date must be after the start date."),
    ).toBe("Data de finalització: La data de finalització ha de ser posterior a la d'inici.");
    expect(localizedFieldError(t, "password", "Use at least 12 characters.")).toBe(
      "Contrasenya: Utilitzeu com a mínim 12 caràcters.",
    );
    expect(localizedFieldError(t, "degree_ids", "Degree GINF is disabled.")).toBe(
      "Titulacions: La titulació seleccionada ja no està disponible. Trieu-ne una d'activa.",
    );
  });

  it("uses a localized fallback for untranslated field messages", () => {
    expect(localizedFieldError(t, "custom_field", "Unexpected server text")).toBe(
      "Camp (custom_field): Aquest valor no és vàlid.",
    );
  });
});
