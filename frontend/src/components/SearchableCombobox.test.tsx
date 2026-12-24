import type { ReactNode } from "react";

import {
  fireEvent,
  render,
  screen,
  waitFor,
} from "@testing-library/react";
import { describe, expect, it, vi } from "vitest";

import { I18nContext, type I18nContextValue } from "../i18n/I18nContext";
import { translate } from "../i18n/translate";
import type { Locale } from "../i18n/resources";
import {
  SearchableCombobox,
  type SearchableOption,
  type SearchableResult,
} from "./SearchableCombobox";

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

const internal: SearchableOption = {
  id: "teacher-1",
  label: "Núria Mirabal",
  secondary: "n.mirabal@example.com",
  group: "internal",
};
const external: SearchableOption = {
  id: "external-1",
  label: "Mireia Miralles",
  secondary: "Fundació Innovació Digital",
  group: "external",
};

describe("SearchableCombobox", () => {
  it("opens, searches on the server after typing, groups results, and supports keyboard selection", async () => {
    const onChange = vi.fn();
    const search = vi.fn(async (): Promise<SearchableResult> => ({
      items: [internal, external],
      total: 1330,
      groupTotals: { internal: 179, external: 1151 },
    }));
    renderWithLocale(
      "en",
      <SearchableCombobox
        id="coadvisor"
        label="Co-advisor"
        requirement="optional"
        value=""
        selectedOption={null}
        onChange={onChange}
        search={search}
        groups={[
          { key: "internal", label: "Internal teachers" },
          { key: "external", label: "External persons" },
        ]}
        placeholder="Search…"
        help="Leave empty for no co-advisor."
      />,
    );

    const trigger = screen.getByRole("combobox", { name: /Co-advisor/ });
    expect(trigger).toHaveAttribute("aria-expanded", "false");
    expect(trigger).toHaveTextContent("Search…");
    fireEvent.click(trigger);

    const input = screen.getByRole("combobox", { name: /Co-advisor/ });
    expect(input).toHaveAttribute("aria-expanded", "true");
    expect(input).toHaveFocus();
    expect(screen.getByText("Type to search.")).toBeInTheDocument();

    fireEvent.change(input, { target: { value: "mir" } });
    expect(screen.getByText("Searching…")).toBeInTheDocument();
    await waitFor(() => expect(search).toHaveBeenCalledWith("mir"));

    const option = await screen.findByRole("option", {
      name: /Núria Mirabal/,
    });
    expect(option).toBeInTheDocument();
    expect(screen.getByText("Internal teachers")).toBeInTheDocument();
    expect(screen.getByText("External persons")).toBeInTheDocument();
    expect(screen.getByText("1 of 179")).toBeInTheDocument();
    expect(screen.getByText("1 of 1151")).toBeInTheDocument();
    expect(screen.getByText("Showing 2 of 1330 matches")).toBeInTheDocument();
    expect(input).toHaveAttribute(
      "aria-activedescendant",
      "coadvisor-option-0",
    );

    fireEvent.keyDown(input, { key: "ArrowDown" });
    fireEvent.keyDown(input, { key: "Enter" });
    expect(onChange).toHaveBeenCalledWith(
      expect.objectContaining({ id: "external-1" }),
    );
    expect(
      screen.getByRole("combobox", { name: /Co-advisor/ }),
    ).toHaveAttribute("aria-expanded", "false");
  });

  it("shows empty and error states with retry and clear-search recovery", async () => {
    const onChange = vi.fn();
    const search = vi
      .fn<() => Promise<SearchableResult>>()
      .mockResolvedValueOnce({ items: [], total: 0 })
      .mockRejectedValueOnce(new Error("offline"))
      .mockResolvedValueOnce({ items: [internal], total: 1 });
    renderWithLocale(
      "en",
      <SearchableCombobox
        id="teacher"
        label="Teacher"
        requirement="required"
        value=""
        selectedOption={null}
        onChange={onChange}
        search={search}
        placeholder="Select a teacher"
      />,
    );

    fireEvent.click(screen.getByRole("combobox", { name: /Teacher/ }));
    let input = screen.getByRole("combobox", { name: /Teacher/ });
    fireEvent.change(input, { target: { value: "zzz" } });
    expect(
      await screen.findByText("No matches for “zzz”."),
    ).toBeInTheDocument();
    fireEvent.click(
      screen.getByRole("button", { name: "Clear search" }),
    );
    expect(screen.getByText("Type to search.")).toBeInTheDocument();
    input = screen.getByRole("combobox", { name: /Teacher/ });

    fireEvent.change(input, { target: { value: "mir" } });
    expect(
      await screen.findByText(
        "We couldn’t search right now. Your current selection is kept.",
      ),
    ).toBeInTheDocument();
    fireEvent.click(screen.getByRole("button", { name: "Retry" }));
    expect(
      await screen.findByRole("option", { name: /Núria Mirabal/ }),
    ).toBeInTheDocument();
    expect(search).toHaveBeenCalledTimes(3);
  });

  it("preserves the selected label and clears an optional selection", () => {
    const onChange = vi.fn();
    const selected: SearchableOption = {
      id: "teacher-1",
      label: "Núria Mirabal",
      secondary: "n.mirabal@example.com",
    };
    renderWithLocale(
      "en",
      <SearchableCombobox
        id="selected"
        label="Co-advisor"
        requirement="optional"
        value="teacher-1"
        selectedOption={selected}
        onChange={onChange}
        search={async () => ({ items: [], total: 0 })}
        placeholder="Search…"
      />,
    );
    const trigger = screen.getByRole("combobox", { name: /Co-advisor/ });
    expect(trigger).toHaveTextContent("Núria Mirabal");
    expect(trigger).toHaveTextContent("n.mirabal@example.com");
    fireEvent.click(
      screen.getByRole("button", { name: "Clear selection" }),
    );
    expect(onChange).toHaveBeenCalledWith(null);
  });

  it("closes with Escape and restores focus to the trigger", async () => {
    renderWithLocale(
      "en",
      <SearchableCombobox
        id="escape"
        label="Teacher"
        requirement="required"
        value=""
        selectedOption={null}
        onChange={() => undefined}
        search={async () => ({ items: [], total: 0 })}
        placeholder="Select a teacher"
      />,
    );
    fireEvent.click(screen.getByRole("combobox", { name: /Teacher/ }));
    fireEvent.keyDown(screen.getByRole("combobox", { name: /Teacher/ }), {
      key: "Escape",
    });
    await waitFor(() =>
      expect(
        screen.getByRole("combobox", { name: /Teacher/ }),
      ).toHaveFocus(),
    );
  });
});
