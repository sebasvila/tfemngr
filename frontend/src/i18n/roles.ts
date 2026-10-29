import type { Role } from "../auth/session";
import type { TranslationKey } from "./resources";

export const ROLE_LABEL_KEYS: Record<Role, TranslationKey> = {
  SUPERUSER: "role.SUPERUSER.label",
  CLERK_ADMIN: "role.CLERK_ADMIN.label",
  CLERK_PLAIN: "role.CLERK_PLAIN.label",
  VICEDEAN: "role.VICEDEAN.label",
  TEACHER: "role.TEACHER.label",
  DEGREE_COORDINATOR: "role.DEGREE_COORDINATOR.label",
  STUDENT: "role.STUDENT.label",
};

export const ROLE_DESCRIPTION_KEYS: Record<Role, TranslationKey> = {
  SUPERUSER: "role.SUPERUSER.description",
  CLERK_ADMIN: "role.CLERK_ADMIN.description",
  CLERK_PLAIN: "role.CLERK_PLAIN.description",
  VICEDEAN: "role.VICEDEAN.description",
  TEACHER: "role.TEACHER.description",
  DEGREE_COORDINATOR: "role.DEGREE_COORDINATOR.description",
  STUDENT: "role.STUDENT.description",
};
