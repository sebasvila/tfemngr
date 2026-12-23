export const TEXT_LIMITS = {
  code: 32,
  reference: 80,
  line: 140,
  paragraph: 320,
  page: 2500,
  file: 255,
} as const;

export type TextLimitCategory = keyof typeof TEXT_LIMITS;

export const CODE_MAX_CHARS = TEXT_LIMITS.code;
export const REFERENCE_MAX_CHARS = TEXT_LIMITS.reference;
export const LINE_MAX_CHARS = TEXT_LIMITS.line;
export const PARAGRAPH_MAX_CHARS = TEXT_LIMITS.paragraph;
export const PAGE_MAX_CHARS = TEXT_LIMITS.page;
export const FILE_MAX_CHARS = TEXT_LIMITS.file;

export const EMAIL_MAX_CHARS = PARAGRAPH_MAX_CHARS;
export const ACCESS_REASON_MIN_CHARS = 3;
export const CONFIDENTIALITY_JUSTIFICATION_MIN_CHARS = 10;

export const CHECK_NOTES_MAX_CHARS = PARAGRAPH_MAX_CHARS;
export const EXCEPTIONAL_REASON_MAX_CHARS = PARAGRAPH_MAX_CHARS;
export const PRIVATE_NOTICE_MAX_CHARS = PAGE_MAX_CHARS;
