import { useQuery, useQueryClient } from "@tanstack/react-query";
import { type FormEvent, useId, useState } from "react";

import { isStaleVersionError } from "../api/client";
import { ConfirmDialog } from "../components/ConfirmDialog";
import { FieldLabel } from "../components/FieldRequirement";
import { Icon } from "../components/Icon";
import { TextAreaField } from "../components/TextAreaField";
import { LINE_MAX_CHARS, PARAGRAPH_MAX_CHARS } from "../forms/textLimits";
import { ProblemAlert } from "../components/ProblemAlert";
import { SelectField } from "../components/SelectField";
import { LocalizedError } from "../errors";
import {
  activateEvaluationScheme,
  createEvaluationScheme,
  getEvaluationScheme,
  listEvaluationSchemes,
  updateEvaluationScheme,
  type DegreeLevel,
  type EvaluationSchemeCreate,
  type EvaluationSchemeRead,
  type EvaluationSchemeStatus,
  type EvaluationSchemeSummaryRead,
} from "../features/reviews/api";
import { useI18n } from "../i18n";
import { formatSchoolDateTime } from "../i18n/format";

type DraftDimension = {
  title: string;
  description: string;
  weightPercent: string;
};

function levelKey(level: DegreeLevel) {
  return level === "MASTER"
    ? ("p33.schemes.LEVEL.MASTER" as const)
    : ("p33.schemes.LEVEL.UNDERGRADUATE" as const);
}

function statusKey(status: EvaluationSchemeSummaryRead["status"]) {
  if (status === "ACTIVE") return "p33.schemes.STATUS.ACTIVE" as const;
  if (status === "RETIRED") return "p33.schemes.STATUS.RETIRED" as const;
  return "p33.schemes.STATUS.DRAFT" as const;
}

