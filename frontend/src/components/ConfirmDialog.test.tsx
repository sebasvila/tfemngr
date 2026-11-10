import { fireEvent, render, screen } from "@testing-library/react";
import { describe, expect, it, vi } from "vitest";

import { I18nContext, type I18nContextValue } from "../i18n/I18nContext";
import { translate } from "../i18n/translate";
import { ConfirmDialog } from "./ConfirmDialog";

function englishContext(): I18nContextValue {
  return {
    locale: "en",
    setLocale: vi.fn(async () => undefined),
    t: (key, params) => translate("en", key, params),
  };
}

function renderDialog(props: Partial<Parameters<typeof ConfirmDialog>[0]> = {}) {
  const onConfirm = vi.fn();
  const onCancel = vi.fn();
  render(
    <I18nContext.Provider value={englishContext()}>
      <ConfirmDialog
        title="Reject this thesis?"
        description="The draft thesis is deleted."
        confirmLabel="Reject thesis"
        onConfirm={onConfirm}
        onCancel={onCancel}
        {...props}
      />
    </I18nContext.Provider>,
  );
  return { onConfirm, onCancel, dialog: screen.getByRole("alertdialog") };
}

describe("ConfirmDialog", () => {
  it("names itself, describes the consequence, and starts on Cancel", () => {
    const { dialog } = renderDialog();

    expect(dialog).toHaveAccessibleName("Reject this thesis?");
    expect(dialog).toHaveAccessibleDescription("The draft thesis is deleted.");
    expect(screen.getByRole("button", { name: "Cancel" })).toHaveFocus();
    expect(screen.getByRole("button", { name: "Reject thesis" })).toHaveClass("button-danger");
  });

  it("keeps Tab inside the dialog", () => {
    const { dialog } = renderDialog();
    const cancel = screen.getByRole("button", { name: "Cancel" });
    const confirm = screen.getByRole("button", { name: "Reject thesis" });

    confirm.focus();
    fireEvent.keyDown(dialog, { key: "Tab" });
    expect(cancel).toHaveFocus();

    fireEvent.keyDown(dialog, { key: "Tab", shiftKey: true });
    expect(confirm).toHaveFocus();
  });

  it("dismisses on Escape and on the scrim, but not while the action runs", () => {
    const { dialog, onCancel } = renderDialog();
    fireEvent.keyDown(dialog, { key: "Escape" });
    fireEvent.click(document.querySelector(".drawer-scrim") as Element);
    expect(onCancel).toHaveBeenCalledTimes(2);
  });

  it("ignores dismissal and shows progress while busy", () => {
    const { dialog, onCancel } = renderDialog({ busy: true });
    fireEvent.keyDown(dialog, { key: "Escape" });
    expect(onCancel).not.toHaveBeenCalled();
    expect(screen.getByRole("button", { name: "Working…" })).toBeDisabled();
  });

  it("uses the primary action style for a commitment that is not destructive", () => {
    renderDialog({ tone: "primary", confirmLabel: "Request topic" });
    expect(screen.getByRole("button", { name: "Request topic" })).not.toHaveClass("button-danger");
  });
});
