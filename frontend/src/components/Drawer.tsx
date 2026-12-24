import {
  type FormEventHandler,
  type ReactNode,
  type RefObject,
  useEffect,
  useRef,
} from "react";

import { Icon } from "./Icon";
import { useI18n } from "../i18n";
import { useDialogFocus } from "./useDialogFocus";

type DrawerProps = {
  titleId: string;
  title: ReactNode;
  kicker?: ReactNode;
  description?: ReactNode;
  onClose: () => void;
  children: ReactNode;
  footer?: ReactNode;
  beforeForm?: ReactNode;
  onSubmit?: FormEventHandler<HTMLFormElement>;
  wide?: boolean;
  side?: "left" | "right";
  bodyClassName?: string;
  initialFocusRef?: RefObject<HTMLElement | null>;
  triggerRef?: RefObject<HTMLElement | null>;
};

export function Drawer({
  titleId,
  title,
  kicker,
  description,
  onClose,
  children,
  footer,
  beforeForm,
  onSubmit,
  wide = false,
  side = "right",
  bodyClassName = "form-stack",
  initialFocusRef,
  triggerRef,
}: DrawerProps) {
  const { t } = useI18n();
  const containerRef = useRef<HTMLElement>(null);
  useDialogFocus({
    active: true,
    containerRef,
    onClose,
    initialFocusRef,
    triggerRef,
  });

  useEffect(() => {
    const bodyOverflow = document.body.style.overflow;
    const htmlOverflow = document.documentElement.style.overflow;
    document.body.style.overflow = "hidden";
    document.documentElement.style.overflow = "hidden";
    return () => {
      document.body.style.overflow = bodyOverflow;
      document.documentElement.style.overflow = htmlOverflow;
    };
  }, []);

  const body = (
    <div className={`drawer-body${bodyClassName ? ` ${bodyClassName}` : ""}`}>
      {children}
    </div>
  );

  const foot = footer ? <div className="drawer-foot">{footer}</div> : null;

  const content = onSubmit ? (
    <>
      {beforeForm}
      <form className="drawer-form" onSubmit={onSubmit}>
        {body}
        {foot}
      </form>
    </>
  ) : (
    <>
      {beforeForm}
      {body}
      {foot}
    </>
  );

  return (
    <div className={`drawer-layer is-open is-${side}`}>
      <div className="drawer-scrim" aria-hidden="true" onClick={onClose} />
      <section
        ref={containerRef}
        className={`drawer${wide ? " drawer-wide" : ""}`}
        role="dialog"
        aria-modal="true"
        aria-labelledby={titleId}
      >
        <header className="drawer-head">
          <div>
            {kicker ? <p className="panel-kicker">{kicker}</p> : null}
            <h2 id={titleId}>{title}</h2>
            {typeof description === "string" ? <p>{description}</p> : description}
          </div>
          <button
            className="drawer-close"
            type="button"
            onClick={onClose}
            aria-label={t("common.close")}
            title={t("common.close")}
          >
            <Icon name="close" size="md" />
          </button>
        </header>
        {content}
      </section>
    </div>
  );
}