function SchemeDraftEditor({
  scheme,
  onChanged,
  onNotice,
}: {
  scheme: EvaluationSchemeRead;
  onChanged: () => Promise<void>;
  onNotice: (message: string) => void;
}) {
  const { t } = useI18n();
  const [title, setTitle] = useState(scheme.advisor_rubric.title);
  const [dimensions, setDimensions] = useState<DraftDimension[]>(
    (scheme.advisor_rubric.dimensions ?? []).map((item) => ({
      title: item.title,
      description: item.description,
      weightPercent: String(item.weight_percent),
    })),
  );
  const [busy, setBusy] = useState(false);
  const [confirming, setConfirming] = useState(false);
  const [activating, setActivating] = useState(false);
  const [error, setError] = useState<Error | null>(null);
  const [attempted, setAttempted] = useState(false);

  const total = dimensions.reduce(
    (sum, item) => sum + (Number(item.weightPercent) || 0),
    0,
  );
  const weightsValid =
    dimensions.length >= 1 &&
    dimensions.length <= 20 &&
    dimensions.every((item) => {
      const value = Number(item.weightPercent);
      return (
        Number.isInteger(value) &&
        value >= 1 &&
        value <= 100 &&
        item.weightPercent.trim() !== ""
      );
    }) &&
    total === 100;
  const fieldsValid =
    title.trim().length > 0 &&
    dimensions.every(
      (item) =>
        item.title.trim().length > 0 &&
        item.title.trim().length <= LINE_MAX_CHARS &&
        item.description.trim().length > 0 &&
        item.description.trim().length <= PARAGRAPH_MAX_CHARS,
    );

  function updateDimension(index: number, patch: Partial<DraftDimension>) {
    setDimensions((current) =>
      current.map((item, itemIndex) =>
        itemIndex === index ? { ...item, ...patch } : item,
      ),
    );
  }

  function addDimension() {
    setDimensions((current) => [
      ...current,
      { title: "", description: "", weightPercent: "0" },
    ]);
  }

  function removeDimension(index: number) {
    setDimensions((current) => current.filter((_, itemIndex) => itemIndex !== index));
  }

  function moveDimension(index: number, direction: -1 | 1) {
    setDimensions((current) => {
      const target = index + direction;
      if (target < 0 || target >= current.length) return current;
      const next = [...current];
      [next[index], next[target]] = [next[target], next[index]];
      return next;
    });
  }

  async function saveDraft(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    setAttempted(true);
    if (!weightsValid || !fieldsValid) return;
    setBusy(true);
    setError(null);
    onNotice("");
    try {
      await updateEvaluationScheme(scheme.id, {
        version: scheme.version,
        advisor_rubric: {
          title,
          dimensions: dimensions.map((item) => ({
            title: item.title,
            description: item.description,
            weight_percent: Number(item.weightPercent),
          })),
        },
      });
      onNotice(t("p33.schemes.saved"));
      await onChanged();
    } catch (caught) {
      setError(
        caught instanceof Error
          ? caught
          : new LocalizedError(t("p33.schemes.saveFailed")),
      );
    } finally {
      setBusy(false);
    }
  }

  async function activate() {
    setAttempted(true);
    if (!fieldsValid) return;
    setActivating(true);
    setError(null);
    onNotice("");
    try {
      await activateEvaluationScheme(scheme.id, { version: scheme.version });
      setConfirming(false);
      onNotice(t("p33.schemes.activatedNotice"));
      await onChanged();
    } catch (caught) {
      setConfirming(false);
      setError(
        caught instanceof Error
          ? caught
          : new LocalizedError(t("p33.schemes.activateFailed")),
      );
    } finally {
      setActivating(false);
    }
  }

  const errorMessage =
    error && isStaleVersionError(error)
      ? t("p33.schemes.stale")
      : t("p33.schemes.saveFailed");

  return (
    <form className="form-stack" onSubmit={(event) => void saveDraft(event)}>
      {error ? <ProblemAlert error={error} message={errorMessage} /> : null}
      <label>
        <FieldLabel label={t("p33.schemes.rubricTitle")} requirement="required" />
        <input
          aria-required="true"
          value={title}
          maxLength={LINE_MAX_CHARS}
          aria-invalid={attempted && !title.trim() ? true : undefined}
          aria-describedby={attempted && !title.trim() ? "scheme-title-error" : undefined}
          onChange={(event) => setTitle(event.target.value)}
        />
        {attempted && !title.trim() ? (
          <span className="field-error" id="scheme-title-error">
            {t("p33.schemes.fieldRequired")}
          </span>
        ) : null}
      </label>
      <div>
        <h3>{t("p33.schemes.dimensionsTitle")}</h3>
        <div className="page-stack">
          {dimensions.map((item, index) => (
            <div
              className="panel panel-note scheme-draft-dimension"
              key={`dimension-${index}`}
            >
              <div className="scheme-draft-dimension-head">
                <label>
                  <FieldLabel
                    label={t("p33.schemes.dimensionTitle", { number: index + 1 })}
                    requirement="required"
                  />
                  <input
                    aria-required="true"
                    value={item.title}
                    maxLength={LINE_MAX_CHARS}
                    aria-invalid={attempted && !item.title.trim() ? true : undefined}
                    aria-describedby={
                      attempted && !item.title.trim()
                        ? `scheme-dimension-title-error-${index}`
                        : undefined
                    }
                    onChange={(event) =>
                      updateDimension(index, { title: event.target.value })
                    }
                  />
                  {attempted && !item.title.trim() ? (
                    <span
                      className="field-error"
                      id={`scheme-dimension-title-error-${index}`}
                    >
                      {t("p33.schemes.fieldRequired")}
                    </span>
                  ) : null}
                </label>
                <label>
                  <FieldLabel
                    label={t("p33.schemes.dimensionWeight")}
                    requirement="required"
                  />
                  <input
                    type="number"
                    aria-required="true"
                    min={1}
                    max={100}
                    value={item.weightPercent}
                    onChange={(event) =>
                      updateDimension(index, {
                        weightPercent: event.target.value,
                      })
                    }
                  />
                </label>
              </div>
              <TextAreaField
                id={`scheme-dimension-description-${index}`}
                label={t("p33.schemes.dimensionDescription")}
                requirement="required"
                value={item.description}
                onChange={(value) =>
                  updateDimension(index, { description: value })
                }
                maxLength={PARAGRAPH_MAX_CHARS}
                rows={4}
                error={
                  attempted && !item.description.trim()
                    ? t("p33.schemes.fieldRequired")
                    : null
                }
                errorId={`scheme-dimension-description-error-${index}`}
              />
              <div className="button-row">
                <button
                  className="button button-secondary button-small"
                  type="button"
                  aria-label={t("p33.schemes.moveUp", { number: index + 1 })}
                  title={t("p33.schemes.moveUpTooltip")}
                  disabled={index === 0}
                  onClick={() => moveDimension(index, -1)}
                >
                  <Icon name="arrowUp" />
                </button>
                <button
                  className="button button-secondary button-small"
                  type="button"
                  aria-label={t("p33.schemes.moveDown", { number: index + 1 })}
                  title={t("p33.schemes.moveDownTooltip")}
                  disabled={index === dimensions.length - 1}
                  onClick={() => moveDimension(index, 1)}
                >
                  <Icon name="arrowDown" />
                </button>
                <button
                  className="button button-danger button-small"
                  type="button"
                  disabled={dimensions.length <= 1}
                  onClick={() => removeDimension(index)}
                >
                  {t("p33.schemes.remove")}
                </button>
              </div>
            </div>
          ))}
        </div>
        <button
          className="button button-secondary"
          type="button"
          onClick={addDimension}
        >
          {t("p33.schemes.addDimension")}
        </button>
      </div>
      <p className="field-help" role={weightsValid ? "status" : undefined}>
        {t("p33.schemes.weightSum", { total })}
      </p>
      {!weightsValid ? (
        <p className="inline-error" role="alert">
          {t("p33.schemes.weightSumInvalid")}
        </p>
      ) : null}
      <div className="button-row">
        <button
          className="button"
          type="submit"
          disabled={busy || !weightsValid}
        >
          {busy ? t("p33.schemes.saving") : t("p33.schemes.save")}
        </button>
        <button
          className="button button-secondary"
          type="button"
          disabled={busy || activating || !weightsValid}
          onClick={() => setConfirming(true)}
        >
          {t("p33.schemes.activate")}
        </button>
      </div>
      {confirming ? (
        <ConfirmDialog
          kicker={t("p33.schemes.detailKicker")}
          title={t("p33.schemes.activateTitle")}
          description={t("p33.schemes.activateDescription")}
          confirmLabel={t("p33.schemes.activateConfirm")}
          tone="primary"
          busy={activating}
          onConfirm={() => void activate()}
          onCancel={() => setConfirming(false)}
        />
      ) : null}
    </form>
  );
}

