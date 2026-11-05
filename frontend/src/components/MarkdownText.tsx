import { lazy, Suspense } from "react";

import { MarkdownRenderer } from "./MarkdownRenderer";

const MathMarkdownText = lazy(() => import("./MathMarkdownText"));

const INLINE_MATH = /(?<!\$)\$(?!\$)(?:\\.|[^$\n])+\$(?!\$)/;

function hasInlineMath(source: string): boolean {
  return INLINE_MATH.test(source);
}

export function MarkdownText({
  source,
  className = "",
}: {
  source: string;
  className?: string;
}) {
  if (!hasInlineMath(source)) {
    return <MarkdownRenderer source={source} className={className} />;
  }
  return (
    <Suspense fallback={<MarkdownRenderer source={source} className={className} />}>
      <MathMarkdownText source={source} className={className} />
    </Suspense>
  );
}
