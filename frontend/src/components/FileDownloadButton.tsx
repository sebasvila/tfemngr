import { useState } from "react";

import { useI18n } from "../i18n";

export function FileDownloadButton({
  onDownload,
  label,
  ariaLabel,
  className = "button button-secondary button-small",
}: {
  onDownload: () => Promise<void>;
  label?: string;
  ariaLabel?: string;
  className?: string;
}) {
  const { t } = useI18n();
  const [busy, setBusy] = useState(false);
  const [failed, setFailed] = useState(false);

  async function handleDownload() {
    setBusy(true);
    setFailed(false);
    try {
      await onDownload();
    } catch {
      setFailed(true);
    } finally {
      setBusy(false);
    }
  }

  return (
    <span className="file-download-control">
      <button
        type="button"
        className={className}
        aria-label={ariaLabel}
        disabled={busy}
        onClick={() => void handleDownload()}
      >
        {busy ? t("p35.common.downloading") : (label ?? t("p35.common.download"))}
      </button>
      {failed ? (
        <span className="inline-error" role="alert">
          {t("p35.common.downloadFailed")}
        </span>
      ) : null}
    </span>
  );
}