function SchemeDetail({
  schemeId,
  onChanged,
}: {
  schemeId: string;
  onChanged: () => Promise<void>;
}) {
  const { t, locale } = useI18n();
  const rubricTitleId = useId();
  const [notice, setNotice] = useState<string | null>(null);
  const detailQuery = useQuery({
    queryKey: ["evaluation-schemes", "detail", schemeId],
    queryFn: () => getEvaluationScheme(schemeId),
  });
  if (detailQuery.isPending) {
    return <p className="loading-line">{t("common.loading")}</p>;
  }
  if (detailQuery.isError) {
    return (
      <ProblemAlert error={detailQuery.error} message={t("p33.schemes.loadFailed")} />
    );
  }
  const scheme = detailQuery.data;
  const levelLabel = t(levelKey(scheme.level));
  const draft = scheme.status === "DRAFT";
  return (
    <section className="panel">
      <div className="panel-heading">
        <div>
          <p className="panel-kicker">{t("p33.schemes.detailKicker")}</p>
          <h2>
            {t("p33.schemes.detailTitle", {
              level: levelLabel,
              version: scheme.version_number,
            })}
          </h2>
          <p className="panel-note-copy">
            {t(statusKey(scheme.status))}
            {scheme.activated_at
              ? ` · ${t("p33.schemes.activated")} ${formatSchoolDateTime(
                  scheme.activated_at,
                  locale,
                )}`
              : ""}
            {scheme.retired_at
              ? ` · ${t("p33.schemes.retired")} ${formatSchoolDateTime(
                  scheme.retired_at,
                  locale,
                )}`
              : ""}
          </p>
        </div>
      </div>
      {notice ? (
        <p className="form-success" role="status">
          {notice}
        </p>
      ) : null}
      {draft ? (
        <SchemeDraftEditor
          key={`${scheme.id}:${scheme.version}`}
          scheme={scheme}
          onChanged={onChanged}
          onNotice={(message) => setNotice(message || null)}
        />
      ) : (
        <div className="page-stack">
          <p className="panel-note-copy">{t("p33.schemes.readOnly")}</p>
          <section className="scheme-rubric" aria-labelledby={rubricTitleId}>
            <header className="scheme-rubric-head">
              <p className="scheme-rubric-label">
                {t("p33.schemes.rubricTitle")}
              </p>
              <h3 className="scheme-rubric-title" id={rubricTitleId}>
                {scheme.advisor_rubric.title}
              </h3>
            </header>
            <ol className="scheme-rubric-dimensions">
              {(scheme.advisor_rubric.dimensions ?? []).map((dimension) => (
                <li className="scheme-rubric-dimension" key={dimension.id}>
                  <div className="scheme-rubric-dimension-head">
                    <span className="scheme-rubric-dimension-title">
                      {dimension.position}. {dimension.title}
                    </span>
                    <span className="scheme-rubric-dimension-weight">
                      {dimension.weight_percent}%
                    </span>
                  </div>
                  <p className="scheme-rubric-dimension-description readonly-text">
                    {dimension.description}
                  </p>
                </li>
              ))}
            </ol>
          </section>
        </div>
      )}
    </section>
  );
}

