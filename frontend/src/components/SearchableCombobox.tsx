import {
  useEffect,
  useId,
  useMemo,
  useRef,
  useState,
  type KeyboardEvent,
  type ReactNode,
} from "react";

import {
  FieldLabel,
  type FieldRequirementKind,
} from "./FieldRequirement";
import { useI18n } from "../i18n";
import { Icon } from "./Icon";

export type SearchableOption = {
  id: string;
  label: string;
  secondary?: string | null;
  group?: string;
  meta?: string | null;
};

export type SearchableResult = {
  items: SearchableOption[];
  total: number;
  groupTotals?: Record<string, number>;
};

export type SearchableGroup = {
  key: string;
  label: string;
};

type Props = {
  id?: string;
  label: ReactNode;
  requirement: FieldRequirementKind;
  value: string;
  selectedOption?: SearchableOption | null;
  onChange: (option: SearchableOption | null) => void;
  search: (query: string) => Promise<SearchableResult>;
  groups?: readonly SearchableGroup[];
  placeholder: string;
  searchPlaceholder?: string;
  help?: ReactNode;
  error?: string | null;
  disabled?: boolean;
  allowClear?: boolean;
  minChars?: number;
};

export function SearchableCombobox({
  id,
  label,
  requirement,
  value,
  selectedOption,
  onChange,
  search,
  groups,
  placeholder,
  searchPlaceholder,
  help,
  error,
  disabled = false,
  allowClear = true,
  minChars = 1,
}: Props) {
  const { t } = useI18n();
  const generatedId = useId();
  const fieldId = id ?? generatedId;
  const listboxId = `${fieldId}-listbox`;
  const helpId = help ? `${fieldId}-help` : undefined;
  const errorId = error ? `${fieldId}-error` : undefined;
  const describedBy = [helpId, errorId].filter(Boolean).join(" ") || undefined;

  const [open, setOpen] = useState(false);
  const [query, setQuery] = useState("");
  const [results, setResults] = useState<SearchableOption[]>([]);
  const [total, setTotal] = useState(0);
  const [groupTotals, setGroupTotals] = useState<Record<string, number> | undefined>();
  const [loading, setLoading] = useState(false);
  const [searchError, setSearchError] = useState<Error | null>(null);
  const [activeIndex, setActiveIndex] = useState(-1);
  const [refreshKey, setRefreshKey] = useState(0);

  const containerRef = useRef<HTMLDivElement>(null);
  const triggerRef = useRef<HTMLButtonElement>(null);
  const inputRef = useRef<HTMLInputElement>(null);
  const searchRef = useRef(search);
  searchRef.current = search;
  const requestSeq = useRef(0);
  const wasOpen = useRef(false);

  const shownSelected = selectedOption && selectedOption.id === value
    ? selectedOption
    : value
      ? { id: value, label: value }
      : null;

  const flattenedResults = useMemo(() => {
    if (!groups || groups.length === 0) return results;
    const ordered: SearchableOption[] = [];
    for (const group of groups) {
      ordered.push(...results.filter((item) => item.group === group.key));
    }
    for (const item of results) {
      if (!groups.some((group) => group.key === item.group)) {
        ordered.push(item);
      }
    }
    return ordered;
  }, [groups, results]);

  useEffect(() => {
    if (open) {
      inputRef.current?.focus();
    } else if (wasOpen.current) {
      triggerRef.current?.focus();
    }
    wasOpen.current = open;
  }, [open]);

  useEffect(() => {
    if (!open) return;
    const element = containerRef.current;
    if (element && typeof element.scrollIntoView === "function") {
      element.scrollIntoView({ block: "nearest" });
    }
  }, [open, results.length, loading]);

  useEffect(() => {
    if (!open) return;
    const onPointerDown = (event: MouseEvent) => {
      if (!containerRef.current?.contains(event.target as Node)) {
        setOpen(false);
      }
    };
    document.addEventListener("mousedown", onPointerDown);
    return () => document.removeEventListener("mousedown", onPointerDown);
  }, [open]);

  useEffect(() => {
    if (!open) return;
    const trimmed = query.trim();
    if (trimmed.length < minChars) {
      requestSeq.current += 1;
      setLoading(false);
      setSearchError(null);
      setResults([]);
      setTotal(0);
      setGroupTotals(undefined);
      setActiveIndex(-1);
      return;
    }
    const sequence = ++requestSeq.current;
    setLoading(true);
    setSearchError(null);
    const timer = window.setTimeout(() => {
      void searchRef
        .current(trimmed)
        .then((result) => {
          if (sequence !== requestSeq.current) return;
          setResults(result.items);
          setTotal(result.total);
          setGroupTotals(result.groupTotals);
          setLoading(false);
          setActiveIndex(result.items.length > 0 ? 0 : -1);
        })
        .catch((caught: unknown) => {
          if (sequence !== requestSeq.current) return;
          setSearchError(
            caught instanceof Error ? caught : new Error("search failed"),
          );
          setResults([]);
          setTotal(0);
          setGroupTotals(undefined);
          setLoading(false);
          setActiveIndex(-1);
        });
    }, 250);
    return () => window.clearTimeout(timer);
  }, [minChars, open, query, refreshKey]);

  function openCombobox() {
    if (disabled) return;
    setQuery("");
    setResults([]);
    setTotal(0);
    setGroupTotals(undefined);
    setSearchError(null);
    setActiveIndex(-1);
    setOpen(true);
  }

  function closeCombobox() {
    setOpen(false);
    setQuery("");
    setResults([]);
    setTotal(0);
    setGroupTotals(undefined);
    setSearchError(null);
    setActiveIndex(-1);
  }

  function selectOption(option: SearchableOption) {
    onChange(option);
    closeCombobox();
  }

  function handleKeyDown(event: KeyboardEvent<HTMLInputElement>) {
    if (event.key === "Escape") {
      event.preventDefault();
      closeCombobox();
      return;
    }
    if (event.key === "Tab") {
      closeCombobox();
      return;
    }
    if (event.key === "ArrowDown") {
      event.preventDefault();
      if (flattenedResults.length === 0) return;
      setActiveIndex((current) =>
        current < flattenedResults.length - 1 ? current + 1 : 0,
      );
      return;
    }
    if (event.key === "ArrowUp") {
      event.preventDefault();
      if (flattenedResults.length === 0) return;
      setActiveIndex((current) =>
        current > 0 ? current - 1 : flattenedResults.length - 1,
      );
      return;
    }
    if (event.key === "Home") {
      event.preventDefault();
      if (flattenedResults.length > 0) setActiveIndex(0);
      return;
    }
    if (event.key === "End") {
      event.preventDefault();
      if (flattenedResults.length > 0) {
        setActiveIndex(flattenedResults.length - 1);
      }
      return;
    }
    if (event.key === "Enter" && activeIndex >= 0) {
      event.preventDefault();
      const option = flattenedResults[activeIndex];
      if (option) selectOption(option);
    }
  }

  let optionIndex = 0;
  const renderOption = (option: SearchableOption) => {
    const index = optionIndex++;
    const active = index === activeIndex;
    const selected = option.id === value;
    const optionId = `${fieldId}-option-${index}`;
    return (
      <div
        key={`${option.group ?? "option"}:${option.id}`}
        id={optionId}
        role="option"
        aria-selected={selected}
        className={`combobox-option${active ? " is-active" : ""}${selected ? " is-selected" : ""}`}
        onMouseDown={(event) => event.preventDefault()}
        onMouseEnter={() => setActiveIndex(index)}
        onClick={() => selectOption(option)}
      >
        <span className="combobox-option-main">
          <strong>{option.label}</strong>
          {option.secondary ? <small>{option.secondary}</small> : null}
        </span>
        {option.meta ? (
          <span className="combobox-option-meta">{option.meta}</span>
        ) : null}
      </div>
    );
  };

  const activeOption =
    activeIndex >= 0 ? flattenedResults[activeIndex] : undefined;
  const activeDescendant =
    activeOption !== undefined ? `${fieldId}-option-${activeIndex}` : undefined;

  return (
    <div className="select-field">
      <FieldLabel label={label} requirement={requirement} htmlFor={fieldId} />
      <div className="searchable-combobox" ref={containerRef}>
        <div className="combobox-control-wrap">
          {open ? (
            <div className="combobox-control is-open">
              <span className="combobox-search-icon" aria-hidden="true"><Icon name="search" size="xs" /></span>
              <input
                ref={inputRef}
                id={fieldId}
                className="combobox-input"
                type="search"
                role="combobox"
                aria-expanded="true"
                aria-haspopup="listbox"
                aria-controls={listboxId}
                aria-autocomplete="list"
                aria-activedescendant={activeDescendant}
                aria-required={requirement === "required" ? true : undefined}
                aria-invalid={error ? true : undefined}
                aria-describedby={describedBy}
                disabled={disabled}
                autoComplete="off"
                placeholder={searchPlaceholder ?? t("common.combobox.searchPlaceholder")}
                value={query}
                onChange={(event) => setQuery(event.target.value)}
                onKeyDown={handleKeyDown}
              />
              {allowClear && shownSelected ? (
                <button
                  type="button"
                  className="combobox-clear"
                  aria-label={t("common.combobox.clear")}
                  title={t("common.combobox.clear")}
                  onClick={() => {
                    onChange(null);
                    setQuery("");
                    inputRef.current?.focus();
                  }}
                >
                  <Icon name="close" size="xs" />
                </button>
              ) : null}
              <span className="combobox-chevron" aria-hidden="true"><Icon name="chevronDown" size="xs" /></span>
            </div>
          ) : (
            <div className="combobox-control">
              <button
                ref={triggerRef}
                id={fieldId}
                type="button"
                className="combobox-trigger"
                role="combobox"
                aria-expanded="false"
                aria-haspopup="listbox"
                aria-controls={listboxId}
                aria-required={requirement === "required" ? true : undefined}
                aria-invalid={error ? true : undefined}
                aria-describedby={describedBy}
                disabled={disabled}
                onClick={openCombobox}
              >
                {shownSelected ? (
                  <span className="combobox-value">
                    <strong>{shownSelected.label}</strong>
                    {shownSelected.secondary ? (
                      <small>{shownSelected.secondary}</small>
                    ) : null}
                  </span>
                ) : (
                  <span className="combobox-placeholder">{placeholder}</span>
                )}
              </button>
              {allowClear && shownSelected ? (
                <button
                  type="button"
                  className="combobox-clear combobox-clear-outside"
                  aria-label={t("common.combobox.clear")}
                  title={t("common.combobox.clear")}
                  disabled={disabled}
                  onClick={() => onChange(null)}
                >
                  <Icon name="close" size="xs" />
                </button>
              ) : null}
              <span className="combobox-chevron" aria-hidden="true"><Icon name="chevronDown" size="xs" /></span>
            </div>
          )}
        </div>

        {open ? (
          <div className="combobox-panel" id={`${fieldId}-panel`}>
            {query.trim().length < minChars ? (
              <div className="combobox-state is-prompt">
                {t("common.combobox.prompt")}
              </div>
            ) : loading ? (
              <div className="combobox-state is-loading" role="status">
                <span className="combobox-spinner" aria-hidden="true" />
                <span>{t("common.combobox.loading")}</span>
              </div>
            ) : searchError ? (
              <div className="combobox-state is-error" role="alert">
                <span>{t("common.combobox.searchFailed")}</span>
                <button
                  type="button"
                  className="button button-secondary button-small"
                  onClick={() => setRefreshKey((current) => current + 1)}
                >
                  {t("common.retry")}
                </button>
              </div>
            ) : results.length === 0 ? (
              <div className="combobox-state is-empty" role="status">
                <strong>
                  {t("common.combobox.noResults", { query: query.trim() })}
                </strong>
                <span>{t("common.combobox.noResultsHint")}</span>
                <button
                  type="button"
                  className="button button-quiet button-small"
                  onClick={() => {
                    setQuery("");
                    inputRef.current?.focus();
                  }}
                >
                  {t("common.combobox.clearSearch")}
                </button>
              </div>
            ) : (
              <>
                <div
                  id={listboxId}
                  className="combobox-list"
                  role="listbox"
                  aria-label={t("common.combobox.searchPlaceholder")}
                  aria-activedescendant={activeDescendant}
                >
                  {groups && groups.length > 0
                    ? groups.map((group) => {
                        const groupResults = results.filter(
                          (item) => item.group === group.key,
                        );
                        if (groupResults.length === 0) return null;
                        const groupTotal = groupTotals?.[group.key];
                        return (
                          <div key={group.key}>
                            <div className="combobox-group-label">
                              <span>{group.label}</span>
                              {groupTotal !== undefined ? (
                                <small>
                                  {t("common.combobox.groupCount", {
                                    shown: groupResults.length,
                                    total: groupTotal,
                                  })}
                                </small>
                              ) : null}
                            </div>
                            {groupResults.map(renderOption)}
                          </div>
                        );
                      })
                    : results.map(renderOption)}
                </div>
                <div
                  className="combobox-footer"
                  role="status"
                  aria-live="polite"
                >
                  <span>
                    {t("common.combobox.showing", {
                      shown: results.length,
                      total,
                    })}
                  </span>
                  <span>{t("common.combobox.typeToNarrow")}</span>
                </div>
              </>
            )}
          </div>
        ) : null}
      </div>
      {help ? (
        <span className="field-help" id={helpId}>
          {help}
        </span>
      ) : null}
      {error && errorId ? (
        <span className="field-error" id={errorId}>
          {error}
        </span>
      ) : null}
    </div>
  );
}
