import { readFileSync } from "node:fs";

import { fireEvent, render, screen } from "@testing-library/react";
import { useRef, useState } from "react";
import { describe, expect, it } from "vitest";

import { useDialogFocus } from "./useDialogFocus";

function DrawerHarness() {
  const [open, setOpen] = useState(false);
  const containerRef = useRef<HTMLDivElement>(null);
  const triggerRef = useRef<HTMLButtonElement>(null);
  useDialogFocus({
    active: open,
    containerRef,
    onClose: () => setOpen(false),
    triggerRef,
  });
  return (
    <div>
      <button ref={triggerRef} type="button" onClick={() => setOpen(true)}>
        Open drawer
      </button>
      {open ? (
        <div ref={containerRef} role="dialog" aria-label="Test drawer">
          <button type="button">First action</button>
          <button type="button">Second action</button>
        </div>
      ) : null}
    </div>
  );
}

describe("useDialogFocus", () => {
  it("focuses the first control, traps Tab, and returns focus on Escape", () => {
    render(<DrawerHarness />);
    const trigger = screen.getByRole("button", { name: "Open drawer" });
    fireEvent.click(trigger);

    const first = screen.getByRole("button", { name: "First action" });
    const second = screen.getByRole("button", { name: "Second action" });
    expect(first).toHaveFocus();

    fireEvent.keyDown(second, { key: "Tab" });
    expect(first).toHaveFocus();

    fireEvent.keyDown(first, { key: "Tab", shiftKey: true });
    expect(second).toHaveFocus();

    fireEvent.keyDown(second, { key: "Escape" });
    expect(screen.queryByRole("dialog")).not.toBeInTheDocument();
    expect(trigger).toHaveFocus();
  });

  it("keeps interface text at or above 11 px", () => {
    const css = readFileSync(`${process.cwd()}/src/styles.css`, "utf8");
    expect(css).not.toMatch(/font-size: \.(?:5\d|6[0-7])\d*rem/);
    expect(css).toMatch(/@media \(max-width: 760px\)[\s\S]*font-size: 16px/);
  });

  it("uses one 3 px focus ring, with a light variant on the dark rail", () => {
    const css = readFileSync(`${process.cwd()}/src/styles.css`, "utf8");
    expect(css).toMatch(/--focus-ring: var\(--clay\)/);
    expect(css).toMatch(/outline: 3px solid var\(--focus-ring\)/);
    expect(css).toMatch(/outline-offset: 3px/);
    expect(css).not.toContain("#f59e0b");
    expect(css).toMatch(/\.app-sidebar \{[\s\S]*?--focus-ring: var\(--paper\)/);
  });
});
