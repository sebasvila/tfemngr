type MediaListener = (event: MediaQueryListEvent) => void;

type MediaEntry = {
  query: string;
  matches: boolean;
  listeners: Set<MediaListener>;
};

const entries = new Set<MediaEntry>();

function evaluate(query: string): boolean {
  const max = query.match(/max-width:\s*(\d+)px/);
  if (max) return window.innerWidth <= Number(max[1]);
  const min = query.match(/min-width:\s*(\d+)px/);
  if (min) return window.innerWidth >= Number(min[1]);
  return false;
}

function mediaQueryList(query: string): MediaQueryList {
  const entry: MediaEntry = {
    query,
    matches: evaluate(query),
    listeners: new Set(),
  };
  entries.add(entry);

  const list = {
    get matches() {
      return evaluate(query);
    },
    media: query,
    onchange: null,
    addEventListener(type: string, listener: MediaListener) {
      if (type === "change") entry.listeners.add(listener);
    },
    removeEventListener(type: string, listener: MediaListener) {
      if (type === "change") entry.listeners.delete(listener);
    },
    addListener(listener: MediaListener) {
      entry.listeners.add(listener);
    },
    removeListener(listener: MediaListener) {
      entry.listeners.delete(listener);
    },
    dispatchEvent() {
      return true;
    },
  };

  return list as unknown as MediaQueryList;
}

/** Tests run against a browser-like viewport width instead of a fixed mock. */
export function setViewportWidth(width: number) {
  Object.defineProperty(window, "innerWidth", {
    configurable: true,
    writable: true,
    value: width,
  });

  for (const entry of entries) {
    const matches = evaluate(entry.query);
    if (matches === entry.matches) continue;
    entry.matches = matches;
    const event = { matches, media: entry.query } as MediaQueryListEvent;
    for (const listener of entry.listeners) listener(event);
  }
}

/** jsdom has no matchMedia; this keeps the row action policy testable. */
export function installMatchMedia() {
  if (typeof window.matchMedia === "function") return;
  window.matchMedia = mediaQueryList;
}
