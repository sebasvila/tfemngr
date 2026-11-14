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

function useMediaQuery(query: string | null): boolean {
  const [matches, setMatches] = useState(() => {
    if (
      !query ||
      typeof window === "undefined" ||
      typeof window.matchMedia !== "function"
    ) {
      return false;
    }
    return window.matchMedia(query).matches;
  });

  useEffect(() => {
    if (
      !query ||
      typeof window === "undefined" ||
      typeof window.matchMedia !== "function"
    ) {
      return;
    }
    const media = window.matchMedia(query);
    const update = () => setMatches(media.matches);
    update();
    media.addEventListener("change", update);
    return () => media.removeEventListener("change", update);
  }, [query]);

  return query ? matches : false;
}

/**
 * Viewport width required before a given number of actions renders inline.
 * Counts without an entry always use the row menu.
 */
export type RowActionBreakpoints = Partial<Record<number, number>>;

/**
 * Render row actions directly when they are few or the row is a panel, and use
 * the overflow popover only when a wide table still cannot fit the action set.
 */
export function RowActions({
  label,
  actions,
  notes = [],
  trailing,
  inlineFrom = 1100,
}: {
  label: string;
  actions: RowAction[];
  notes?: RowActionNote[];
  /** A direct icon or link that stays outside the overflow menu. */
  trailing?: ReactNode;
  /**
   * Viewport width at which three or more actions render inline. Pass one
   * number for every action count, or a map so wider action sets can wait for
   * more table space. A count missing from the map always uses the menu.
   */
  inlineFrom?: number | RowActionBreakpoints;
}) {
  const panelLayout = useMediaQuery(PANEL_QUERY);
  const actionBreakpoint =
    typeof inlineFrom === "number"
      ? inlineFrom
      : inlineFrom[actions.length];
  const wideTable = useMediaQuery(
    actionBreakpoint === undefined
      ? null
      : `(min-width: ${actionBreakpoint}px)`,
  );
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
      {trailing}
    </div>
  );
}
