import { SCHOOL_TIMEZONE } from "../i18n";
import type { TranslationKey } from "../i18n/resources";

const GREETING_KEYS = {
  morning: "home.greetingMorning",
  afternoon: "home.greetingAfternoon",
  evening: "home.greetingEvening",
} as const;

/** Catalan varies the greeting by school time; English stays neutral. */
export function greetingKey(
  locale: "ca" | "en",
  now: Date = new Date(),
): TranslationKey {
  if (locale === "en") return "home.greeting";
  const hour = Number(
    new Intl.DateTimeFormat("en-GB", {
      hour: "2-digit",
      hourCycle: "h23",
      timeZone: SCHOOL_TIMEZONE,
    }).format(now),
  );
  if (hour < 12) return GREETING_KEYS.morning;
  if (hour < 20) return GREETING_KEYS.afternoon;
  return GREETING_KEYS.evening;
}
