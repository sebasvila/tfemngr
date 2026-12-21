import { render, screen } from "@testing-library/react";
import { describe, expect, it, vi } from "vitest";

import { ApiRequestError, type ApiProblem } from "../api/client";
import { LocalizedError } from "../errors";
import { I18nContext, type I18nContextValue } from "../i18n/I18nContext";
import { translate } from "../i18n/translate";
import { ProblemAlert } from "./ProblemAlert";

function englishContext(): I18nContextValue {
  return {
    locale: "en",
    setLocale: vi.fn(async () => undefined),
    t: (key, params) => translate("en", key, params),
  };
}

const problem: ApiProblem = {
  type: "urn:tfemngr:validation",
  title: "Validation error",
  status: 422,
  detail: "A double-degree topic must be offered to exactly one double degree.",
  instance: "/api/v1/topics",
  code: "VALIDATION_ERROR",
  trace_id: "trace-123",
  errors: [
    {
      field: "degree_ids",
      message: "A double-degree topic must be offered to exactly one double degree.",
    },
  ],
};

function renderAlert(message?: string, showTechnicalDetails = false) {
  const error = new ApiRequestError(422, problem);
  return render(
    <I18nContext.Provider value={englishContext()}>
      <ProblemAlert
        error={error}
        message={message}
        showTechnicalDetails={showTechnicalDetails}
      />
    </I18nContext.Provider>,
  );
}

describe("ProblemAlert", () => {
  it("uses action-specific copy and never exposes the server detail as the primary message", () => {
    renderAlert("We could not save this topic. Check the selected degrees and try again.");
    expect(
      screen.getByText("We could not save this topic. Check the selected degrees and try again."),
    ).toBeInTheDocument();
    expect(screen.queryByText(problem.detail)).not.toBeInTheDocument();
    expect(screen.getByText("Degrees: This value is not valid.")).toBeInTheDocument();
    const disclosure = screen
      .getByText("Technical details for support")
      .closest("details");
    expect(disclosure).not.toHaveAttribute("open");
    expect(disclosure).toHaveTextContent("VALIDATION_ERROR");
    expect(disclosure).toHaveTextContent("trace-123");
  });

  it("uses generic localized copy when no action-specific message is supplied", () => {
    renderAlert();
    expect(
      screen.getByText("Check the highlighted fields and try again."),
    ).toBeInTheDocument();
    expect(screen.queryByText(problem.detail)).not.toBeInTheDocument();
  });

  it("places raw detail only in the optional technical disclosure", () => {
    renderAlert(
      "We could not save this topic. Check the selected degrees and try again.",
      true,
    );
    expect(
      screen.getByText("We could not save this topic. Check the selected degrees and try again."),
    ).toBeInTheDocument();
    expect(screen.getByText("Technical details for support")).toBeInTheDocument();
    expect(screen.getByText(problem.detail)).toBeInTheDocument();
  });

  it("renders localized field details under the action message", () => {
    render(
      <I18nContext.Provider value={englishContext()}>
        <ProblemAlert
          error={new LocalizedError("We could not record this approval.")}
          details={[
            "Reason: Enter a reason for the exception.",
            "Confirm this declaration before approving: Plagiarism declaration",
          ]}
        />
      </I18nContext.Provider>,
    );
    const alert = screen.getByRole("alert");
    expect(alert).toHaveTextContent("We could not record this approval.");
    expect(alert).toHaveTextContent(
      "Reason: Enter a reason for the exception.",
    );
    expect(alert).toHaveTextContent(
      "Confirm this declaration before approving: Plagiarism declaration",
    );
  });
});
