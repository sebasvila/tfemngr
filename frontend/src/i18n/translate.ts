import {
  resources,
  type Locale,
  type TranslationKey,
  type TranslationParams,
} from "./resources";

const LOCALE_STORAGE_KEY = "tfemngr.locale";

function isLocale(value: string | null): value is Locale {
  return value === "ca" || value === "en";
}

export function storedLocale(): Locale {
  if (typeof window === "undefined") {
    return "ca";
  }
  const value = window.localStorage.getItem(LOCALE_STORAGE_KEY);
  return isLocale(value) ? value : "ca";
}

export function storeLocale(locale: Locale): void {
  if (typeof window !== "undefined") {
    window.localStorage.setItem(LOCALE_STORAGE_KEY, locale);
  }
}

export function translate(
  locale: Locale,
  key: TranslationKey,
  params?: TranslationParams,
): string {
  const template = resources[locale][key] ?? resources.en[key] ?? key;
  if (!params) {
    return template;
  }
  return template.replace(/\{\{(\w+)\}\}/g, (_, name: string) =>
    Object.hasOwn(params, name) ? String(params[name]) : `{{${name}}}`,
  );
}
