import { fireEvent, render, screen } from "@testing-library/react";
import { describe, expect, it, vi } from "vitest";

import { I18nContext, type I18nContextValue } from "../i18n/I18nContext";
import { translate } from "../i18n/translate";
import { Drawer } from "./Drawer";

function englishContext(): I18nContextValue {
  return {
    locale: "en",
    setLocale: vi.fn(async () => undefined),
    t: (key, params) => translate("en", key, params),
  };
}

describe("Drawer", () => {
  it("moves focus inside, closes on Escape and restores body scrolling", () => {
    const onClose = vi.fn();
    const { unmount } = render(
      <I18nContext.Provider value={englishContext()}>
        <Drawer titleId="drawer-title" title="Example" onClose={onClose}>
          <label>
            <span>Name</span>
            <input />
          </label>
        </Drawer>
      </I18nContext.Provider>,
    );

    expect(screen.getByRole("dialog", { name: "Example" })).toBeInTheDocument();
    expect(screen.getByRole("button", { name: "Close" })).toHaveFocus();
    expect(document.body.style.overflow).toBe("hidden");
    expect(document.documentElement.style.overflow).toBe("hidden");

    fireEvent.keyDown(screen.getByRole("dialog"), { key: "Escape" });
    expect(onClose).toHaveBeenCalledTimes(1);

    unmount();
    expect(document.body.style.overflow).toBe("");
    expect(document.documentElement.style.overflow).toBe("");
  });

  it("can open from the left", () => {
    render(
      <I18nContext.Provider value={englishContext()}>
        <Drawer
          titleId="drawer-title"
          title="Offer"
          side="left"
          onClose={() => undefined}
        >
          <p>Detail</p>
        </Drawer>
      </I18nContext.Provider>,
    );

    expect(
      screen.getByRole("dialog", { name: "Offer" }).parentElement,
    ).toHaveClass("is-left");
  });

  it("keeps beforeForm controls outside the submitted form", () => {
    render(
      <I18nContext.Provider value={englishContext()}>
        <Drawer
          titleId="drawer-title"
          title="Create"
          onClose={() => undefined}
          onSubmit={(event) => event.preventDefault()}
          beforeForm={<button type="button">Tab</button>}
          footer={<button type="submit">Create</button>}
        >
          <input aria-label="Value" />
        </Drawer>
      </I18nContext.Provider>,
    );

    expect(screen.getByRole("button", { name: "Tab" }).closest("form")).toBeNull();
    expect(screen.getByRole("button", { name: "Create" }).closest("form")).not.toBeNull();
  });

  it("renders form controls and the footer inside a form", () => {
    const { container } = render(
      <I18nContext.Provider value={englishContext()}>
        <Drawer
          titleId="drawer-title"
          title="Edit"
          onClose={() => undefined}
          onSubmit={(event) => event.preventDefault()}
          footer={<button type="submit">Save</button>}
        >
          <input aria-label="Value" />
        </Drawer>
      </I18nContext.Provider>,
    );

    expect(container.querySelector("form.drawer-form")).toBeInTheDocument();
    expect(screen.getByRole("button", { name: "Save" })).toHaveAttribute(
      "type",
      "submit",
    );
  });
});
