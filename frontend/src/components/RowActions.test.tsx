import { fireEvent, render, screen, waitFor } from "@testing-library/react";
import { afterEach, describe, expect, it } from "vitest";

import { RowActions, type RowAction } from "./RowActions";
import { setViewportWidth } from "../test/matchMedia";

function action(name: string): RowAction {
  return {
    key: name,
    node: (
      <button type="button" className="button button-small button-secondary">
        {name}
      </button>
    ),
  };
}

describe("RowActions", () => {
  afterEach(() => setViewportWidth(1024));

  it("renders one or two actions directly at any width", () => {
    setViewportWidth(390);
    render(
      <RowActions label="More actions for Report" actions={[action("Edit")]} />,
    );

    expect(screen.getByRole("button", { name: "Edit" })).toBeInTheDocument();
    expect(
      screen.queryByLabelText("More actions for Report"),
    ).not.toBeInTheDocument();
  });

  it("keeps a trailing detail control outside the overflow decision", () => {
    setViewportWidth(1440);
    render(
      <RowActions
        label="More actions for Report"
        actions={[action("Edit")]}
        trailing={<button type="button">Details</button>}
      />,
    );

    expect(screen.getByRole("button", { name: "Details" })).toBeInTheDocument();
  });

  it("keeps three actions inline in panel layout", () => {
    setViewportWidth(900);
    render(
      <RowActions
        label="More actions for Report"
        actions={[action("Edit"), action("Open"), action("Remove")]}
        inlineFrom={1200}
      />,
    );

    expect(screen.getByRole("button", { name: "Edit" })).toBeInTheDocument();
    expect(screen.getByRole("button", { name: "Open" })).toBeInTheDocument();
    expect(screen.getByRole("button", { name: "Remove" })).toBeInTheDocument();
  });

  it("uses the overflow menu for three actions below the wide-table breakpoint", () => {
    setViewportWidth(1100);
    render(
      <RowActions
        label="More actions for Report"
        actions={[action("Edit"), action("Open"), action("Remove")]}
        inlineFrom={1200}
      />,
    );

    expect(
      screen.queryByRole("button", { name: "Edit" }),
    ).not.toBeInTheDocument();
    expect(
      screen.getByLabelText("More actions for Report"),
    ).toBeInTheDocument();
  });

  it("renders three actions directly once the table is wide enough", () => {
    setViewportWidth(1440);
    render(
      <RowActions
        label="More actions for Report"
        actions={[action("Edit"), action("Open"), action("Remove")]}
        inlineFrom={1200}
      />,
    );

    expect(screen.getByRole("button", { name: "Edit" })).toBeInTheDocument();
    expect(screen.getByRole("button", { name: "Open" })).toBeInTheDocument();
    expect(screen.getByRole("button", { name: "Remove" })).toBeInTheDocument();
    expect(
      screen.queryByLabelText("More actions for Report"),
    ).not.toBeInTheDocument();
  });

  it("can wait for a wider table for larger action sets", () => {
    const breakpoints = { 3: 1300, 4: 1440 };

    setViewportWidth(1300);
    const three = render(
      <RowActions
        label="More actions for Three"
        actions={[action("Edit"), action("Open"), action("Remove")]}
        inlineFrom={breakpoints}
      />,
    );
    expect(screen.getByRole("button", { name: "Edit" })).toBeInTheDocument();
    three.unmount();

    render(
      <RowActions
        label="More actions for Four"
        actions={[
          action("Edit"),
          action("Open"),
          action("Remove"),
          action("Archive"),
        ]}
        inlineFrom={breakpoints}
      />,
    );
    expect(
      screen.queryByRole("button", { name: "Edit" }),
    ).not.toBeInTheDocument();
    expect(screen.getByLabelText("More actions for Four")).toBeInTheDocument();
  });

  it("keeps action counts without a breakpoint in the menu", () => {
    setViewportWidth(1600);
    render(
      <RowActions
        label="More actions for Five"
        actions={[
          action("Edit"),
          action("Open"),
          action("Remove"),
          action("Archive"),
          action("Copy"),
        ]}
        inlineFrom={{ 3: 1300, 4: 1440 }}
      />,
    );

    expect(
      screen.queryByRole("button", { name: "Edit" }),
    ).not.toBeInTheDocument();
    expect(screen.getByLabelText("More actions for Five")).toBeInTheDocument();
  });
});

describe("RowMenu", () => {
  afterEach(() => setViewportWidth(1024));

  function renderMenu() {
    setViewportWidth(1100);
    return render(
      <div>
        <RowActions
          label="More actions for Report"
          actions={[action("Edit"), action("Open"), action("Remove")]}
          inlineFrom={1200}
        />
      </div>,
    );
  }

  it("opens a portalled menu and focuses the first action", async () => {
    renderMenu();
    fireEvent.click(screen.getByLabelText("More actions for Report"));

    const menu = await screen.findByRole("group", {
      name: "More actions for Report",
    });
    expect(menu.parentElement).toBe(document.body);
    await waitFor(() =>
      expect(screen.getByRole("button", { name: "Edit" })).toHaveFocus(),
    );
    expect(
      screen.getByRole("button", { name: "More actions for Report" }),
    ).toHaveAttribute("aria-expanded", "true");
  });

  it("closes on Escape and returns focus to the trigger", async () => {
    renderMenu();
    const trigger = screen.getByLabelText("More actions for Report");
    fireEvent.click(trigger);
    await screen.findByRole("group", { name: "More actions for Report" });

    fireEvent.keyDown(document, { key: "Escape" });

    await waitFor(() =>
      expect(
        screen.queryByRole("group", { name: "More actions for Report" }),
      ).not.toBeInTheDocument(),
    );
    expect(trigger).toHaveFocus();
    expect(trigger).toHaveAttribute("aria-expanded", "false");
  });

  it("closes after choosing a menu action", async () => {
    renderMenu();
    fireEvent.click(screen.getByLabelText("More actions for Report"));
    await screen.findByRole("group", { name: "More actions for Report" });

    fireEvent.click(screen.getByRole("button", { name: "Open" }));

    await waitFor(() =>
      expect(
        screen.queryByRole("group", { name: "More actions for Report" }),
      ).not.toBeInTheDocument(),
    );
  });

  it("closes when the pointer goes outside the menu", async () => {
    renderMenu();
    fireEvent.click(screen.getByLabelText("More actions for Report"));
    await screen.findByRole("group", { name: "More actions for Report" });

    fireEvent.pointerDown(document.body);

    await waitFor(() =>
      expect(
        screen.queryByRole("group", { name: "More actions for Report" }),
      ).not.toBeInTheDocument(),
    );
  });

  it("moves focus with the arrow keys", async () => {
    renderMenu();
    fireEvent.click(screen.getByLabelText("More actions for Report"));
    const edit = await screen.findByRole("button", { name: "Edit" });
    await waitFor(() => expect(edit).toHaveFocus());

    fireEvent.keyDown(screen.getByRole("group"), { key: "ArrowDown" });

    expect(screen.getByRole("button", { name: "Open" })).toHaveFocus();
  });
});
