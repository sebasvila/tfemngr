import { render, screen } from "@testing-library/react";
import { describe, expect, it } from "vitest";

import { MarkdownText } from "./MarkdownText";
import { markdownExcerpt } from "./markdown";

describe("MarkdownText", () => {
  it("renders the restricted markdown subset safely", () => {
    render(
      <MarkdownText
        source={
          "A **bold** and *italic* abstract with `code`.\n\n- first\n- second\n\n[Reference](https://example.com)"
        }
      />,
    );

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

  it("drops raw HTML and unsafe links", () => {
    render(
      <MarkdownText
        source={'<script>alert("x")</script>\n\n[Unsafe](javascript:alert(1))'}
      />,
    );

    expect(screen.queryByText(/alert/)).not.toBeInTheDocument();
    expect(screen.getByText("Unsafe").closest("a")?.getAttribute("href")).not.toBe(
      "javascript:alert(1)",
    );
  });

  it("creates a readable excerpt from markdown source", () => {
    expect(
      markdownExcerpt("**Bold** and [link](https://example.com)\n\n- item"),
    ).toBe("Bold and link item");
  });
});
