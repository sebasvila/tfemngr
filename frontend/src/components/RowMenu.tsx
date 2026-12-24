import {
  useEffect,
  useId,
  useLayoutEffect,
  useRef,
  useState,
  type KeyboardEvent,
  type MouseEvent,
  type ReactNode,
} from "react";
import { createPortal } from "react-dom";

import { Icon } from "./Icon";

type MenuPosition = {
  top: number;
  left: number;
};

function focusableItems(panel: HTMLDivElement | null): HTMLElement[] {
  if (!panel) return [];
  return Array.from(
    panel.querySelectorAll<HTMLElement>("button:not([disabled]), a[href]"),
  );
}

/**
 * Row overflow menu. The panel is portalled to the body so table overflow and
 * scroll containers cannot clip it or change the table's height.
 */
export function RowMenu({
  label,
  tooltip,
  children,
}: {
  /** Accessible name for the trigger, usually "More actions for …". */
  label: string;
  /** Visible concise tooltip for the icon-only trigger. */
  tooltip?: string;
  children: ReactNode;
}) {
  const panelId = useId();
  const [open, setOpen] = useState(false);
  const [position, setPosition] = useState<MenuPosition | null>(null);
  const triggerRef = useRef<HTMLButtonElement>(null);
  const panelRef = useRef<HTMLDivElement>(null);

  useEffect(() => {
    if (!open) {
      setPosition(null);
      return;
    }

    const close = () => setOpen(false);
    const onPointerDown = (event: PointerEvent) => {
      const target = event.target as Node;
      if (
        panelRef.current?.contains(target) ||
        triggerRef.current?.contains(target)
      ) {
        return;
      }
      close();
    };
    const onKeyDown = (event: globalThis.KeyboardEvent) => {
      if (event.key !== "Escape") return;
      event.preventDefault();
      close();
      triggerRef.current?.focus();
    };
    const onViewportChange = () => close();

    document.addEventListener("pointerdown", onPointerDown);
    document.addEventListener("keydown", onKeyDown);
    window.addEventListener("resize", onViewportChange);
    window.addEventListener("scroll", onViewportChange, true);
    const first = focusableItems(panelRef.current)[0] ?? panelRef.current;
    first?.focus();

    return () => {
      document.removeEventListener("pointerdown", onPointerDown);
      document.removeEventListener("keydown", onKeyDown);
      window.removeEventListener("resize", onViewportChange);
      window.removeEventListener("scroll", onViewportChange, true);
    };
  }, [open]);

  useLayoutEffect(() => {
    if (!open || !triggerRef.current || !panelRef.current) return;
    const trigger = triggerRef.current.getBoundingClientRect();
    const panel = panelRef.current.getBoundingClientRect();
    let top = trigger.bottom + 4;
    if (
      top + panel.height > window.innerHeight - 8 &&
      trigger.top - panel.height - 4 >= 8
    ) {
      top = trigger.top - panel.height - 4;
    }
    const left = Math.max(
      8,
      Math.min(
        trigger.right - panel.width,
        window.innerWidth - panel.width - 8,
      ),
    );
    setPosition({ top, left });
  }, [open]);

  function onPanelClick(event: MouseEvent<HTMLDivElement>) {
    if ((event.target as HTMLElement).closest("button, a")) {
      setOpen(false);
    }
  }

  function onPanelKeyDown(event: KeyboardEvent<HTMLDivElement>) {
    if (event.key === "Escape") {
      event.preventDefault();
      setOpen(false);
      triggerRef.current?.focus();
      return;
    }
    if (
      event.key !== "ArrowDown" &&
      event.key !== "ArrowUp" &&
      event.key !== "Home" &&
      event.key !== "End"
    ) {
      return;
    }
    const items = focusableItems(panelRef.current);
    if (items.length === 0) return;
    event.preventDefault();
    const current = items.indexOf(document.activeElement as HTMLElement);
    let next = current;
    if (event.key === "ArrowDown") next = (current + 1) % items.length;
    if (event.key === "ArrowUp") {
      next = (current - 1 + items.length) % items.length;
    }
    if (event.key === "Home") next = 0;
    if (event.key === "End") next = items.length - 1;
    items[next]?.focus();
  }

  return (
    <div className="row-menu">
      <button
        ref={triggerRef}
        className="row-menu-trigger"
        type="button"
        aria-label={label}
        title={tooltip}
        aria-expanded={open}
        aria-controls={panelId}
        onClick={() => setOpen((value) => !value)}
      >
        <Icon name="ellipsis" />
      </button>
      {open
        ? createPortal(
            <div
              ref={panelRef}
              id={panelId}
              className="row-menu-panel"
              role="group"
              aria-label={label}
              tabIndex={-1}
              style={{
                top: position?.top ?? -9999,
                left: position?.left ?? -9999,
                visibility: position ? "visible" : "hidden",
              }}
              onClick={onPanelClick}
              onKeyDown={onPanelKeyDown}
            >
              {children}
            </div>,
            document.body,
          )
        : null}
    </div>
  );
}
