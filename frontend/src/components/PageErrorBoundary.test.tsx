import { fireEvent, render, screen } from "@testing-library/react";
import { describe, expect, it, vi } from "vitest";

import { I18nContext, type I18nContextValue } from "../i18n/I18nContext";
import { translate } from "../i18n/translate";
import { PageErrorBoundary } from "./PageErrorBoundary";

function englishContext(): I18nContextValue {
  return {
    locale: "en",
    setLocale: vi.fn(async () => undefined),
    t: (key, params) => translate("en", key, params),
  };
}

let shouldThrow = true;

function ThrowOnce() {
  if (shouldThrow) {
    throw new Error("Failed to fetch dynamically imported module");
  }
  return <p>Page recovered</p>;
}

function Harness() {
  return (
    <I18nContext.Provider value={englishContext()}>
      <nav aria-label="Primary">Rail stays</nav>
      <PageErrorBoundary>
        <ThrowOnce />
      </PageErrorBoundary>
    </I18nContext.Provider>
  );
}

describe("PageErrorBoundary", () => {
  it("keeps the shell visible and retries the page", () => {
    shouldThrow = true;
    const error = vi.spyOn(console, "error").mockImplementation(() => undefined);
    render(<Harness />);

    expect(screen.getByRole("navigation", { name: "Primary" })).toBeInTheDocument();
    expect(screen.getByRole("alert")).toHaveTextContent(
      "The page could not be loaded",
    );
    expect(screen.getByRole("button", { name: "Reload" })).toBeInTheDocument();

    shouldThrow = false;
    fireEvent.click(screen.getByRole("button", { name: "Try again" }));
    expect(screen.getByText("Page recovered")).toBeInTheDocument();
    expect(screen.getByRole("navigation", { name: "Primary" })).toBeInTheDocument();
    error.mockRestore();
  });
});
