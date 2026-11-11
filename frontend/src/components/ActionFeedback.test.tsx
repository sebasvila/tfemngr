import { render, screen } from "@testing-library/react";
import { describe, expect, it, vi } from "vitest";

import { LocalizedError } from "../errors";
import { I18nContext, type I18nContextValue } from "../i18n/I18nContext";
import { translate } from "../i18n/translate";
import { ActionFeedback } from "./ActionFeedback";

function englishContext(): I18nContextValue {
  return {
    locale: "en",
    setLocale: vi.fn(async () => undefined),
    t: (key, params) => translate("en", key, params),
  };
}

describe("ActionFeedback", () => {
  it("renders an action error, success notice and busy state", () => {
    render(
      <I18nContext.Provider value={englishContext()}>
        <ActionFeedback
          error={new LocalizedError("The action failed.")}
          errorMessage="We could not save this topic. Check the selected degrees and try again."
          notice="Topic saved."
          busy
          busyLabel="Saving topic…"
        />
      </I18nContext.Provider>,
    );

    expect(screen.getByRole("alert")).toHaveTextContent(
      "We could not save this topic. Check the selected degrees and try again.",
    );
    expect(screen.getByText("Topic saved.")).toHaveAttribute("role", "status");
    expect(screen.getByText("Saving topic…")).toHaveAttribute("role", "status");
  });

  it("uses the common loading copy and renders nothing when idle", () => {
    const { container, rerender } = render(
      <I18nContext.Provider value={englishContext()}>
        <ActionFeedback busy />
      </I18nContext.Provider>,
    );
    expect(screen.getByRole("status")).toHaveTextContent("Loading…");

    rerender(
      <I18nContext.Provider value={englishContext()}>
        <ActionFeedback />
      </I18nContext.Provider>,
    );
    expect(container).toBeEmptyDOMElement();
  });
});
