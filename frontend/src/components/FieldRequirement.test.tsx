import type { ReactNode } from "react";

import { render, screen } from "@testing-library/react";
import { describe, expect, it, vi } from "vitest";

import { I18nContext, type I18nContextValue } from "../i18n/I18nContext";
import { translate } from "../i18n/translate";
import type { Locale } from "../i18n/resources";
import { FieldLabel, RequirementTag } from "./FieldRequirement";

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

describe("FieldRequirement", () => {
  it("renders quiet required and optional suffixes inside the field label", () => {
    const { container } = renderWithLocale(
      "en",
      <>
        <FieldLabel label="Title" requirement="required" htmlFor="title" />
        <input id="title" />
        <FieldLabel label="Secondary area" requirement="optional" htmlFor="area" />
        <select id="area" />
      </>,
    );

    const titleLabel = screen.getByText("Title").closest("label");
    expect(titleLabel).toHaveClass("field-label");
    expect(titleLabel).toHaveAttribute("for", "title");
    expect(
      titleLabel?.querySelector(".field-requirement.is-required"),
    ).toHaveTextContent("Required");
    expect(screen.getByLabelText(/^Title\s+Required$/)).toHaveAttribute(
      "id",
      "title",
    );

    const areaLabel = screen.getByText("Secondary area").closest("label");
    expect(
      areaLabel?.querySelector(".field-requirement.is-optional"),
    ).toHaveTextContent("Optional");
    expect(screen.getByLabelText(/^Secondary area\s+Optional$/)).toHaveAttribute(
      "id",
      "area",
    );
    expect(container.querySelector(".field-requirement[aria-hidden]")).toBeNull();
  });

  it("localizes marker words and keeps them in group legends", () => {
    renderWithLocale(
      "ca",
      <>
        <fieldset>
          <legend>
            <FieldLabel label="Oferta a les titulacions" requirement="required" />
          </legend>
          <label>
            <input type="checkbox" />
            GINF
          </label>
        </fieldset>
        <fieldset>
          <legend>
            <FieldLabel label="Àrees de coneixement" requirement="optional" />
          </legend>
          <label>
            <input type="checkbox" />
            CS
          </label>
        </fieldset>
      </>,
    );

    expect(
      screen.getByRole("group", { name: /Oferta a les titulacions\s+Obligatori/ }),
    ).toBeInTheDocument();
    expect(
      screen.getByRole("group", { name: /Àrees de coneixement\s+Opcional/ }),
    ).toBeInTheDocument();
    expect(screen.getByText("Obligatori")).toHaveClass(
      "field-requirement",
      "is-required",
    );
    expect(screen.getByText("Opcional")).toHaveClass(
      "field-requirement",
      "is-optional",
    );
  });

  it("renders standalone tags without a label wrapper", () => {
    renderWithLocale("ca", <RequirementTag kind="optional" />);
    expect(screen.getByText("Opcional")).toHaveClass(
      "field-requirement",
      "is-optional",
    );
  });
});
