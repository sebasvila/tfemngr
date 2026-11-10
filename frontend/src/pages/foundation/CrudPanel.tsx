import { useQuery, useQueryClient } from "@tanstack/react-query";
import { type FormEvent, type ReactNode, useEffect, useRef, useState } from "react";

import { isStaleVersionError } from "../../api/client";
import { ConfirmDialog } from "../../components/ConfirmDialog";
import { useDialogFocus } from "../../components/useDialogFocus";
import { ProblemAlert } from "../../components/ProblemAlert";
import { useI18n } from "../../i18n";
import { asArray, asBoolean, asString, type FormValue, type FormValues } from "./form";
import { statusTone } from "./format";
import {
  createResource,
  fetchResourceList,
  type ListResponse,
  type RecordStatus,
  updateResource,
} from "./api";
import { Pagination, ResourceTable } from "./shared";
import { LocalizedError } from "../../errors";

export type FieldOption = {
  value: string;
  label: string;
};

export type FieldConfig = {
  name: string;
  label: string;
  type:
    | "text"
    | "email"
    | "number"
    | "date"
    | "datetime-local"
    | "select"
    | "textarea"
    | "checkbox"
    | "checkboxes";
  required?: boolean;
  min?: number;
  placeholder?: string;
  help?: string;
  options?:
    | FieldOption[]
    | ((values: FormValues, mode: "create" | "edit") => FieldOption[]);
  create?: boolean;
  edit?: boolean;
  rows?: number;
  visible?: (values: FormValues, mode: "create" | "edit") => boolean;
  disabled?: boolean | ((values: FormValues, mode: "create" | "edit") => boolean);
  onChange?: (
    value: FormValue,
    values: FormValues,
  ) => Record<string, FormValue> | void;
};

export type ColumnConfig<T> = {
  header: string;
  render: (item: T) => ReactNode;
};

export type ResourceConfig<T extends { id: string; version: number; status: RecordStatus }> = {
  key: string;
  title: string;
  singular: string;
  description: string;
  endpoint: string;
  fields: FieldConfig[];
  columns: ColumnConfig<T>[];
  initialValues: FormValues;
  toForm: (item: T) => FormValues;
  toPayload: (values: FormValues, mode: "create" | "edit") => Record<string, unknown>;
  onSaved?: () => void | Promise<void>;
  /** Names the record in the disable confirmation. */
  itemLabel: (item: T) => string;
  /** Consequences beyond the record itself, shown before it is disabled. */
  disableWarning?: (item: T) => string;
};

type EditingState<T> = {
  id: string;
  version: number;
  item: T;
};

const PAGE_SIZE = 25;

