import { useQuery, useQueryClient } from "@tanstack/react-query";
import { type FormEvent, type ReactNode, useState } from "react";

import { isStaleVersionError } from "../../api/client";
import { ConfirmDialog } from "../../components/ConfirmDialog";
import { Drawer } from "../../components/Drawer";
import { FieldLabel, type FieldRequirementKind } from "../../components/FieldRequirement";
import { TextAreaField } from "../../components/TextAreaField";
import { PARAGRAPH_MAX_CHARS } from "../../forms/textLimits";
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
} from "../../features/foundation/api";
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
  required?: boolean | ((values: FormValues, mode: "create" | "edit") => boolean);
  requirement?:
    | FieldRequirementKind
    | ((values: FormValues, mode: "create" | "edit") => FieldRequirementKind);
  min?: number;
  max?: number;
  placeholder?: string;
  help?: string;
  options?:
    | FieldOption[]
    | ((values: FormValues, mode: "create" | "edit") => FieldOption[]);
  create?: boolean;
  edit?: boolean;
  rows?: number;
  maxLength?: number;
  minLength?: number;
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
  const [searchInput, setSearchInput] = useState("");
  const [search, setSearch] = useState("");
  const [statusFilter, setStatusFilter] = useState<RecordStatus | "">("");
  const [offset, setOffset] = useState(0);
  const [busy, setBusy] = useState(false);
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

  function fieldRequired(field: FieldConfig): boolean {
    return typeof field.required === "function"
      ? field.required(values, mode)
      : Boolean(field.required);
  }

  function fieldRequirement(field: FieldConfig, required = fieldRequired(field)): FieldRequirementKind {
    if (typeof field.requirement === "function") return field.requirement(values, mode);
    if (field.requirement) return field.requirement;
    return required ? "required" : "optional";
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
            <span className="status-badge status-badge-neutral">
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
        <Drawer
          titleId="crud-form-title"
          kicker={editing ? t("crud.editKicker") : t("crud.createKicker")}
          title={
            editing
              ? t("crud.editTitle", { entity: config.singular })
              : t("crud.createTitle", { entity: config.singular })
          }
          description={config.description}
          onClose={cancelEditing}
          onSubmit={submit}
          wide
          footer={
            <>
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
            </>
          }
        >
          {error ? <ProblemAlert error={error} /> : null}
          <p className="drawer-section-title">{config.title}</p>
          <div className="form-grid">
            {visibleFields.map((field) => {
              const required = fieldRequired(field);
              const requirement = fieldRequirement(field, required);
              if (field.type === "checkbox") {
                return (
                  <label className="checkbox-row field-span" key={field.name}>
                    <input
                      type="checkbox"
                      name={field.name}
                      checked={asBoolean(values, field.name)}
                      aria-required={requirement === "required" ? true : undefined}
                      disabled={fieldDisabled(field)}
                      onChange={(event) => setField(field.name, event.target.checked)}
                    />
                    <span>
                      <FieldLabel
                        label={field.label}
                        requirement={requirement === "required" ? "required" : undefined}
                      />
                    </span>
                  </label>
                );
              }
              if (field.type === "checkboxes") {
                const options = optionsFor(field);
                return (
                  <fieldset
                    className="checkbox-panel field-span"
                    key={field.name}
                    aria-describedby={
                      field.help ? `${field.name}-help` : undefined
                    }
                  >
                    <legend>
                      <FieldLabel label={field.label} requirement={requirement} />
                    </legend>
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
                    {field.help ? (
                      <p className="field-help" id={`${field.name}-help`}>
                        {field.help}
                      </p>
                    ) : null}
                  </fieldset>
                );
              }
              if (field.type === "select") {
                const selected = asString(values, field.name);
                const options = optionsFor(field);
                return (
                  <label className={field.name.endsWith("_id") ? "" : "field-span"} key={field.name}>
                    <FieldLabel label={field.label} requirement={requirement} />
                    <select
                      name={field.name}
                      aria-required={required ? true : undefined}
                      required={required}
                      value={selected}
                      disabled={fieldDisabled(field)}
                      onChange={(event) => setField(field.name, event.target.value)}
                    >
                      <option value="">
                        {required ? t("common.select") : t("common.none")}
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
                  <TextAreaField
                    key={field.name}
                    id={field.name}
                    name={field.name}
                    label={field.label}
                    requirement={requirement}
                    rows={field.rows ?? 4}
                    maxLength={field.maxLength ?? PARAGRAPH_MAX_CHARS}
                    minLength={field.minLength}
                    placeholder={field.placeholder}
                    disabled={fieldDisabled(field)}
                    value={asString(values, field.name)}
                    onChange={(value) => setField(field.name, value)}
                    help={field.help}
                  />
                );
              }
              return (
                <label className={field.name.endsWith("_id") ? "" : "field-span"} key={field.name}>
                  <FieldLabel label={field.label} requirement={requirement} />
                  <input
                    type={field.type}
                    name={field.name}
                    aria-required={required ? true : undefined}
                    required={required}
                    min={field.min}
                    max={field.max}
                    minLength={field.minLength}
                    maxLength={field.maxLength}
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
        </Drawer>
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
