import {
  type KeyboardEvent,
  type ReactNode,
  useRef,
} from "react";

import { tabId } from "./tabIds";

export type TabItem<T extends string> = {
  value: T;
  label: ReactNode;
};

type TabsProps<T extends string> = {
  /** Base id for the tab elements. */
  id: string;
  label: string;
  value: T;
  onChange: (value: T) => void;
  items: readonly TabItem<T>[];
  /** The controlled panel. Defaults to `<id>-panel`. */
  panelId?: string;
  variant?: "page" | "drawer" | "switcher";
};

const VARIANTS = {
  page: { list: "tab-row", tab: "tab-link" },
  drawer: { list: "drawer-tabs", tab: "drawer-tab" },
  switcher: { list: "workspace-switcher", tab: "" },
} as const;

/**
 * A controlled tablist with one tab stop and standard keyboard navigation.
 *
 * The caller renders a single tabpanel and keeps its `aria-labelledby`
 * pointing at the active tab. That works with conditional content, where the
 * inactive panels are intentionally not mounted.
 */
export function Tabs<T extends string>({
  id,
  label,
  value,
  onChange,
  items,
  panelId = `${id}-panel`,
  variant = "page",
}: TabsProps<T>) {
  const styles = VARIANTS[variant];
  const tabRefs = useRef(new Map<T, HTMLButtonElement>());

  function handleKeyDown(event: KeyboardEvent<HTMLDivElement>) {
    if (items.length === 0) return;
    const current = items.findIndex((item) => item.value === value);
    if (current === -1) return;

    let next: number;
    switch (event.key) {
      case "ArrowRight":
        next = (current + 1) % items.length;
        break;
      case "ArrowLeft":
        next = (current - 1 + items.length) % items.length;
        break;
      case "Home":
        next = 0;
        break;
      case "End":
        next = items.length - 1;
        break;
      default:
        return;
    }

    event.preventDefault();
    const item = items[next];
    if (item.value !== value) onChange(item.value);
    tabRefs.current.get(item.value)?.focus();
  }

  return (
    <div
      className={styles.list}
      role="tablist"
      aria-label={label}
      aria-orientation="horizontal"
      onKeyDown={handleKeyDown}
    >
      {items.map((item) => {
        const selected = item.value === value;
        const className = styles.tab
          ? `${styles.tab}${selected ? " is-active" : ""}`
          : undefined;
        return (
          <button
            key={item.value}
            ref={(node) => {
              if (node) {
                tabRefs.current.set(item.value, node);
              } else {
                tabRefs.current.delete(item.value);
              }
            }}
            id={tabId(id, item.value)}
            className={className}
            type="button"
            role="tab"
            aria-selected={selected}
            aria-controls={panelId}
            tabIndex={selected ? 0 : -1}
            onClick={() => onChange(item.value)}
          >
            {item.label}
          </button>
        );
      })}
    </div>
  );
}
