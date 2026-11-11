import { english } from "./messages/en";
import { catalan as catalanMessages } from "./messages/ca";

export { english };

export type TranslationKey = keyof typeof english;

export const catalan: Record<TranslationKey, string> = catalanMessages;

export const resources = {
  ca: catalan,
  en: english,
} as const;

export type Locale = keyof typeof resources;
export type TranslationParams = Record<string, string | number>;

export function isTranslationKey(value: string): value is TranslationKey {
  return Object.hasOwn(english, value);
}
