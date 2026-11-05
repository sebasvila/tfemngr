import "katex/dist/katex.min.css";

import rehypeKatex from "rehype-katex";
import remarkMath from "remark-math";

import { MarkdownRenderer } from "./MarkdownRenderer";

const MATH_ALLOWED_ELEMENTS = [
  "p",
  "br",
  "strong",
  "em",
  "ul",
  "ol",
  "li",
  "a",
  "code",
  "span",
  "math",
  "semantics",
  "annotation",
  "annotation-xml",
  "mrow",
  "mi",
  "mo",
  "mn",
  "msup",
  "msub",
  "msubsup",
  "mfrac",
  "msqrt",
  "mroot",
  "mtext",
  "mspace",
  "mtable",
  "mtr",
  "mtd",
  "munder",
  "mover",
  "munderover",
  "menclose",
  "mpadded",
  "mphantom",
  "merror",
  "mstyle",
  "mglyph",
  "maction",
];

type MarkdownNode = {
  type: string;
  value?: string;
  children?: MarkdownNode[];
  data?: unknown;
};

function remarkInlineMathOnly() {
  return (tree: unknown) => {
    const walk = (node: MarkdownNode) => {
      if (node.type === "math") {
        const value = node.value ?? "";
        node.type = "paragraph";
        node.value = undefined;
        node.data = undefined;
        node.children = [{ type: "text", value: `$$${value}$$` }];
        return;
      }
      node.children?.forEach(walk);
    };
    walk(tree as MarkdownNode);
  };
}

export default function MathMarkdownText({
  source,
  className,
}: {
  source: string;
  className?: string;
}) {
  return (
    <MarkdownRenderer
      source={source}
      className={className}
      allowedElements={MATH_ALLOWED_ELEMENTS}
      remarkPlugins={[remarkMath, remarkInlineMathOnly]}
      rehypePlugins={[
        [
          rehypeKatex,
          {
            throwOnError: false,
            trust: false,
            strict: "ignore",
          },
        ],
      ]}
    />
  );
}
