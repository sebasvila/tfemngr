import type { ReactNode } from "react";

/**
 * Row overflow menu. Destructive row actions live here so they are not
 * one click away from the row's normal actions.
 */
export function RowMenu({
  label,
  children,
}: {
  /** Accessible name for the trigger, usually "More actions for …". */
  label: string;
  children: ReactNode;
}) {
  return (
    <details className="row-menu">
      <summary aria-label={label}>···</summary>
      <div className="row-menu-panel">{children}</div>
    </details>
  );
}
