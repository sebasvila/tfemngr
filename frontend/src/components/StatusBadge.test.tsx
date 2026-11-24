import { render, screen } from "@testing-library/react";
import { describe, expect, it, vi } from "vitest";

import { I18nContext, type I18nContextValue } from "../i18n/I18nContext";
import { translate } from "../i18n/translate";
import { StatusBadge } from "./StatusBadge";

function englishContext(): I18nContextValue {
  return {
    locale: "en",
    setLocale: vi.fn(async () => undefined),
    t: (key, params) => translate("en", key, params),
  };
}

function renderBadge(status: string, tone?: "ok" | "pending" | "error" | "neutral") {
  return render(
    <I18nContext.Provider value={englishContext()}>
      <StatusBadge status={status} tone={tone} />
    </I18nContext.Provider>,
  );
}

describe("StatusBadge", () => {
  it("treats an assigned topic as a neutral state, not pending work", () => {
    renderBadge("ASSIGNED");
    expect(screen.getByText("Assigned")).toHaveClass("status-badge-neutral");
  });

  it("keeps genuinely pending states in the pending tone", () => {
    renderBadge("PENDING");
    expect(screen.getByText("Pending")).toHaveClass("status-badge-pending");
  });

  it("uses a committee-context tone override", () => {
    renderBadge("OPEN", "pending");
    expect(screen.getByText("Published")).toHaveClass("status-badge-pending");
  });
});
