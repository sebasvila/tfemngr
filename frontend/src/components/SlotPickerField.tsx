import {
  useEffect,
  useId,
  useMemo,
  useRef,
  useState,
  type KeyboardEvent,
  type ReactNode,
} from "react";

import type { components } from "../api/schema";
import {
  FieldLabel,
  type FieldRequirementKind,
} from "./FieldRequirement";
import { useI18n } from "../i18n";
import { Icon } from "./Icon";
import {
  formatClock,
  formatSchoolWeekdayDate,
} from "../i18n/format";

export type SlotOption = components["schemas"]["AppointmentTargetSlotRead"];

type Props = {
  id?: string;
  label: ReactNode;
  requirement: FieldRequirementKind;
  value: string;
  selectedSlot?: SlotOption | null;
  onChange: (slot: SlotOption | null) => void;
  loadSlots: (params: {
    slotDate?: string;
    limit: number;
    offset: number;
  }) => Promise<{ items: SlotOption[]; total?: number }>;
  help?: ReactNode;
  error?: string | null;
  disabled?: boolean;
  pageSize?: number;
};

export function SlotPickerField({
  id,
  label,
  requirement,
  value,
  selectedSlot,
  onChange,
  loadSlots,
  help,
  error,
  disabled = false,
  pageSize = 50,
}: Props) {
  const { t, locale } = useI18n();
  const generatedId = useId();
  const fieldId = id ?? generatedId;
  const listboxId = `${fieldId}-listbox`;
  const helpId = help ? `${fieldId}-help` : undefined;
  const errorId = error ? `${fieldId}-error` : undefined;
  const describedBy = [helpId, errorId].filter(Boolean).join(" ") || undefined;

  const [open, setOpen] = useState(false);
  const [dateFilter, setDateFilter] = useState("");
  const [items, setItems] = useState<SlotOption[]>([]);
  const [total, setTotal] = useState(0);
  const [loading, setLoading] = useState(false);
  const [loadingMore, setLoadingMore] = useState(false);
  const [loadError, setLoadError] = useState<Error | null>(null);
  const [activeIndex, setActiveIndex] = useState(-1);
  const [refreshKey, setRefreshKey] = useState(0);

  const containerRef = useRef<HTMLDivElement>(null);
  const triggerRef = useRef<HTMLButtonElement>(null);
  const listRef = useRef<HTMLDivElement>(null);
  const loadSlotsRef = useRef(loadSlots);
  loadSlotsRef.current = loadSlots;
  const requestSeq = useRef(0);
  const wasOpen = useRef(false);

  const selected =
    selectedSlot && selectedSlot.id === value ? selectedSlot : null;

  const slotLabel = (slot: SlotOption) =>
    `${formatSchoolWeekdayDate(slot.slot_date, locale)} · ${formatClock(
      slot.start_time,
    )} – ${formatClock(slot.end_time)}`;

  useEffect(() => {
    if (open) {
      window.requestAnimationFrame(() => listRef.current?.focus());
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
  }, [items.length, loading, open]);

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
    const sequence = ++requestSeq.current;
    setLoading(true);
    setLoadError(null);
    setItems([]);
    setTotal(0);
    setActiveIndex(-1);
    void loadSlotsRef
      .current({
        slotDate: dateFilter || undefined,
        limit: pageSize,
        offset: 0,
      })
      .then((result) => {
        if (sequence !== requestSeq.current) return;
        setItems(result.items);
        setTotal(result.total ?? result.items.length);
        setLoading(false);
        setActiveIndex(result.items.length > 0 ? 0 : -1);
      })
      .catch((caught: unknown) => {
        if (sequence !== requestSeq.current) return;
        setLoadError(
          caught instanceof Error ? caught : new Error("slots failed"),
        );
        setLoading(false);
      });
  }, [dateFilter, open, pageSize, refreshKey]);

  function openPicker() {
    if (disabled) return;
    setDateFilter("");
    setItems([]);
    setTotal(0);
    setLoadError(null);
    setOpen(true);
  }

  function closePicker() {
    setOpen(false);
    setActiveIndex(-1);
  }

  function selectSlot(slot: SlotOption) {
    onChange(slot);
    closePicker();
  }

  async function loadMore() {
    if (loadingMore || items.length >= total) return;
    const sequence = requestSeq.current;
    setLoadingMore(true);
    try {
      const result = await loadSlotsRef.current({
        slotDate: dateFilter || undefined,
        limit: pageSize,
        offset: items.length,
      });
      if (sequence !== requestSeq.current) return;
      setItems((current) => {
        const seen = new Set(current.map((slot) => slot.id));
        return [...current, ...result.items.filter((slot) => !seen.has(slot.id))];
      });
      setTotal((current) => result.total ?? current);
    } catch (caught: unknown) {
      setLoadError(
        caught instanceof Error ? caught : new Error("slots failed"),
      );
    } finally {
      setLoadingMore(false);
    }
  }

  const grouped = useMemo(() => {
    const groups: Array<{ date: string; slots: SlotOption[] }> = [];
    for (const slot of items) {
      const last = groups[groups.length - 1];
      if (last?.date === slot.slot_date) {
        last.slots.push(slot);
      } else {
        groups.push({ date: slot.slot_date, slots: [slot] });
      }
    }
    return groups;
  }, [items]);

  function handleListKeyDown(event: KeyboardEvent<HTMLDivElement>) {
    if (event.key === "Escape") {
      event.preventDefault();
      closePicker();
      return;
    }
    if (event.key === "ArrowDown") {
      event.preventDefault();
      if (items.length > 0) {
        setActiveIndex((current) => (current + 1) % items.length);
      }
      return;
    }
    if (event.key === "ArrowUp") {
      event.preventDefault();
      if (items.length > 0) {
        setActiveIndex((current) =>
          current <= 0 ? items.length - 1 : current - 1,
        );
      }
      return;
    }
    if (event.key === "Home") {
      event.preventDefault();
      if (items.length > 0) setActiveIndex(0);
      return;
    }
    if (event.key === "End") {
      event.preventDefault();
      if (items.length > 0) setActiveIndex(items.length - 1);
      return;
    }
    if (event.key === "Enter" && activeIndex >= 0) {
      event.preventDefault();
      const slot = items[activeIndex];
      if (slot) selectSlot(slot);
    }
  }

  let optionIndex = 0;
  const activeSlot = activeIndex >= 0 ? items[activeIndex] : undefined;
  const activeDescendant =
    activeSlot !== undefined ? `${fieldId}-slot-${activeIndex}` : undefined;

  return (
    <div className="select-field">
      <FieldLabel label={label} requirement={requirement} htmlFor={fieldId} />
      <div className="searchable-combobox" ref={containerRef}>
        <div className="combobox-control">
          <button
            ref={triggerRef}
            id={fieldId}
            type="button"
            className="combobox-trigger"
            role="combobox"
            aria-expanded={open}
            aria-haspopup="listbox"
            aria-controls={listboxId}
            aria-required={requirement === "required" ? true : undefined}
            aria-invalid={error ? true : undefined}
            aria-describedby={describedBy}
            disabled={disabled}
            onClick={() => (open ? closePicker() : openPicker())}
          >
            {selected ? (
              <span className="combobox-value">
                <strong>{slotLabel(selected)}</strong>
              </span>
            ) : (
              <span className="combobox-placeholder">
                {t("p27.scheduling.selectSlot")}
              </span>
            )}
          </button>
          {selected && !disabled ? (
            <button
              type="button"
              className="combobox-clear combobox-clear-outside"
              aria-label={t("common.combobox.clear")}
              title={t("common.combobox.clear")}
              onClick={() => onChange(null)}
            >
              <Icon name="close" size="xs" />
            </button>
          ) : null}
          <span className="combobox-chevron" aria-hidden="true"><Icon name="chevronDown" size="xs" /></span>
        </div>

        {open ? (
          <div className="slot-picker-panel">
            <div className="slot-picker-filter">
              <label htmlFor={`${fieldId}-date-filter`}>
                <span>{t("common.slotPicker.filterDate")}</span>
                <input
                  id={`${fieldId}-date-filter`}
                  type="date"
                  value={dateFilter}
                  onChange={(event) => setDateFilter(event.target.value)}
                />
              </label>
              <button
                type="button"
                className="button button-quiet button-small"
                onClick={() => setDateFilter("")}
                disabled={!dateFilter}
              >
                {t("common.slotPicker.allDates")}
              </button>
            </div>
            {loading ? (
              <div className="combobox-state is-loading" role="status">
                <span className="combobox-spinner" aria-hidden="true" />
                <span>{t("common.slotPicker.loading")}</span>
              </div>
            ) : loadError ? (
              <div className="combobox-state is-error" role="alert">
                <span>{t("common.slotPicker.loadFailed")}</span>
                <button
                  type="button"
                  className="button button-secondary button-small"
                  onClick={() => setRefreshKey((current) => current + 1)}
                >
                  {t("common.retry")}
                </button>
              </div>
            ) : items.length === 0 ? (
              <div className="combobox-state is-empty" role="status">
                {t("common.slotPicker.noSlots")}
              </div>
            ) : (
              <>
                <div
                  ref={listRef}
                  id={listboxId}
                  className="slot-picker-list"
                  role="listbox"
                  tabIndex={0}
                  aria-label={t("p27.scheduling.slotCandidates")}
                  aria-activedescendant={activeDescendant}
                  onKeyDown={handleListKeyDown}
                >
                  {grouped.map((group) => (
                    <div key={group.date}>
                      <div className="combobox-group-label">
                        <span>{formatSchoolWeekdayDate(group.date, locale)}</span>
                        <small>
                          {group.slots.length === 1
                            ? t("common.slotPicker.slotCountOne")
                            : t("common.slotPicker.slotCount", {
                                count: group.slots.length,
                              })}
                        </small>
                      </div>
                      {group.slots.map((slot) => {
                        const index = optionIndex++;
                        const active = index === activeIndex;
                        const isSelected = slot.id === value;
                        return (
                          <div
                            key={slot.id}
                            id={`${fieldId}-slot-${index}`}
                            role="option"
                            aria-selected={isSelected}
                            tabIndex={-1}
                            className={`slot-option${active ? " is-active" : ""}${isSelected ? " is-selected" : ""}`}
                            onMouseDown={(event) => event.preventDefault()}
                            onMouseEnter={() => setActiveIndex(index)}
                            onClick={() => selectSlot(slot)}
                          >
                            <strong>
                              {formatClock(slot.start_time)} –{" "}
                              {formatClock(slot.end_time)}
                            </strong>
                            {isSelected ? (
                              <span className="slot-option-check" aria-hidden="true">
                                <Icon name="check" />
                              </span>
                            ) : null}
                          </div>
                        );
                      })}
                    </div>
                  ))}
                </div>
                <div className="combobox-footer">
                  <span role="status" aria-live="polite">
                    {t("common.slotPicker.showing", {
                      shown: items.length,
                      total,
                    })}
                  </span>
                  {items.length < total ? (
                    <button
                      type="button"
                      className="button button-secondary button-small"
                      onClick={() => void loadMore()}
                      disabled={loadingMore}
                    >
                      {loadingMore
                        ? t("common.loadingMore")
                        : t("common.slotPicker.loadMoreDates")}
                    </button>
                  ) : null}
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
