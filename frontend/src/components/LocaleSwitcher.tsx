import { useState } from "react";

import { useI18n } from "../i18n";
import type { Locale } from "../i18n/resources";

export function LocaleSwitcher() {
  const { locale, setLocale, t } = useI18n();
  const [error, setError] = useState<string | null>(null);
  const [busy, setBusy] = useState(false);

  async function onChange(next: Locale) {
    setBusy(true);
    setError(null);
    try {
      await setLocale(next);
    } catch {
      setError(t("problem.INTERNAL_ERROR"));
    } finally {
      setBusy(false);
    }
  }

  return (
    <label className="locale-switcher">
      <span className="visually-hidden">{t("language.label")}</span>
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
          {error}
        </span>
      ) : null}
    </label>
  );
}
