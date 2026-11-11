import { lazy, Suspense } from "react";

import { markdownExcerpt } from "./markdown";

const MarkdownRenderer = lazy(() =>
  import("./MarkdownRenderer").then((module) => ({
    default: module.MarkdownRenderer,
  })),
);
const MathMarkdownText = lazy(() => import("./MathMarkdownText"));

const INLINE_MATH = /(?<!\$)\$(?!\$)(?:\\.|[^$\n])+\$(?!\$)/;

function hasInlineMath(source: string): boolean {
  return INLINE_MATH.test(source);
}

function MarkdownFallback({
  source,
  className,
}: {
  source: string;
  className: string;
}) {
  return (
    <div
      className={`markdown-body ${className}`.trim()}
      aria-busy="true"
    >
      <p>{markdownExcerpt(source)}</p>
    </div>
  );
}

export function MarkdownText({
  source,
  className = "",
}: {
  source: string;
  className?: string;
}) {
  if (!hasInlineMath(source)) {
    return (
      <Suspense
        fallback={<MarkdownFallback source={source} className={className} />}
      >
        <MarkdownRenderer source={source} className={className} />
      </Suspense>
    );
  }
  return (
    <Suspense
      fallback={<MarkdownFallback source={source} className={className} />}
    >
      <MathMarkdownText source={source} className={className} />
    </Suspense>
  );
}
