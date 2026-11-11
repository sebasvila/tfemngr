import { render, screen } from "@testing-library/react";
import { describe, expect, it } from "vitest";

import { CountChip } from "./CountChip";

describe("CountChip", () => {
  it("renders a neutral circular count", () => {
    render(<CountChip count={3} />);

    expect(screen.getByText("3")).toHaveClass("count-chip");
  });
});