export function EvaluationSchemesPage() {
  const { t, locale } = useI18n();
  const queryClient = useQueryClient();
  const [selectedId, setSelectedId] = useState<string | null>(null);
  const [level, setLevel] = useState<DegreeLevel>("UNDERGRADUATE");
  const [sourceId, setSourceId] = useState("");
  const [listLevel, setListLevel] = useState<"" | DegreeLevel>("");
  const [listStatus, setListStatus] = useState<"" | EvaluationSchemeStatus>("");
  const [creating, setCreating] = useState(false);
  const [createError, setCreateError] = useState<Error | null>(null);
  const [notice, setNotice] = useState<string | null>(null);

  const schemesQuery = useQuery({
    queryKey: ["evaluation-schemes", "list", listLevel, listStatus],
    queryFn: () =>
      listEvaluationSchemes({
        level: listLevel || undefined,
        status: listStatus || undefined,
        limit: 100,
      }),
  });

  async function refresh() {
    await queryClient.invalidateQueries({ queryKey: ["evaluation-schemes"] });
  }

  const items = schemesQuery.data?.items ?? [];
  const sources = items.filter((item) => item.level === level);

  async function createDraft(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    setCreating(true);
    setCreateError(null);
    setNotice(null);
    const body: EvaluationSchemeCreate = sourceId
      ? { level, copy_from_scheme_id: sourceId }
      : {
          level,
          advisor_rubric: {
            title: "Advisor rubric",
            dimensions: [
              {
                title: "Overall quality",
                description: "Overall assessment of the work.",
                weight_percent: 100,
              },
            ],
          },
        };
    try {
      const created = await createEvaluationScheme(body);
      setSelectedId(created.id);
      setNotice(t("p33.schemes.created"));
      await refresh();
    } catch (caught) {
      setCreateError(
        caught instanceof Error
          ? caught
          : new LocalizedError(t("p33.schemes.createFailed")),
      );
    } finally {
      setCreating(false);
    }
  }

  return (
    <div className="page-stack">
      <section className="panel">
        <div className="panel-heading">
          <div>
            <p className="panel-kicker">{t("p33.schemes.kicker")}</p>
            <h2>{t("p33.schemes.title")}</h2>
            <p className="panel-note-copy">{t("p33.schemes.lede")}</p>
          </div>
        </div>
        {notice ? (
          <p className="form-success" role="status">
            {notice}
          </p>
        ) : null}
        <h3>{t("p33.schemes.createTitle")}</h3>
        <p className="panel-note-copy">{t("p33.schemes.createLede")}</p>
        {createError ? (
          <ProblemAlert error={createError} message={t("p33.schemes.createFailed")} />
        ) : null}
        <form className="form-stack" onSubmit={(event) => void createDraft(event)}>
          <SelectField
            label={t("p33.schemes.level")}
            requirement="required"
            value={level}
            onChange={(event) => {
              setLevel(event.target.value as DegreeLevel);
              setSourceId("");
            }}
            options={[
              { value: "UNDERGRADUATE", label: t("p33.schemes.LEVEL.UNDERGRADUATE") },
              { value: "MASTER", label: t("p33.schemes.LEVEL.MASTER") },
            ]}
          />
          <SelectField
            label={t("p33.schemes.source")}
            requirement="optional"
            value={sourceId}
            onChange={(event) => setSourceId(event.target.value)}
            options={[
              { value: "", label: t("p33.schemes.sourceNone") },
              ...sources.map((item) => ({
                value: item.id,
                label: `v${item.version_number} · ${item.advisor_rubric_title} (${item.status})`,
              })),
            ]}
          />
          <div>
            <button className="button" type="submit" disabled={creating}>
              {creating ? t("p33.schemes.creating") : t("p33.schemes.create")}
            </button>
          </div>
        </form>
      </section>

      <section className="panel">
        <div className="panel-heading">
          <div>
            <p className="panel-kicker">{t("p33.schemes.kicker")}</p>
            <h2>{t("p33.schemes.listTitle")}</h2>
          </div>
        </div>
        <div className="filter-row">
          <SelectField
            label={t("p33.schemes.filterLevel")}
            value={listLevel}
            onChange={(event) =>
              setListLevel(event.target.value as "" | DegreeLevel)
            }
            options={[
              { value: "", label: t("p33.schemes.allLevels") },
              { value: "UNDERGRADUATE", label: t("p33.schemes.LEVEL.UNDERGRADUATE") },
              { value: "MASTER", label: t("p33.schemes.LEVEL.MASTER") },
            ]}
          />
          <SelectField
            label={t("p33.schemes.filterStatus")}
            value={listStatus}
            onChange={(event) =>
              setListStatus(event.target.value as "" | EvaluationSchemeStatus)
            }
            options={[
              { value: "", label: t("common.allStatuses") },
              { value: "DRAFT", label: t("p33.schemes.STATUS.DRAFT") },
              { value: "ACTIVE", label: t("p33.schemes.STATUS.ACTIVE") },
              { value: "RETIRED", label: t("p33.schemes.STATUS.RETIRED") },
            ]}
          />
        </div>
        {schemesQuery.isError ? (
          <ProblemAlert
            error={schemesQuery.error}
            message={t("p33.schemes.loadFailed")}
          />
        ) : null}
        {schemesQuery.isPending ? (
          <p className="loading-line">{t("common.loading")}</p>
        ) : null}
        {!schemesQuery.isPending && items.length === 0 ? (
          <p className="panel-note-copy">{t("p33.schemes.noSchemes")}</p>
        ) : null}
        {items.length > 0 ? (
          <div className="table-wrap">
            <table className="data-table">
              <thead>
                <tr>
                  <th>{t("p33.schemes.level")}</th>
                  <th>{t("p33.schemes.version")}</th>
                  <th>{t("p33.schemes.status")}</th>
                  <th>{t("p33.schemes.advisorRubric")}</th>
                  <th>{t("p33.schemes.activated")}</th>
                  <th />
                </tr>
              </thead>
              <tbody>
                {items.map((item) => (
                  <tr key={item.id}>
                    <td>{t(levelKey(item.level))}</td>
                    <td>v{item.version_number}</td>
                    <td>{t(statusKey(item.status))}</td>
                    <td>
                      {item.advisor_rubric_title}
                      <span className="cell-subtitle">
                        {t("p33.schemes.dimensionCount", {
                          count: item.advisor_dimension_count,
                        })}
                      </span>
                    </td>
                    <td>
                      {item.activated_at
                        ? formatSchoolDateTime(item.activated_at, locale)
                        : "—"}
                    </td>
                    <td>
                      <button
                        className="button button-secondary button-small"
                        type="button"
                        aria-label={t("p33.schemes.openFor", {
                          level: t(levelKey(item.level)),
                          version: item.version_number,
                        })}
                        onClick={() => setSelectedId(item.id)}
                      >
                        {t("p33.schemes.open")}
                      </button>
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        ) : null}
      </section>

      {selectedId ? (
        <SchemeDetail schemeId={selectedId} onChanged={refresh} />
      ) : null}
    </div>
  );
}
