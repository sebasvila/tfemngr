import { render, screen, waitFor } from "@testing-library/react";
import { describe, expect, it } from "vitest";

import { MarkdownText } from "./MarkdownText";
import { markdownExcerpt } from "./markdown";

describe("MarkdownText", () => {
  it("renders the restricted markdown subset safely", async () => {
    render(
      <MarkdownText
        source={
          "A **bold** and *italic* abstract with `code`.\n\n- first\n- second\n\n[Reference](https://example.com)"
        }
      />,
    );

    await screen.findByText("bold");
    expect(screen.getByText("bold").tagName).toBe("STRONG");
    expect(screen.getByText("italic").tagName).toBe("EM");
    expect(screen.getByText("code").tagName).toBe("CODE");
    expect(screen.getByText("first").tagName).toBe("LI");
    expect(screen.getByText("second").tagName).toBe("LI");
    expect(screen.getByRole("link", { name: "Reference" })).toHaveAttribute(
      "href",
      "https://example.com",
    );
    expect(screen.getByRole("link", { name: "Reference" })).toHaveAttribute(
      "rel",
      "noopener noreferrer",
    );
  });

  it("drops raw HTML and unsafe links", async () => {
    render(
      <MarkdownText
        source={'<script>alert("x")</script>\n\n[Unsafe](javascript:alert(1))'}
      />,
    );

    await screen.findByText("Unsafe");
    expect(screen.queryByText(/alert/)).not.toBeInTheDocument();
    expect(screen.getByText("Unsafe").closest("a")?.getAttribute("href")).not.toBe(
      "javascript:alert(1)",
    );
  });

  it("renders inline math through the lazy KaTeX renderer", async () => {
    const { container } = render(<MarkdownText source="Energy is $E=mc^2$." />);

    await waitFor(() => expect(container.querySelector(".katex")).not.toBeNull());
    expect(container.querySelector(".katex-display")).toBeNull();
  });

  it("leaves display math literal when only inline math is supported", async () => {
    const { container } = render(<MarkdownText source={"$$\nx^2\n$$"} />);

    await waitFor(() => expect(container.textContent).toContain("$$"));
    expect(container.querySelector(".katex")).toBeNull();
  });

  it("keeps display math literal when inline math loads the renderer", async () => {
    const { container } = render(
      <MarkdownText source={"Inline $x$.\n\n$$\ny\n$$"} />,
    );

    await waitFor(() => expect(container.querySelector(".katex")).not.toBeNull());
    expect(container.querySelector(".katex-display")).toBeNull();
    expect(container.textContent).toContain("$$");
  });

  it("does not crash on invalid inline math", async () => {
    const { container } = render(<MarkdownText source="$\\frac{1}{$" />);

    await waitFor(() => expect(container.querySelector(".katex-error")).not.toBeNull());
  });

  it("creates a readable excerpt from markdown source", () => {
    expect(
      markdownExcerpt("**Bold** and [link](https://example.com)\n\n- item"),
    ).toBe("Bold and link item");
    expect(markdownExcerpt("Energy is $E=mc^2$.")).toBe("Energy is E=mc^2.");
  });
});
