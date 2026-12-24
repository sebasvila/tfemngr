import type { ReactNode } from "react";

import { fireEvent, render, screen } from "@testing-library/react";
import { describe, expect, it, vi } from "vitest";

import { I18nContext, type I18nContextValue } from "../i18n/I18nContext";
import { translate } from "../i18n/translate";
import type { Locale } from "../i18n/resources";
import { SelectField } from "./SelectField";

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

describe("SelectField", () => {
  it("renders a shared required field with help, error, and disabled states", () => {
    const onChange = vi.fn();
    renderWithLocale(
      "en",
      <SelectField
        id="modality"
        label="Modality"
        requirement="required"
        value="A"
        onChange={onChange}
        help="Choose the topic modality."
        error="Select a modality to continue."
        options={[
          { value: "A", label: "Modality A" },
          { value: "B", label: "Modality B", disabled: true },
        ]}
      />,
    );

    const select = screen.getByRole("combobox", {
      name: /^Modality\s+Required$/,
    }) as HTMLSelectElement;
    expect(select).toBeRequired();
    expect(select).toHaveAttribute("aria-required", "true");
    expect(select).toHaveAttribute("aria-invalid", "true");
    expect(select).toHaveAttribute(
      "aria-describedby",
      "modality-help modality-error",
    );
    expect(select.options[1].disabled).toBe(true);
    expect(screen.getByText("Choose the topic modality.")).toHaveAttribute(
      "id",
      "modality-help",
    );
    expect(screen.getByText("Select a modality to continue.")).toHaveAttribute(
      "id",
      "modality-error",
    );

    fireEvent.change(select, { target: { value: "B" } });
    expect(onChange).toHaveBeenCalledTimes(1);
  });

  it("supports optional fields, localized markers, and aria-label-only filters", () => {
    renderWithLocale(
      "ca",
      <>
        <SelectField
          label="Àrea secundària"
          requirement="optional"
          defaultValue=""
          options={[
            { value: "", label: "Cap" },
            { value: "cs", label: "CS — Ciències de la Computació" },
          ]}
        />
        <SelectField
          ariaLabel="Filtre d'estat"
          value=""
          onChange={() => undefined}
          options={[{ value: "", label: "Tots els estats" }]}
        />
      </>,
    );

    const optional = screen.getByRole("combobox", {
      name: /Àrea secundària\s+Opcional/,
    });
    expect(optional).not.toBeRequired();
    expect(optional).not.toHaveAttribute("aria-required");
    expect(optional).not.toHaveAttribute("aria-invalid");
    expect(
      screen.getByRole("combobox", { name: "Filtre d'estat" }),
    ).toBeInTheDocument();
  });

  it("passes the disabled and title option metadata through", () => {
    renderWithLocale(
      "en",
      <SelectField
        label="Degree"
        requirement="required"
        value=""
        disabled
        onChange={() => undefined}
        options={[
          { value: "", label: "Select…" },
          {
            value: "degree-1",
            label: "GINF",
            title: "Computer engineering",
          },
        ]}
      />,
    );
    const select = screen.getByRole("combobox", {
      name: /^Degree\s+Required$/,
    }) as HTMLSelectElement;
    expect(select).toBeDisabled();
    expect(select.options[1]).toHaveAttribute(
      "title",
      "Computer engineering",
    );
  });
});
