import { render, screen, within } from "@testing-library/react";
import { describe, expect, it } from "vitest";

import { TitleWithCount } from "./TitleWithCount";

describe("TitleWithCount", () => {
  it("renders the count beside the title in one wrapper", () => {
    render(
      <TitleWithCount count={3}>
        <h2>Committee runs</h2>
      </TitleWithCount>,
    );

    const heading = screen.getByRole("heading", { name: "Committee runs" });
    const line = heading.closest(".title-with-count");
    expect(line).not.toBeNull();
    expect(within(line as HTMLElement).getByText("3")).toHaveClass(
      "count-chip",
    );
  });

  it("omits the chip when the count is not available", () => {
    const { container } = render(
      <TitleWithCount>
        <h2>Committee runs</h2>
      </TitleWithCount>,
    );

    expect(container.querySelector(".count-chip")).not.toBeInTheDocument();
  });
});