export function CrudPanel<T extends { id: string; version: number; status: RecordStatus }>({
  config,
  readOnly = false,
}: {
  config: ResourceConfig<T>;
  readOnly?: boolean;
}) {
  const { t } = useI18n();
  const queryClient = useQueryClient();
  const [values, setValues] = useState<FormValues>(config.initialValues);
  const [editing, setEditing] = useState<EditingState<T> | null>(null);
  const [confirmingDisable, setConfirmingDisable] = useState<{
    item: T;
    via: "row" | "form";
  } | null>(null);
  const [formOpen, setFormOpen] = useState(false);
  const formDrawerRef = useRef<HTMLElement>(null);
  const [searchInput, setSearchInput] = useState("");
  const [search, setSearch] = useState("");
  const [statusFilter, setStatusFilter] = useState<RecordStatus | "">("");
  const [offset, setOffset] = useState(0);
  const [busy, setBusy] = useState(false);
  useDialogFocus({
    active: formOpen,
    containerRef: formDrawerRef,
    onClose: cancelEditing,
  });
  const [error, setError] = useState<Error | null>(null);
  const [notice, setNotice] = useState<string | null>(null);

  const listQuery = useQuery({
    queryKey: [config.key, "list", search, statusFilter, offset],
    queryFn: () =>
      fetchResourceList<T>(config.endpoint, {
        search: search || undefined,
        status: statusFilter || undefined,
        limit: PAGE_SIZE,
        offset,
      }),
  });

  const list: ListResponse<T> = listQuery.data ?? {
    items: [],
    total: 0,
    limit: PAGE_SIZE,
    offset,
  };

  function setField(name: string, value: FormValue) {
    setValues((current) => {
      const next = { ...current, [name]: value };
      const patch = config.fields
        .find((field) => field.name === name)
        ?.onChange?.(value, next);
      return patch ? { ...next, ...patch } : next;
    });
  }

  async function refresh() {
    await queryClient.invalidateQueries({ queryKey: [config.key, "list"] });
  }

  function startEditing(item: T) {
    setEditing({ id: item.id, version: item.version, item });
    setValues(config.toForm(item));
    setError(null);
    setNotice(null);
    setFormOpen(true);
  }

  function openCreate() {
    setEditing(null);
    setValues(config.initialValues);
    setError(null);
    setNotice(null);
    setFormOpen(true);
  }

  function cancelEditing() {
    setEditing(null);
    setValues(config.initialValues);
    setFormOpen(false);
  }

  useEffect(() => {
    if (!formOpen) return;
    const previousBodyOverflow = document.body.style.overflow;
    const previousHtmlOverflow = document.documentElement.style.overflow;
    document.body.style.overflow = "hidden";
    document.documentElement.style.overflow = "hidden";
    const onKeyDown = (event: KeyboardEvent) => {
      if (event.key === "Escape") {
        setEditing(null);
        setValues(config.initialValues);
        setFormOpen(false);
      }
    };
    document.addEventListener("keydown", onKeyDown);
    return () => {
      document.body.style.overflow = previousBodyOverflow;
      document.documentElement.style.overflow = previousHtmlOverflow;
      document.removeEventListener("keydown", onKeyDown);
    };
  }, [formOpen, config.initialValues]);

  function submit(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    // Disabling from the edit form has the same consequences as the row action.
    if (
      editing &&
      editing.item.status === "ACTIVE" &&
      asString(values, "status") === "DISABLED"
    ) {
      setConfirmingDisable({ item: editing.item, via: "form" });
      return;
    }
    void save();
  }

  async function save() {
    setBusy(true);
    setError(null);
    setNotice(null);
    try {
      const payload = config.toPayload(values, editing ? "edit" : "create");
      if (editing) {
        await updateResource<T>(config.endpoint, editing.id, {
          ...payload,
          version: editing.version,
        });
        setNotice(t("crud.updated", { entity: config.singular }));
      } else {
        await createResource<T>(config.endpoint, payload);
        setNotice(t("crud.created", { entity: config.singular }));
      }
      setEditing(null);
      setValues(config.initialValues);
      setFormOpen(false);
      await refresh();
      await config.onSaved?.();
    } catch (caught) {
      if (isStaleVersionError(caught)) {
        // The record was edited elsewhere. Close the stale editor and reload
        // the list so the user can reopen the current representation.
        cancelEditing();
        await refresh();
      }
      setError(
        caught instanceof Error
          ? caught
          : new LocalizedError(t("crud.saveFailed", { entity: config.singular })),
      );
    } finally {
      setBusy(false);
    }
  }

  async function changeStatus(item: T) {
    const next: RecordStatus = item.status === "ACTIVE" ? "DISABLED" : "ACTIVE";
    setBusy(true);
    setError(null);
    setNotice(null);
    try {
      await updateResource<T>(config.endpoint, item.id, {
        status: next,
        version: item.version,
      });
      setNotice(t("crud.statusChanged", { entity: config.singular }));
      if (editing?.id === item.id) {
        cancelEditing();
      }
      await refresh();
    } catch (caught) {
      if (isStaleVersionError(caught) && editing?.id === item.id) {
        cancelEditing();
      }
      setError(
        caught instanceof Error ? caught : new LocalizedError(t("crud.statusFailed")),
      );
      await refresh();
    } finally {
      setBusy(false);
    }
  }

  function applySearch(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    setOffset(0);
    setSearch(searchInput.trim());
  }

  const mode: "create" | "edit" = editing ? "edit" : "create";

  function optionsFor(field: FieldConfig): FieldOption[] {
    return typeof field.options === "function"
      ? field.options(values, mode)
      : field.options ?? [];
  }

  const visibleFields = config.fields.filter(
    (field) =>
      (mode === "edit" ? field.edit !== false : field.create !== false) &&
      (field.visible?.(values, mode) ?? true),
  );

  function fieldDisabled(field: FieldConfig): boolean {
    return typeof field.disabled === "function"
      ? field.disabled(values, mode)
      : Boolean(field.disabled);
  }

  return (
    <div className="admin-grid admin-grid-single">
      <article className="panel panel-wide">
        <div className="panel-heading">
          <div>
            <p className="panel-kicker">{t("crud.directoryKicker")}</p>
            <h2>{t("crud.recordCount", { title: config.title, count: list.total })}</h2>
          </div>
          <div className="panel-heading-actions">
            {!readOnly ? (
              <button className="button" type="button" onClick={openCreate}>
                <span aria-hidden="true">+ </span>
                {t("crud.create")}
              </button>
            ) : null}
            <span className="status-badge status-badge-pending">
              {t("crud.perPage", { count: PAGE_SIZE })}
            </span>
          </div>
        </div>

        {readOnly ? <p className="panel-note-copy">{t("crud.readOnly")}</p> : null}
        {error ? <ProblemAlert error={error} /> : null}
        {notice ? (
          <p className="form-success" role="status">
            {notice}
          </p>
        ) : null}

        <form className="filter-row" onSubmit={applySearch}>
          <label>
            <span>{t("common.search")}</span>
            <input
              placeholder={t("crud.searchPlaceholder")}
              value={searchInput}
              onChange={(event) => setSearchInput(event.target.value)}
            />
          </label>
          <label>
            <span>{t("common.status")}</span>
            <select
              value={statusFilter}
              onChange={(event) => {
                setOffset(0);
                setStatusFilter(event.target.value as RecordStatus | "");
              }}
            >
              <option value="">{t("common.allStatuses")}</option>
              <option value="ACTIVE">{t("common.statusActive")}</option>
              <option value="DISABLED">{t("common.statusDisabled")}</option>
            </select>
          </label>
          <button className="button button-secondary" type="submit">
            {t("common.apply")}
          </button>
        </form>

        {listQuery.isPending ? <p className="loading-line">{t("crud.loading")}</p> : null}
        {listQuery.isError ? (
          <ProblemAlert
            error={listQuery.error ?? new LocalizedError(t("crud.loadFailed"))}
          />
        ) : null}
        {!listQuery.isPending && !listQuery.isError && list.items.length === 0 ? (
          <p className="empty-state">{t("crud.empty")}</p>
        ) : null}

        {list.items.length > 0 ? (
          <>
            <ResourceTable
              headers={[
                ...config.columns.map((column) => column.header),
                t("crud.statusHeader"),
                ...(readOnly ? [] : [t("crud.actionsHeader")]),
              ]}
            >
              {list.items.map((item) => (
                <tr key={item.id}>
                  {config.columns.map((column) => (
                    <td key={column.header} data-label={column.header}>
                      {column.render(item)}
                    </td>
                  ))}
                  <td className="status-column" data-label={t("crud.statusHeader")}>
                    <span className={`status-badge ${statusTone(item.status)}`}>
                      {item.status === "ACTIVE"
                        ? t("common.statusActive")
                        : t("common.statusDisabled")}
                    </span>
                  </td>
                  {!readOnly ? (
                    <td data-label={t("crud.actionsHeader")}>
                      <div className="action-stack">
                        <button
                          type="button"
                          className="button button-small button-secondary"
                          onClick={() => startEditing(item)}
                          disabled={busy}
                        >
                          {t("crud.edit")}
                        </button>
                        <button
                          type="button"
                          className={
                            item.status === "ACTIVE"
                              ? "button button-small button-danger"
                              : "button button-small button-secondary"
                          }
                          onClick={() =>
                            item.status === "ACTIVE"
                              ? setConfirmingDisable({ item, via: "row" })
                              : void changeStatus(item)
                          }
                          disabled={busy}
                        >
                          {item.status === "ACTIVE"
                            ? t("crud.disable")
                            : t("crud.enable")}
                        </button>
                      </div>
                    </td>
                  ) : null}
                </tr>
              ))}
            </ResourceTable>
            <Pagination
              total={list.total}
              limit={PAGE_SIZE}
              offset={offset}
              onChange={setOffset}
            />
          </>
        ) : null}
      </article>

      {formOpen && !readOnly ? (
        <div className="drawer-layer is-open">
          <div
            className="drawer-scrim"
            aria-hidden="true"
            onClick={cancelEditing}
          />
          <aside
            ref={formDrawerRef}
            className="drawer drawer-wide"
            role="dialog"
            aria-modal="true"
            aria-labelledby="crud-form-title"
          >
            <div className="drawer-head">
              <div>
                <p className="panel-kicker">
                  {editing ? t("crud.editKicker") : t("crud.createKicker")}
                </p>
                <h2 id="crud-form-title">
                  {editing
                    ? t("crud.editTitle", { entity: config.singular })
                    : t("crud.createTitle", { entity: config.singular })}
                </h2>
                <p>{config.description}</p>
              </div>
              <button
                className="drawer-close"
                type="button"
                aria-label={t("common.close")}
                autoFocus
                onClick={cancelEditing}
                disabled={busy}
              >
                ×
              </button>
            </div>
            <form className="drawer-form" onSubmit={submit}>
              <div className="drawer-body form-stack">
                {error ? <ProblemAlert error={error} /> : null}
                <p className="drawer-section-title">{config.title}</p>
                <div className="form-grid">
                  {visibleFields.map((field) => {
                    if (field.type === "checkbox") {
                      return (
                        <label className="checkbox-row field-span" key={field.name}>
                          <input
                            type="checkbox"
                            name={field.name}
                            aria-label={field.label}
                            checked={asBoolean(values, field.name)}
                            disabled={fieldDisabled(field)}
                            onChange={(event) => setField(field.name, event.target.checked)}
                          />
                          <span>{field.label}</span>
                        </label>
                      );
                    }
                    if (field.type === "checkboxes") {
                      const options = optionsFor(field);
                      return (
                        <fieldset className="checkbox-panel field-span" key={field.name}>
                          <legend>{field.label}</legend>
                          {options.length === 0 ? (
                            <p className="muted">{t("crud.noOptions")}</p>
                          ) : (
                            <div className="checkbox-grid">
                              {options.map((option) => (
                                <label className="checkbox-row" key={option.value}>
                                  <input
                                    type="checkbox"
                                    name={field.name}
                                    checked={asArray(values, field.name).includes(option.value)}
                                    disabled={fieldDisabled(field)}
                                    onChange={(event) => {
                                      const current = asArray(values, field.name);
                                      setField(
                                        field.name,
                                        event.target.checked
                                          ? [...current, option.value]
                                          : current.filter((item) => item !== option.value),
                                      );
                                    }}
                                  />
                                  <span>{option.label}</span>
                                </label>
                              ))}
                            </div>
                          )}
                          {field.help ? <p className="field-help">{field.help}</p> : null}
                        </fieldset>
                      );
                    }
                    if (field.type === "select") {
                      const selected = asString(values, field.name);
                      const options = optionsFor(field);
                      return (
                        <label className={field.name.endsWith("_id") ? "" : "field-span"} key={field.name}>
                          <span>{field.label}</span>
                          <select
                            name={field.name}
                            aria-label={field.label}
                            required={field.required}
                            value={selected}
                            disabled={fieldDisabled(field)}
                            onChange={(event) => setField(field.name, event.target.value)}
                          >
                            <option value="">
                              {field.required ? t("common.select") : t("common.none")}
                            </option>
                            {options.map((option) => (
                              <option value={option.value} key={option.value}>
                                {option.label}
                              </option>
                            ))}
                          </select>
                          {field.help ? <span className="field-help">{field.help}</span> : null}
                        </label>
                      );
                    }
                    if (field.type === "textarea") {
                      return (
                        <label className="field-span" key={field.name}>
                          <span>{field.label}</span>
                          <textarea
                            name={field.name}
                            aria-label={field.label}
                            required={field.required}
                            rows={field.rows ?? 3}
                            placeholder={field.placeholder}
                            disabled={fieldDisabled(field)}
                            value={asString(values, field.name)}
                            onChange={(event) => setField(field.name, event.target.value)}
                          />
                          {field.help ? <span className="field-help">{field.help}</span> : null}
                        </label>
                      );
                    }
                    return (
                      <label className={field.name.endsWith("_id") ? "" : "field-span"} key={field.name}>
                        <span>{field.label}</span>
                        <input
                          type={field.type}
                          name={field.name}
                          aria-label={field.label}
                          required={field.required}
                          min={field.min}
                          placeholder={field.placeholder}
                          disabled={fieldDisabled(field)}
                          value={asString(values, field.name)}
                          onChange={(event) => setField(field.name, event.target.value)}
                        />
                        {field.help ? <span className="field-help">{field.help}</span> : null}
                      </label>
                    );
                  })}
                </div>
              </div>
              <div className="drawer-foot">
                <button
                  className="button button-secondary"
                  type="button"
                  onClick={cancelEditing}
                  disabled={busy}
                >
                  {t("common.cancel")}
                </button>
                <button className="button" type="submit" disabled={busy}>
                  {busy
                    ? t("crud.working")
                    : editing
                      ? t("crud.save")
                      : t("crud.create")}
                </button>
              </div>
            </form>
          </aside>
        </div>
      ) : null}

      {confirmingDisable ? (
        <ConfirmDialog
          title={t("crud.confirmDisableTitle", {
            name: config.itemLabel(confirmingDisable.item),
          })}
          description={
            config.disableWarning?.(confirmingDisable.item) ??
            t("crud.confirmDisableBody", { entity: config.singular })
          }
          confirmLabel={t("crud.disable")}
          busy={busy}
          onCancel={() => setConfirmingDisable(null)}
          onConfirm={() => {
            const { item, via } = confirmingDisable;
            void (via === "row" ? changeStatus(item) : save()).finally(() =>
              setConfirmingDisable(null),
            );
          }}
        />
      ) : null}
    </div>
  );
}
