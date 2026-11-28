import type { ReactNode } from "react";

import { CountChip } from "./CountChip";

/** Renders a title and its count on one line, never in the header's right margin. */
export function TitleWithCount({
  children,
  count,
  className,
}: {
  children: ReactNode;
  count?: number;
  className?: string;
}) {
  return (
    <div className={`title-with-count${className ? ` ${className}` : ""}`}>
      {children}
      {count !== undefined ? <CountChip count={count} /> : null}
    </div>
  );
}
