import type { FormEventHandler } from "react";

import { SelectField } from "../../components/SelectField";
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
      <SelectField
        label={t("directory.relationship")}
        value={relationshipFilter}
        onChange={(event) =>
          onRelationshipFilterChange(event.target.value as PersonRelationship | "")
        }
        options={[
          { value: "", label: t("directory.allRelationships") },
          ...(Object.keys(RELATIONSHIP_KEYS) as PersonRelationship[]).map((value) => ({
            value,
            label: t(RELATIONSHIP_KEYS[value]),
          })),
        ]}
      />
      <SelectField
        label={t("directory.accessHeader")}
        value={stateFilter}
        onChange={(event) => onStateFilterChange(event.target.value as AccessState | "")}
        options={[
          { value: "", label: t("directory.allStates") },
          ...(Object.keys(STATE_KEYS) as AccessState[]).map((value) => ({
            value,
            label: t(STATE_KEYS[value]),
          })),
        ]}
      />
      <button className="button button-secondary" type="submit">
        {t("common.apply")}
      </button>
    </form>
  );
}
