import { useEffect, useState } from "react";
import { useLocation } from "react-router-dom";

import { Icon } from "./Icon";
import { useI18n } from "../i18n";
import type { Locale } from "../i18n/resources";

export function LocaleSwitcher() {
  const { locale, setLocale, t } = useI18n();
  const location = useLocation();
  const [error, setError] = useState<string | null>(null);
  const [busy, setBusy] = useState(false);

  useEffect(() => {
    setError(null);
  }, [location.pathname]);

  useEffect(() => {
    if (!error) {
      return;
    }
    const timer = window.setTimeout(() => setError(null), 8000);
    return () => window.clearTimeout(timer);
  }, [error]);

  async function onChange(next: Locale) {
    setBusy(true);
    setError(null);
    try {
      await setLocale(next);
    } catch {
      setError(t("language.changeFailed"));
    } finally {
      setBusy(false);
    }
  }

  return (
    <div className="locale-switcher">
      <select
        aria-label={t("language.label")}
        value={locale}
        disabled={busy}
        onChange={(event) => void onChange(event.target.value as Locale)}
      >
        <option value="ca">{t("language.ca")}</option>
        <option value="en">{t("language.en")}</option>
      </select>
      {error ? (
        <span className="locale-error" role="alert">
          <span>{error}</span>
          <button
            type="button"
            className="locale-error-dismiss"
            aria-label={t("common.close")}
            title={t("common.close")}
            onClick={() => setError(null)}
          >
            <Icon name="close" size="xs" />
          </button>
        </span>
      ) : null}
    </div>
  );
}
