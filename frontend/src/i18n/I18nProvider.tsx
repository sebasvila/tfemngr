import { useCallback, useEffect, useMemo, useRef, useState } from "react";
import type { ReactNode } from "react";

import { ApiRequestError, api, isApiProblem } from "../api/client";
import { useAuth } from "../auth/session";
import { I18nContext, type I18nContextValue } from "./I18nContext";
import { storeLocale, storedLocale, translate } from "./translate";
import type { Locale, TranslationKey, TranslationParams } from "./resources";

export function I18nProvider({ children }: { children: ReactNode }) {
  const { session, setSession } = useAuth();
  const [locale, setLocaleState] = useState<Locale>(storedLocale);
  const localeRef = useRef(locale);
  const localeRequestRef = useRef(0);

  useEffect(() => {
    localeRef.current = locale;
    document.documentElement.lang = locale;
    storeLocale(locale);
  }, [locale]);

  const serverLocale = session?.user.locale;
  useEffect(() => {
    if (serverLocale && serverLocale !== localeRef.current) {
      localeRef.current = serverLocale;
      setLocaleState(serverLocale);
    }
  }, [serverLocale]);

  const setLocale = useCallback(
    async (next: Locale) => {
      if (next === localeRef.current) {
        return;
      }
      const previous = localeRef.current;
      const requestId = ++localeRequestRef.current;
      localeRef.current = next;
      setLocaleState(next);
      if (!session) {
        return;
      }
      const { data, error, response } = await api.PATCH("/api/v1/auth/preferences", {
        body: { locale: next },
      });
      if (requestId !== localeRequestRef.current) {
        return;
      }
      if (!data) {
        localeRef.current = previous;
        setLocaleState(previous);
        throw new ApiRequestError(
          response.status,
          isApiProblem(error) ? error : undefined,
        );
      }
      setSession(data);
    },
    [session, setSession],
  );

  const t = useCallback(
    (key: TranslationKey, params?: TranslationParams) =>
      translate(locale, key, params),
    [locale],
  );

  const value = useMemo<I18nContextValue>(
    () => ({ locale, setLocale, t }),
    [locale, setLocale, t],
  );

  return <I18nContext.Provider value={value}>{children}</I18nContext.Provider>;
}
