import type { Locale } from "./resources";

export const SCHOOL_TIMEZONE = "Europe/Madrid";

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

export function formatSchoolWeekdayDate(value: string, locale: Locale): string {
  return new Intl.DateTimeFormat(intlLocale(locale), {
    weekday: "short",
    day: "numeric",
    month: "short",
    year: "numeric",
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

export function formatClock(value: string): string {
  return value.slice(0, 5);
}

export function formatSchoolTime(value: string, locale: Locale): string {
  return new Intl.DateTimeFormat(intlLocale(locale), {
    dateStyle: "medium",
    timeStyle: "long",
    timeZone: SCHOOL_TIMEZONE,
  }).format(new Date(value));
}

export function formatDecimal(
  value: string | number,
  locale: Locale,
  fractionDigits = 2,
): string {
  const numeric =
    typeof value === "number" ? value : Number.parseFloat(value);
  if (!Number.isFinite(numeric)) return String(value);
  return new Intl.NumberFormat(intlLocale(locale), {
    minimumFractionDigits: fractionDigits,
    maximumFractionDigits: fractionDigits,
    useGrouping: false,
  }).format(numeric);
}
