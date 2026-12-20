import type { ApiProblem } from "../api/client";
import { isTranslationKey, type TranslationKey, type TranslationParams } from "./resources";

export type Translate = (key: TranslationKey, params?: TranslationParams) => string;

const FIELD_LABEL_KEYS: Record<string, TranslationKey> = {
  login_id: "field.login_id",
  first_name: "field.first_name",
  last_name: "field.last_name",
  name: "field.name",
  email: "field.email",
  id_card_number: "field.id_card_number",
  registrar_user_id: "field.registrar_user_id",
  degree_id: "field.degree_id",
  degree_ids: "field.degree_ids",
  area_ids: "field.area_ids",
  user_id: "field.user_id",
  password: "field.password",
  new_password: "field.new_password",
  current_password: "field.current_password",
  token: "field.token",
  code: "field.code",
  status: "field.status",
  version: "field.version",
  full_time: "field.full_time",
  organisation: "field.organisation",
  notes: "field.notes",
  starts_on: "field.starts_on",
  ends_on: "field.ends_on",
  enrolment_opens_at: "field.enrolment_opens_at",
  enrolment_closes_at: "field.enrolment_closes_at",
  inscription_deadline: "field.inscription_deadline",
  defence_starts_on: "field.defence_starts_on",
  defence_ends_on: "field.defence_ends_on",
  submission_deadline: "field.submission_deadline",
  academic_year_id: "field.academic_year_id",
  term_id: "field.term_id",
  sequence: "field.sequence",
  kind: "field.kind",
  role: "field.role",
  manuscript: "field.manuscript",
  auxiliary: "field.auxiliary",
  expected_active_version_id: "field.expected_active_version_id",
  expected_version: "field.expected_version",
  expected_attempt_version: "field.expected_attempt_version",
  reason_category: "field.reason_category",
  reason: "field.reason",
  content: "field.content",
  check_type: "field.check_type",
  outcome: "field.outcome",
  scores: "field.scores",
  dimension_id: "field.dimension_id",
  score: "field.score",
  files: "field.files",
  private_notice: "field.private_notice",
  checks: "field.checks",
  evaluation: "field.evaluation",
};

const FIELD_MESSAGE_KEYS: Record<string, TranslationKey> = {
  "This field is required.": "fieldError.required",
  "This field is required and cannot be cleared.": "fieldError.requiredCannotClear",
  "Field required": "fieldError.required",
  "String should have at least 1 character": "fieldError.required",
  "Input should be a valid email address": "fieldError.emailInvalid",
  "Choose a password you have not used for this account.": "fieldError.passwordReused",
  "Combine at least three of upper case, lower case, digits, and symbols.":
    "fieldError.passwordClasses",
  "This password is too common; choose a unique passphrase.": "fieldError.passwordCommon",
  "Enter a user ID.": "fieldError.userIdRequired",
  "Enter first name and surname.": "fieldError.nameRequired",
  "Enter a first name.": "fieldError.firstNameRequired",
  "Enter a surname.": "fieldError.lastNameRequired",
  "Enter an email address.": "fieldError.emailRequired",
  "Select at least one degree.": "fieldError.degreeRequired",
  "Select active degrees only.": "fieldError.degreeActive",
  "Remove degree scopes for a global role.": "fieldError.globalRoleScope",
  "One or more knowledge areas do not exist.": "fieldError.areasMissing",
  "One or more degrees do not exist.": "fieldError.degreesMissing",
  "The degree does not exist.": "fieldError.degreeMissing",
  "The linked account does not exist.": "fieldError.accountMissing",
  "A disabled account cannot be linked to a person.": "fieldError.accountDisabled",
  "The profile email must match the linked account email.": "fieldError.accountEmailMismatch",
  "The profile ID card must match the account.": "fieldError.idCardMismatch",
  "The end date must be after the start date.": "fieldError.endAfterStart",
  "The term dates must fall inside the academic year.": "fieldError.termInsideYear",
  "The enrolment window must close after it opens.": "fieldError.enrolmentCloseAfterOpen",
  "The enrolment window must start inside the academic year.":
    "fieldError.enrolmentStartInsideYear",
  "The enrolment window must end inside the academic year.":
    "fieldError.enrolmentEndInsideYear",
  "The inscription deadline must fall inside the term.": "fieldError.inscriptionInsideTerm",
  "The defence period must end on or after it starts.": "fieldError.defenceEndAfterStart",
  "The defence period must fall inside the term.": "fieldError.defenceInsideTerm",
  "The submission deadline must fall inside the term.": "fieldError.submissionInsideTerm",
  "The submission deadline cannot be after the defence period starts.":
    "fieldError.submissionBeforeDefence",
};

function normalizedField(field: string): string {
  const parts = field.split(".").filter(Boolean);
  return parts.at(-1) ?? field;
}

function fieldLabel(t: Translate, field: string): string {
  const normalized = normalizedField(field);
  const key = FIELD_LABEL_KEYS[normalized];
  return key ? t(key) : t("field.other", { field: normalized });
}

function dynamicMessage(t: Translate, message: string): string | null {
  const minimum = /^Use at least (\d+) characters\.$/.exec(message);
  if (minimum) {
    return t("fieldError.passwordMin", { count: minimum[1] });
  }
  const maximum = /^Use no more than (\d+) characters\.$/.exec(message);
  if (maximum) {
    return t("fieldError.passwordMax", { count: maximum[1] });
  }
  const area = /^Knowledge area (.+) is disabled\.$/.exec(message);
  if (area) {
    return t("fieldError.areaDisabled", { code: area[1] });
  }
  const degree = /^Degree (.+) is disabled\.$/.exec(message);
  if (degree) {
    return t("fieldError.degreeDisabled", { code: degree[1] });
  }
  const yearTerm = /^The academic year must contain term (.+)\.$/.exec(message);
  if (yearTerm) {
    return t("fieldError.yearContainsTerm", { code: yearTerm[1] });
  }
  const yearEnrolment =
    /^The academic year must contain the enrolment window of term (.+)\.$/.exec(message);
  if (yearEnrolment) {
    return t("fieldError.yearContainsEnrolment", { code: yearEnrolment[1] });
  }
  const yearCall = /^The academic year must contain defence call (.+)\.$/.exec(message);
  if (yearCall) {
    return t("fieldError.yearContainsCall", { code: yearCall[1] });
  }
  const termCall = /^The term must contain defence call (.+)\.$/.exec(message);
  if (termCall) {
    return t("fieldError.termContainsCall", { code: termCall[1] });
  }
  const termDeadline = /^The term must contain the deadline for defence call (.+)\.$/.exec(message);
  if (termDeadline) {
    return t("fieldError.termContainsDeadline", { code: termDeadline[1] });
  }
  return null;
}

export function localizedFieldMessage(t: Translate, message: string): string {
  return dynamicMessage(t, message) ?? (FIELD_MESSAGE_KEYS[message] ? t(FIELD_MESSAGE_KEYS[message]) : t("fieldError.invalid"));
}

export function localizedFieldError(t: Translate, field: string, message: string): string {
  return t("fieldError.withLabel", {
    field: fieldLabel(t, field),
    message: localizedFieldMessage(t, message),
  });
}

export function localizedProblemMessage(t: Translate, problem: ApiProblem): string {
  const key = `problem.${problem.code}`;
  return isTranslationKey(key) ? t(key) : t("problem.UNKNOWN");
}
