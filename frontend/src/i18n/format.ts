import type { Locale } from "./resources";

export const SCHOOL_TIMEZONE = "Europe/Andorra";

const INTL_LOCALES: Record<Locale, string> = {
  ca: "ca-ES",
  en: "en-GB",
};

export function intlLocale(locale: Locale): string {
  return INTL_LOCALES[locale];
}

export function formatSchoolDate(value: string, locale: Locale): string {
  return new Intl.DateTimeFormat(intlLocale(locale), {
    dateStyle: "medium",
    timeZone: SCHOOL_TIMEZONE,
  }).format(new Date(`${value}T12:00:00Z`));
}

export function formatSchoolDateTime(value: string, locale: Locale): string {
  return new Intl.DateTimeFormat(intlLocale(locale), {
    dateStyle: "medium",
    timeStyle: "short",
    timeZone: SCHOOL_TIMEZONE,
  }).format(new Date(value));
}

export function formatSchoolTime(value: string, locale: Locale): string {
  return new Intl.DateTimeFormat(intlLocale(locale), {
    dateStyle: "medium",
    timeStyle: "long",
    timeZone: SCHOOL_TIMEZONE,
  }).format(new Date(value));
}
