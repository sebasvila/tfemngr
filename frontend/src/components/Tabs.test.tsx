import { fireEvent, render, screen, within } from "@testing-library/react";
import { useState } from "react";
import { describe, expect, it } from "vitest";

import { Tabs } from "./Tabs";
import { tabPanelProps } from "./tabIds";

type Value = "one" | "two" | "three";

function Harness({
  variant = "page",
}: {
  variant?: "page" | "drawer" | "switcher";
}) {
  const [value, setValue] = useState<Value>("one");
  return (
    <>
      <Tabs
        id="example"
        label="Example tabs"
        value={value}
        onChange={setValue}
        variant={variant}
        items={[
          { value: "one", label: "One" },
          { value: "two", label: "Two" },
          { value: "three", label: "Three" },
        ]}
      />
      <div {...tabPanelProps("example", value)}>Panel {value}</div>
    </>
  );
}

describe("Tabs", () => {
  it("exposes one roving tab stop and points every tab at the active panel", () => {
    render(<Harness />);

    const tablist = screen.getByRole("tablist", { name: "Example tabs" });
    expect(tablist).toHaveAttribute("aria-orientation", "horizontal");
    const tabs = within(tablist).getAllByRole("tab");
    expect(tabs.map((tab) => tab.getAttribute("aria-selected"))).toEqual([
      "true",
      "false",
      "false",
    ]);
    expect(tabs.map((tab) => tab.getAttribute("tabindex"))).toEqual([
      "0",
      "-1",
      "-1",
    ]);
    expect(tabs[0]).toHaveAttribute("aria-controls", "example-panel");
    expect(screen.getByRole("tabpanel")).toHaveAttribute("id", "example-panel");
    expect(screen.getByRole("tabpanel")).toHaveAttribute(
      "aria-labelledby",
      "example-tab-one",
    );

    fireEvent.click(screen.getByRole("tab", { name: "Three" }));
    expect(screen.getByRole("tab", { name: "Three" })).toHaveAttribute(
      "aria-selected",
      "true",
    );
    expect(screen.getByRole("tabpanel")).toHaveAttribute(
      "aria-labelledby",
      "example-tab-three",
    );
  });

  it("moves selection and focus with arrows, Home and End", () => {
    render(<Harness />);

    const one = screen.getByRole("tab", { name: "One" });
    const two = screen.getByRole("tab", { name: "Two" });
    const three = screen.getByRole("tab", { name: "Three" });
    one.focus();

    fireEvent.keyDown(one, { key: "ArrowRight" });
    expect(two).toHaveAttribute("aria-selected", "true");
    expect(two).toHaveFocus();
    expect(screen.getByRole("tabpanel")).toHaveAttribute(
      "aria-labelledby",
      "example-tab-two",
    );

    fireEvent.keyDown(two, { key: "End" });
    expect(three).toHaveAttribute("aria-selected", "true");
    expect(three).toHaveFocus();

    fireEvent.keyDown(three, { key: "ArrowRight" });
    expect(one).toHaveAttribute("aria-selected", "true");
    expect(one).toHaveFocus();

    fireEvent.keyDown(one, { key: "ArrowLeft" });
    expect(three).toHaveAttribute("aria-selected", "true");
    expect(three).toHaveFocus();

    fireEvent.keyDown(three, { key: "Home" });
    expect(one).toHaveAttribute("aria-selected", "true");
    expect(one).toHaveFocus();
  });

  it("applies the page, drawer and switcher variants", () => {
    const { rerender } = render(<Harness variant="drawer" />);
    expect(screen.getByRole("tablist")).toHaveClass("drawer-tabs");
    expect(screen.getByRole("tab", { name: "One" })).toHaveClass("drawer-tab");

    rerender(<Harness variant="switcher" />);
    expect(screen.getByRole("tablist")).toHaveClass("workspace-switcher");
    expect(screen.getByRole("tab", { name: "One" })).not.toHaveClass(
      "drawer-tab",
    );

    rerender(<Harness variant="page" />);
    expect(screen.getByRole("tablist")).toHaveClass("tab-row");
    expect(screen.getByRole("tab", { name: "One" })).toHaveClass("tab-link");
  });
});
