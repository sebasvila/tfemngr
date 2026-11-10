import { type KeyboardEvent, type ReactNode, useEffect, useId, useRef } from "react";

import { useI18n } from "../i18n";

const FOCUSABLE =
  'a[href], button:not([disabled]), input:not([disabled]), select:not([disabled]), textarea:not([disabled]), [tabindex]:not([tabindex="-1"])';

type ConfirmDialogProps = {
  title: string;
  /** What will happen, stated as consequences the user can weigh. */
  description: string;
  confirmLabel: string;
  onConfirm: () => void;
  onCancel: () => void;
  kicker?: string;
  /** `danger` for destructive actions; `primary` for commitments that are not destructive. */
  tone?: "danger" | "primary";
  busy?: boolean;
  /** Extra inputs the action needs, such as a reason. */
  children?: ReactNode;
};

/**
 * Asks before an action that cannot be undone or that commits the user.
 *
 * Focus starts on Cancel, stays inside the dialog, and returns to the control
 * that opened it. Escape, the scrim, and Cancel all dismiss it unless the
 * action is already running.
 */
export function ConfirmDialog({
  title,
  description,
  confirmLabel,
  onConfirm,
  onCancel,
  kicker,
  tone = "danger",
  busy = false,
  children,
}: ConfirmDialogProps) {
  const { t } = useI18n();
  const titleId = useId();
  const descriptionId = useId();
  const dialogRef = useRef<HTMLElement>(null);
  const cancelRef = useRef<HTMLButtonElement>(null);

  useEffect(() => {
    const trigger = document.activeElement instanceof HTMLElement ? document.activeElement : null;
    cancelRef.current?.focus();
    return () => {
      if (trigger?.isConnected) trigger.focus();
    };
  }, []);

  function cancel() {
    if (!busy) onCancel();
  }

  function onKeyDown(event: KeyboardEvent<HTMLElement>) {
    if (event.key === "Escape") {
      // Keep an underlying drawer open: only this dialog is dismissed.
      event.stopPropagation();
      cancel();
      return;
    }
    if (event.key !== "Tab") return;
    const focusable = Array.from(
      dialogRef.current?.querySelectorAll<HTMLElement>(FOCUSABLE) ?? [],
    );
    if (focusable.length === 0) {
      event.preventDefault();
      return;
    }
    const first = focusable[0];
    const last = focusable[focusable.length - 1];
    if (event.shiftKey && document.activeElement === first) {
      event.preventDefault();
      last.focus();
    } else if (!event.shiftKey && document.activeElement === last) {
      event.preventDefault();
      first.focus();
    }
  }

  return (
    <div className="drawer-layer dialog-layer is-open">
      <div className="drawer-scrim" aria-hidden="true" onClick={cancel} />
      <section
        ref={dialogRef}
        className="dialog"
        role="alertdialog"
        aria-modal="true"
        aria-labelledby={titleId}
        aria-describedby={descriptionId}
        tabIndex={-1}
        onKeyDown={onKeyDown}
      >
        <div className="drawer-head">
          <div>
            {kicker ? <p className="panel-kicker">{kicker}</p> : null}
            <h2 id={titleId}>{title}</h2>
            <p id={descriptionId}>{description}</p>
          </div>
        </div>
        {children ? <div className="dialog-body">{children}</div> : null}
        <div className="drawer-foot">
          <button
            ref={cancelRef}
            className="button button-secondary"
            type="button"
            onClick={cancel}
            disabled={busy}
          >
            {t("common.cancel")}
          </button>
          <button
            className={tone === "danger" ? "button button-danger" : "button"}
            type="button"
            onClick={onConfirm}
            disabled={busy}
          >
            {busy ? t("common.working") : confirmLabel}
          </button>
        </div>
      </section>
    </div>
  );
}
