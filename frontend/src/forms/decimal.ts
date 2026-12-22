export type DecimalFailure = "required" | "format" | "decimals" | "range";

export type DecimalParseResult =
  | { ok: true; value: number; normalized: string }
  | { ok: false; error: DecimalFailure };

const DECIMAL_PATTERN = /^[+-]?(?:\d+(?:[.,]\d*)?|[.,]\d+)$/;

/**
 * Parse a user-entered decimal regardless of whether the keyboard or locale
 * produces a dot or a comma. API payloads always receive the dot form.
 */
export function parseDecimalInput(raw: string): DecimalParseResult {
  const trimmed = raw.trim();
  if (!trimmed) return { ok: false, error: "required" };
  if (!DECIMAL_PATTERN.test(trimmed)) return { ok: false, error: "format" };
  const separatorIndex = trimmed.search(/[.,]/);
  const decimalPart =
    separatorIndex >= 0 ? trimmed.slice(separatorIndex + 1) : "";
  if (decimalPart.length > 2) return { ok: false, error: "decimals" };
  let normalized = trimmed.replace(",", ".");
  if (normalized.endsWith(".")) normalized = normalized.slice(0, -1);
  if (normalized.startsWith(".")) normalized = `0${normalized}`;
  if (normalized.startsWith("+.")) normalized = `+0${normalized.slice(1)}`;
  if (normalized.startsWith("-.")) normalized = `-0${normalized.slice(1)}`;
  const value = Number(normalized);
  if (!Number.isFinite(value)) return { ok: false, error: "format" };
  return { ok: true, value, normalized };
}
