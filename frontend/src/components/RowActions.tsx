import { Fragment, type ReactNode, useEffect, useState } from "react";

import { RowMenu } from "./RowMenu";

export type RowAction = {
  key: string;
  node: ReactNode;
};

export type RowActionNote = {
  key: string;
  node: ReactNode;
};

const PANEL_QUERY = "(max-width: 980px)";

function useMediaQuery(query: string): boolean {
  const [matches, setMatches] = useState(() => {
    if (typeof window === "undefined" || typeof window.matchMedia !== "function") {
      return false;
    }
    return window.matchMedia(query).matches;
  });

  useEffect(() => {
    if (typeof window === "undefined" || typeof window.matchMedia !== "function") {
      return;
    }
    const media = window.matchMedia(query);
    const update = () => setMatches(media.matches);
    update();
    media.addEventListener("change", update);
    return () => media.removeEventListener("change", update);
  }, [query]);

  return matches;
}

/**
 * Render row actions directly when they are few or the row is a panel, and use
 * the overflow popover only when a wide table still cannot fit three or more.
 */
export function RowActions({
  label,
  actions,
  notes = [],
  inlineFrom = 1100,
}: {
  label: string;
  actions: RowAction[];
  notes?: RowActionNote[];
  /** Viewport width at which three or more actions render inline. */
  inlineFrom?: number;
}) {
  const panelLayout = useMediaQuery(PANEL_QUERY);
  const wideTable = useMediaQuery(`(min-width: ${inlineFrom}px)`);
  const inline =
    actions.length <= 2 ||
    panelLayout ||
    wideTable;

  return (
    <div className="row-actions">
      {inline ? (
        <>
          {actions.map((action) => (
            <Fragment key={action.key}>{action.node}</Fragment>
          ))}
          {notes.map((note) => (
            <Fragment key={note.key}>{note.node}</Fragment>
          ))}
        </>
      ) : (
        <RowMenu label={label}>
          {actions.map((action) => (
            <Fragment key={action.key}>{action.node}</Fragment>
          ))}
          {notes.map((note) => (
            <Fragment key={note.key}>{note.node}</Fragment>
          ))}
        </RowMenu>
      )}
    </div>
  );
}
