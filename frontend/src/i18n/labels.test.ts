import { describe, expect, it } from "vitest";

import {
  CONFIDENTIALITY_REASON_KEYS,
  DEGREE_LEVEL_KEYS,
  HOME_SCOPE_KEYS,
  LANGUAGE_KEYS,
  MODALITY_KEYS,
  REGISTRAR_REASON_KEYS,
  ROLE_DESCRIPTION_KEYS,
  STATUS_KEYS,
  SUPERVISOR_KEYS,
  statusKey,
} from "./labels";
import { isTranslationKey } from "./resources";

const maps = [
  CONFIDENTIALITY_REASON_KEYS,
  DEGREE_LEVEL_KEYS,
  HOME_SCOPE_KEYS,
  LANGUAGE_KEYS,
  MODALITY_KEYS,
  REGISTRAR_REASON_KEYS,
  ROLE_DESCRIPTION_KEYS,
  STATUS_KEYS,
  SUPERVISOR_KEYS,
];

describe("translation label maps", () => {
  it("points every typed label map at an existing translation key", () => {
    for (const map of maps) {
      for (const key of Object.values(map)) {
        expect(isTranslationKey(key)).toBe(true);
      }
    }
  });

  it("resolves known statuses and falls back for unknown values", () => {
    expect(statusKey("PENDING")).toBe("status.PENDING");
    expect(statusKey("DEAD_LETTER")).toBe("status.DEAD_LETTER");
    expect(statusKey("SOMETHING_NEW")).toBe("status.unknown");
  });
});
