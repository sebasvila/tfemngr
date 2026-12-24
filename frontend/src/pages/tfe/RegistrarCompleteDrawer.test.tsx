import { fireEvent, render, screen } from "@testing-library/react";
import { describe, expect, it, vi } from "vitest";

import { I18nContext, type I18nContextValue } from "../../i18n/I18nContext";
import { translate } from "../../i18n/translate";
import { RegistrarCompleteDrawer } from "./RegistrarCompleteDrawer";

function englishContext(): I18nContextValue {
  return {
    locale: "en",
    setLocale: vi.fn(async () => undefined),
    t: (key, params) => translate("en", key, params),
  };
}

type Props = Parameters<typeof RegistrarCompleteDrawer>[0];

const task = {
  id: "task-1",
  task_type: "INSCRIPTION",
  title: "Reliable systems",
  student_name: "Ada Student",
  student_registrar_user_id: "REG-1",
  degree_code: "GINF",
  approver_name: "Terry Teacher",
  academic_year_id: "year-1",
  version: 1,
} as unknown as Props["task"];

const year = {
  id: "year-1",
  code: "2026-2027",
  name: "2026-2027",
  starts_on: "2026-09-01",
  ends_on: "2027-08-31",
  status: "ACTIVE",
  version: 1,
} as unknown as Props["years"][number];

function renderDrawer() {
  return render(
    <I18nContext.Provider value={englishContext()}>
      <RegistrarCompleteDrawer
        task={task}
        years={[year]}
        onClose={vi.fn()}
        onSaved={vi.fn(async () => undefined)}
      />
    </I18nContext.Provider>,
  );
}

describe("RegistrarCompleteDrawer requirements", () => {
  it("swaps the notes marker and required state with the outcome", () => {
    renderDrawer();

    const outcome = screen.getByLabelText(/^Outcome\b/);
    expect(outcome).toBeRequired();
    expect(
      outcome.closest(".select-field")?.querySelector(".field-requirement"),
    ).toHaveTextContent("Required");

    const notes = screen.getByLabelText(/^Notes\b/);
    const notesMarker = () =>
      notes.closest(".textarea-field")?.querySelector(".field-requirement");
    expect(notesMarker()).toHaveClass("is-optional");
    expect(notes).not.toBeRequired();
    expect(notes.getAttribute("aria-describedby")).toContain("registrar-notes-help");
    expect(
      screen.getByText("Optional when confirming; required when rejecting."),
    ).toBeInTheDocument();

    fireEvent.change(outcome, { target: { value: "REJECTED" } });
    expect(notesMarker()).toHaveClass("is-required");
    expect(notes).toBeRequired();
    expect(notes).toHaveAttribute("aria-required", "true");
    const rejectionReason = screen.getByLabelText(/^Structured rejection reason\b/);
    expect(
      rejectionReason
        .closest(".select-field")
        ?.querySelector(".field-requirement"),
    ).toHaveTextContent("Required");
    expect(rejectionReason).toBeRequired();

    fireEvent.change(outcome, { target: { value: "CONFIRMED" } });
    expect(notesMarker()).toHaveClass("is-optional");
    expect(notes).not.toBeRequired();
    expect(notes).not.toHaveAttribute("aria-required");
    expect(
      screen.queryByLabelText(/^Structured rejection reason\b/),
    ).not.toBeInTheDocument();
  });
});
