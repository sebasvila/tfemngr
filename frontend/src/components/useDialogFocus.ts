import { type RefObject, useEffect, useRef } from "react";

const FOCUSABLE =
  'a[href], button:not([disabled]), input:not([disabled]), select:not([disabled]), textarea:not([disabled]), [tabindex]:not([tabindex="-1"])';

/**
 * Keeps keyboard focus inside an open drawer or menu.
 *
 * Focus moves to the first control, Tab and Shift+Tab wrap inside the
 * container, Escape closes only this layer, and focus returns to the control
 * that opened it. The scrim stays out of the tab order.
 */
export function useDialogFocus({
  active,
  containerRef,
  onClose,
  initialFocusRef,
  triggerRef,
}: {
  active: boolean;
  containerRef: RefObject<HTMLElement | null>;
  onClose: () => void;
  initialFocusRef?: RefObject<HTMLElement | null>;
  /** The control that opened the layer, when it is known reliably. */
  triggerRef?: RefObject<HTMLElement | null>;
}): void {
  const onCloseRef = useRef(onClose);
  useEffect(() => {
    onCloseRef.current = onClose;
  }, [onClose]);

  useEffect(() => {
    if (!active) return;
    const container = containerRef.current;
    if (!container) return;
    const node: HTMLElement = container;
    const trigger =
      triggerRef?.current ??
      (document.activeElement instanceof HTMLElement ? document.activeElement : null);
    const focusables = () => Array.from(node.querySelectorAll<HTMLElement>(FOCUSABLE));
    const first = initialFocusRef?.current ?? focusables()[0] ?? node;
    if (first === node && !node.hasAttribute("tabindex")) {
      node.setAttribute("tabindex", "-1");
    }
    first.focus();

    function handleKeyDown(event: KeyboardEvent) {
      if (event.key === "Escape") {
        // Close only this layer, so an underlying drawer or the mobile menu
        // stays open when a confirmation follows it.
        event.stopPropagation();
        onCloseRef.current();
        return;
      }
      if (event.key !== "Tab") return;
      const items = focusables();
      if (items.length === 0) {
        event.preventDefault();
        node.focus();
        return;
      }
      const firstItem = items[0];
      const lastItem = items[items.length - 1];
      if (event.shiftKey && document.activeElement === firstItem) {
        event.preventDefault();
        lastItem.focus();
      } else if (!event.shiftKey && document.activeElement === lastItem) {
        event.preventDefault();
        firstItem.focus();
      }
    }

    node.addEventListener("keydown", handleKeyDown);
    return () => {
      node.removeEventListener("keydown", handleKeyDown);
      if (trigger?.isConnected) trigger.focus();
    };
  }, [active, containerRef, initialFocusRef, triggerRef]);
}
