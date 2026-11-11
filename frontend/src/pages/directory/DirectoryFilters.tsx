import type { FormEventHandler } from "react";

import { useI18n } from "../../i18n";
import {
  RELATIONSHIP_KEYS,
  STATE_KEYS,
  type AccessState,
  type PersonRelationship,
} from "./directoryRules";

type DirectoryFiltersProps = {
  searchInput: string;
  relationshipFilter: PersonRelationship | "";
  stateFilter: AccessState | "";
  onSearchInputChange: (value: string) => void;
  onRelationshipFilterChange: (value: PersonRelationship | "") => void;
  onStateFilterChange: (value: AccessState | "") => void;
  onSubmit: FormEventHandler<HTMLFormElement>;
};

export function DirectoryFilters({
  searchInput,
  relationshipFilter,
  stateFilter,
  onSearchInputChange,
  onRelationshipFilterChange,
  onStateFilterChange,
  onSubmit,
}: DirectoryFiltersProps) {
  const { t } = useI18n();
  return (
    <form className="filter-row directory-filter-row" onSubmit={onSubmit}>
      <label>
        <span>{t("common.search")}</span>
        <input
          value={searchInput}
          placeholder={t("directory.searchPlaceholder")}
          onChange={(event) => onSearchInputChange(event.target.value)}
        />
      </label>
      <label>
        <span>{t("directory.relationship")}</span>
        <select
          value={relationshipFilter}
          onChange={(event) =>
            onRelationshipFilterChange(
              event.target.value as PersonRelationship | "",
            )
          }
        >
          <option value="">{t("directory.allRelationships")}</option>
          {(Object.keys(RELATIONSHIP_KEYS) as PersonRelationship[]).map(
            (value) => (
              <option value={value} key={value}>
                {t(RELATIONSHIP_KEYS[value])}
              </option>
            ),
          )}
        </select>
      </label>
      <label>
        <span>{t("directory.accessHeader")}</span>
        <select
          value={stateFilter}
          onChange={(event) =>
            onStateFilterChange(event.target.value as AccessState | "")
          }
        >
          <option value="">{t("directory.allStates")}</option>
          {(Object.keys(STATE_KEYS) as AccessState[]).map((value) => (
            <option value={value} key={value}>
              {t(STATE_KEYS[value])}
            </option>
          ))}
        </select>
      </label>
      <button className="button button-secondary" type="submit">
        {t("common.apply")}
      </button>
    </form>
  );
}
