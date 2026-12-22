import { useRef, useState } from "react";

import { ConfirmDialog } from "../../components/ConfirmDialog";
import { FieldLabel } from "../../components/FieldRequirement";
import { useDialogFocus } from "../../components/useDialogFocus";
import { useI18n } from "../../i18n";
import {
  REASON_KEYS,
  type DirectoryAccountAction,
  type DirectoryPerson,
  type DisabledReason,
} from "./directoryRules";

type TemporaryPassword = {
  email: string;
  password: string;
};

type TemporaryPasswordDialogProps = {
  temporaryPassword: TemporaryPassword;
  onClose: () => void;
};

function TemporaryPasswordDialog({
  temporaryPassword,
  onClose,
}: TemporaryPasswordDialogProps) {
  const { t } = useI18n();
  const [copyState, setCopyState] = useState<"idle" | "copied" | "failed">(
    "idle",
  );
  const inputRef = useRef<HTMLInputElement>(null);
  const containerRef = useRef<HTMLElement>(null);

  function close() {
    setCopyState("idle");
    onClose();
  }

  useDialogFocus({
    active: true,
    containerRef,
    onClose: close,
  });

  async function copy() {
    try {
      if (!navigator.clipboard?.writeText) {
        throw new Error("clipboard unavailable");
      }
      await navigator.clipboard.writeText(temporaryPassword.password);
      setCopyState("copied");
    } catch {
      setCopyState("failed");
      inputRef.current?.focus();
      inputRef.current?.select();
    }
  }

  return (
    <div className="drawer-layer dialog-layer is-open">
      <div className="dialog-backdrop" aria-hidden="true" />
      <aside
        ref={containerRef}
        className="dialog temporary-password-dialog"
        role="dialog"
        aria-modal="true"
        aria-labelledby="temporary-password-title"
        aria-describedby="temporary-password-help"
      >
        <div className="drawer-head">
          <div>
            <p className="panel-kicker">{t("directory.tempPasswordKicker")}</p>
            <h2 id="temporary-password-title">
              {t("directory.tempPasswordTitle")}
            </h2>
            <p id="temporary-password-help">
              {t("directory.tempPasswordBody", {
                email: temporaryPassword.email,
              })}
            </p>
          </div>
          <span className="status-badge status-badge-pending">
            {t("directory.shownOnce")}
          </span>
        </div>
        <div className="dialog-body">
          <div className="temporary-password-value">
            <input
              ref={inputRef}
              className="token-password-input"
              aria-label={t("directory.tempPasswordTitle")}
              value={temporaryPassword.password}
              readOnly
              onFocus={(event) => event.currentTarget.select()}
            />
            <button
              className="button button-secondary"
              type="button"
              autoFocus
              onClick={() => void copy()}
            >
              {copyState === "copied"
                ? t("directory.copied")
                : t("directory.copyPassword")}
            </button>
          </div>
          {copyState === "failed" ? (
            <p className="field-error" role="alert">
              {t("directory.copyPasswordFailed")}
            </p>
          ) : null}
          <p className="field-help">{t("directory.tempPasswordNotice")}</p>
        </div>
        <div className="drawer-foot">
          <button
            className="button button-secondary"
            type="button"
            onClick={close}
          >
            {t("common.close")}
          </button>
        </div>
      </aside>
    </div>
  );
}

type DirectoryAccountDialogsProps = {
  busy: boolean;
  disableTarget: DirectoryPerson | null;
  disableReason: DisabledReason;
  onDisableReasonChange: (reason: DisabledReason) => void;
  onCancelDisable: () => void;
  onConfirmDisable: () => void;
  accountAction: DirectoryAccountAction | null;
  onCancelAccountAction: () => void;
  onConfirmAccountAction: () => void;
  temporaryPassword: TemporaryPassword | null;
  onCloseTemporaryPassword: () => void;
};

export function DirectoryAccountDialogs({
  busy,
  disableTarget,
  disableReason,
  onDisableReasonChange,
  onCancelDisable,
  onConfirmDisable,
  accountAction,
  onCancelAccountAction,
  onConfirmAccountAction,
  temporaryPassword,
  onCloseTemporaryPassword,
}: DirectoryAccountDialogsProps) {
  const { t } = useI18n();
  return (
    <>
      {disableTarget ? (
        <ConfirmDialog
          kicker={t("directory.accessActions")}
          title={t("directory.disableAccessTitle", {
            name: disableTarget.display_name,
          })}
          description={t("directory.disableAccessHelp")}
          confirmLabel={t("directory.disableAccess")}
          busy={busy}
          onCancel={onCancelDisable}
          onConfirm={onConfirmDisable}
        >
          <label>
            <FieldLabel label={t("directory.disableReason")} requirement="required" />
            <select
              required
              aria-required="true"
              value={disableReason}
              onChange={(event) =>
                onDisableReasonChange(event.target.value as DisabledReason)
              }
            >
              {(Object.keys(REASON_KEYS) as DisabledReason[]).map((reason) => (
                <option value={reason} key={reason}>
                  {t(REASON_KEYS[reason])}
                </option>
              ))}
            </select>
          </label>
        </ConfirmDialog>
      ) : null}

      {accountAction ? (
        <ConfirmDialog
          kicker={t("directory.accessActions")}
          title={
            accountAction.kind === "resetMfa"
              ? t("directory.confirmResetMfaTitle", {
                  name: accountAction.person.display_name,
                })
              : t("directory.confirmTempPasswordTitle", {
                  name: accountAction.person.display_name,
                })
          }
          description={
            accountAction.kind === "resetMfa"
              ? t("directory.confirmResetMfaBody")
              : t("directory.confirmTempPasswordBody")
          }
          confirmLabel={
            accountAction.kind === "resetMfa"
              ? t("adminUsers.resetMfa")
              : t("directory.confirmTempPassword")
          }
          busy={busy}
          onCancel={onCancelAccountAction}
          onConfirm={onConfirmAccountAction}
        />
      ) : null}

      {temporaryPassword ? (
        <TemporaryPasswordDialog
          key={temporaryPassword.password}
          temporaryPassword={temporaryPassword}
          onClose={onCloseTemporaryPassword}
        />
      ) : null}
    </>
  );
}
