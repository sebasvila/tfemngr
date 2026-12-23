import type { ReactNode } from "react";

import { fireEvent, render, screen } from "@testing-library/react";
import { useState } from "react";
import { describe, expect, it, vi } from "vitest";

import { I18nContext, type I18nContextValue } from "../i18n/I18nContext";
import { translate } from "../i18n/translate";
import type { Locale } from "../i18n/resources";
import { ReadOnlyNote, ReadOnlyText } from "./ReadOnlyText";
import { TextAreaField } from "./TextAreaField";

function context(locale: Locale): I18nContextValue {
  return {
    locale,
    setLocale: vi.fn(async () => undefined),
    t: (key, params) => translate(locale, key, params),
  };
}

function renderWithLocale(locale: Locale, node: ReactNode) {
  return render(
    <I18nContext.Provider value={context(locale)}>{node}</I18nContext.Provider>,
  );
}

function ControlledTextArea() {
  const [value, setValue] = useState("");
  return (
    <TextAreaField
      id="note"
      label="Note"
      requirement="required"
      value={value}
      onChange={setValue}
      maxLength={320}
      minLength={3}
      rows={4}
      help="Help text"
      helpId="note-help"
      error={value.length > 0 && value.length < 3 ? "Too short" : null}
      errorId="note-error"
    />
  );
}

describe("TextAreaField", () => {
  it("renders rows, bounds, requirements, help, error and live counter", () => {
    renderWithLocale("en", <ControlledTextArea />);
    const input = screen.getByLabelText(/^Note\s+Required$/);

    expect(input.tagName).toBe("TEXTAREA");
    expect(input).toHaveAttribute("rows", "4");
    expect(input).toHaveAttribute("maxLength", "320");
    expect(input).toHaveAttribute("minLength", "3");
    expect(input).toBeRequired();
    expect(screen.getByText("0 of 320 characters")).toBeInTheDocument();
    expect(input.getAttribute("aria-describedby")).toContain("note-help");
    expect(input.getAttribute("aria-describedby")).toContain("note-count");

    fireEvent.change(input, { target: { value: "ab" } });
    expect(screen.getByText("2 of 320 characters")).toBeInTheDocument();
    expect(screen.getByText("Too short")).toBeInTheDocument();
    expect(input).toHaveAttribute("aria-invalid", "true");
    expect(input.getAttribute("aria-describedby")).toContain("note-error");

    fireEvent.change(input, { target: { value: "abc" } });
    expect(screen.getByText("3 of 320 characters")).toBeInTheDocument();
    expect(screen.queryByText("Too short")).not.toBeInTheDocument();
  });

  it("localizes the counter in Catalan", () => {
    renderWithLocale(
      "ca",
      <TextAreaField
        id="cat-note"
        label="Nota"
        requirement="optional"
        value="hola"
        onChange={vi.fn()}
        maxLength={320}
      />,
    );
    expect(screen.getByText("4 de 320 caràcters")).toBeInTheDocument();
  });
});

describe("ReadOnlyText and ReadOnlyNote", () => {
  it("preserves line breaks with shared read-only classes", () => {
    renderWithLocale(
      "en",
      <>
        <ReadOnlyText className="readonly-inline">{"first\nsecond"}</ReadOnlyText>
        <ReadOnlyNote content={"line one\nline two"} />
      </>,
    );
    expect(screen.getByText(/first/)).toHaveClass("readonly-inline");
    expect(screen.getByText(/line one/)).toHaveClass("readonly-note");
  });
});
