import { type FormEvent, useState } from "react";

import { Drawer } from "../../components/Drawer";
import { FieldLabel } from "../../components/FieldRequirement";
import { TextAreaField } from "../../components/TextAreaField";
import { CODE_MAX_CHARS, EMAIL_MAX_CHARS, LINE_MAX_CHARS, PARAGRAPH_MAX_CHARS, REFERENCE_MAX_CHARS } from "../../forms/textLimits";
import { ProblemAlert } from "../../components/ProblemAlert";
import { Tabs } from "../../components/Tabs";
import { tabPanelProps } from "../../components/tabIds";
import { LocalizedError } from "../../errors";
import { createPerson as createPersonRequest } from "../../features/directory/api";
import { useI18n } from "../../i18n";
import { ROLE_DESCRIPTION_KEYS } from "../../i18n/labels";
import { ROLE_LABEL_KEYS } from "../../i18n/roles";
import type { Role } from "../../auth/session";
import {
  RELATIONSHIP_KEYS,
  creationRoleScopeMissing,
  type DirectoryArea,
  type DirectoryDegree,
  type PersonRelationship,
  type RoleOption,
} from "./directoryRules";

type DirectoryCreateDrawerProps = {
  degrees: DirectoryDegree[];
  areas: DirectoryArea[];
  roleOptions: RoleOption[];
  busy: boolean;
  setBusy: (busy: boolean) => void;
  error: Error | null;
  setError: (error: Error | null) => void;
  setNotice: (notice: string | null) => void;
  onClose: () => void;
  onCreated: (email: string) => Promise<void>;
};

export function DirectoryCreateDrawer({
  degrees,
  areas,
  roleOptions,
  busy,
  setBusy,
  error,
  setError,
  setNotice,
  onClose,
  onCreated,
}: DirectoryCreateDrawerProps) {
  const { t } = useI18n();
  const [tab, setTab] = useState<
    "identity" | "profile" | "responsibilities"
  >("identity");
  const [firstName, setFirstName] = useState("");
  const [lastName, setLastName] = useState("");
  const [email, setEmail] = useState("");
  const [idCard, setIdCard] = useState("");
  const [loginId, setLoginId] = useState("");
  const [relationship, setRelationship] =
    useState<PersonRelationship>("TEACHER");
  const [fullTime, setFullTime] = useState(true);
  const [areaIds, setAreaIds] = useState<string[]>([]);
  const [degreeIds, setDegreeIds] = useState<string[]>([]);
  const [staffPosition, setStaffPosition] = useState("");
  const [staffUnit, setStaffUnit] = useState("");
  const [staffEmployeeId, setStaffEmployeeId] = useState("");
  const [registrar, setRegistrar] = useState("");
  const [studentDegree, setStudentDegree] = useState("");
  const [organisation, setOrganisation] = useState("");
  const [notes, setNotes] = useState("");
  const [selectedRoles, setSelectedRoles] = useState<Role[]>([]);
  const [roleScopes, setRoleScopes] = useState<Record<string, string[]>>({});

  const singleDegrees = degrees.filter((degree) => degree.kind === "SINGLE");
  const responsibilityOptions = roleOptions.filter((option) => {
    if (relationship === "TEACHER") {
      return (
        option.value === "VICEDEAN" ||
        option.value === "DEGREE_COORDINATOR"
      );
    }
    if (relationship === "STAFF") {
      return option.value === "SUPERUSER" || option.value === "CLERK_ADMIN";
    }
    return false;
  });
  const creationScopeMissing = creationRoleScopeMissing(
    selectedRoles,
    roleScopes,
  );

  function selectCreationRole(role: Role | null) {
    setSelectedRoles(role ? [role] : []);
    if (role !== "DEGREE_COORDINATOR") setRoleScopes({});
  }

  async function submit(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    const missingIdentity =
      !firstName.trim() || !lastName.trim() || !email.trim();
    const missingProfile =
      (relationship === "STUDENT" && !studentDegree) ||
      (relationship === "EXTERNAL" && !organisation.trim());
    if (missingIdentity || missingProfile || creationScopeMissing) {
      setTab(
        missingIdentity
          ? "identity"
          : missingProfile
            ? "profile"
            : "responsibilities",
      );
      setError(new LocalizedError(t("directory.createRequired")));
      return;
    }
    setBusy(true);
    setError(null);
    setNotice(null);
    try {
      const grants = selectedRoles.map((role) => ({
        role,
        degree_ids:
          role === "DEGREE_COORDINATOR" ? (roleScopes[role] ?? []) : [],
      }));
      const data = await createPersonRequest({
        first_name: firstName,
        last_name: lastName,
        email,
        id_card_number: idCard || undefined,
        relationship,
        login_id: loginId || undefined,
        access_roles: grants,
        staff:
          relationship === "STAFF"
            ? {
                position: staffPosition || undefined,
                organisational_unit: staffUnit || undefined,
                employee_id: staffEmployeeId || undefined,
                status: "ACTIVE",
              }
            : undefined,
        teacher:
          relationship === "TEACHER"
            ? {
                full_time: fullTime,
                area_ids: areaIds,
                degree_ids: degreeIds,
                status: "ACTIVE",
              }
            : undefined,
        student:
          relationship === "STUDENT"
            ? {
                registrar_user_id: registrar,
                degree_id: studentDegree,
                status: "ACTIVE",
              }
            : undefined,
        external:
          relationship === "EXTERNAL"
            ? {
                organisation,
                notes: notes || undefined,
                status: "ACTIVE",
              }
            : undefined,
      });
      await onCreated(data.email ?? email);
    } catch (caught) {
      setError(
        caught instanceof Error
          ? caught
          : new LocalizedError(t("directory.createFailed")),
      );
    } finally {
      setBusy(false);
    }
  }

  return (
    <Drawer
      titleId="create-person-title"
      kicker={t("directory.createKicker")}
      title={t("directory.createTitle")}
      description={t("directory.createHelp")}
      onClose={onClose}
      onSubmit={(event) => void submit(event)}
      wide
      beforeForm={
        <Tabs
          id="directory-create"
          variant="drawer"
          label={t("directory.addTabs")}
          value={tab}
          onChange={setTab}
          items={[
            { value: "identity", label: t("directory.addTab.identity") },
            { value: "profile", label: t("directory.addTab.profile") },
            {
              value: "responsibilities",
              label: t("directory.addTab.responsibilities"),
            },
          ]}
        />
      }
      footer={
        <>
          {creationScopeMissing ? (
            <span className="save-state changed">
              {t("directory.roleScopeRequired")}
            </span>
          ) : null}
          <button
            className="button button-secondary"
            type="button"
            onClick={onClose}
            disabled={busy}
          >
            {t("common.cancel")}
          </button>
          <button
            className="button"
            type="submit"
            disabled={busy || creationScopeMissing}
          >
            {busy ? t("common.working") : t("directory.createAction")}
          </button>
        </>
      }
    >
      {error ? <ProblemAlert error={error} /> : null}

      {tab === "identity" ? (
        <section
          className="drawer-tab-panel"
          {...tabPanelProps("directory-create", "identity")}
        >
          <p className="drawer-section-title">
            {t("directory.sectionIdentity")}
          </p>
          <div className="form-grid">
            <label>
              <FieldLabel label={t("adminUsers.firstName")} requirement="required" />
              <input
                required
                maxLength={CODE_MAX_CHARS}
                value={firstName}
                onChange={(event) => setFirstName(event.target.value)}
              />
            </label>
            <label>
              <FieldLabel label={t("adminUsers.lastName")} requirement="required" />
              <input
                required
                maxLength={CODE_MAX_CHARS}
                value={lastName}
                onChange={(event) => setLastName(event.target.value)}
              />
            </label>
            <label className="field-span">
              <FieldLabel label={t("adminUsers.email")} requirement="required" />
              <input
                required
                type="email"
                maxLength={EMAIL_MAX_CHARS}
                value={email}
                onChange={(event) => setEmail(event.target.value)}
              />
            </label>
            <label>
              <FieldLabel label={t("adminUsers.idCardNumber")} requirement="optional" />
              <input
                maxLength={CODE_MAX_CHARS}
                value={idCard}
                onChange={(event) => setIdCard(event.target.value)}
              />
            </label>
            {relationship !== "EXTERNAL" ? (
              <label>
                <FieldLabel label={t("directory.loginId")} requirement="optional" />
                <input
                  maxLength={REFERENCE_MAX_CHARS}
                value={loginId}
                  placeholder={t("directory.loginIdAuto")}
                  onChange={(event) => setLoginId(event.target.value)}
                />
                <span className="field-help">
                  {t("directory.loginIdHelp")}
                </span>
              </label>
            ) : null}
          </div>
        </section>
      ) : null}

      {tab === "profile" ? (
        <section
          className="drawer-tab-panel"
          {...tabPanelProps("directory-create", "profile")}
        >
          <p className="drawer-section-title">
            {t("directory.sectionProfile")}
          </p>
          <label>
            <FieldLabel label={t("directory.profileKind")} requirement="required" />
            <select
              value={relationship}
              aria-required="true"
              onChange={(event) => {
                setRelationship(
                  event.target.value as PersonRelationship,
                );
                setSelectedRoles([]);
                setRoleScopes({});
              }}
            >
              {(Object.keys(RELATIONSHIP_KEYS) as PersonRelationship[]).map(
                (value) => (
                  <option key={value} value={value}>
                    {t(RELATIONSHIP_KEYS[value])}
                  </option>
                ),
              )}
            </select>
          </label>

          {relationship === "STAFF" ? (
            <div className="form-grid">
              <label>
                <FieldLabel label={t("people.staff.position")} requirement="optional" />
                <input
                  maxLength={REFERENCE_MAX_CHARS}
                value={staffPosition}
                  onChange={(event) => setStaffPosition(event.target.value)}
                />
              </label>
              <label>
                <FieldLabel label={t("people.staff.unit")} requirement="optional" />
                <input
                  maxLength={REFERENCE_MAX_CHARS}
                value={staffUnit}
                  onChange={(event) => setStaffUnit(event.target.value)}
                />
              </label>
              <label>
                <FieldLabel label={t("people.staff.employeeId")} requirement="optional" />
                <input
                  maxLength={REFERENCE_MAX_CHARS}
                value={staffEmployeeId}
                  onChange={(event) =>
                    setStaffEmployeeId(event.target.value)
                  }
                />
              </label>
            </div>
          ) : null}

          {relationship === "TEACHER" ? (
            <>
              <label className="checkbox-row field-span">
                <input
                  type="checkbox"
                  checked={fullTime}
                  onChange={(event) => setFullTime(event.target.checked)}
                />
                <span>{t("people.teacher.fullTime")}</span>
              </label>
              <fieldset className="checkbox-panel field-span">
                <legend><FieldLabel label={t("people.teacher.areas")} requirement="optional" /></legend>
                <div className="checkbox-grid">
                  {areas.map((area) => (
                    <label className="checkbox-row" key={area.id}>
                      <input
                        type="checkbox"
                        checked={areaIds.includes(area.id)}
                        onChange={(event) =>
                          setAreaIds((current) =>
                            event.target.checked
                              ? [...current, area.id]
                              : current.filter((id) => id !== area.id),
                          )
                        }
                      />
                      <span title={area.name}>{area.code}</span>
                    </label>
                  ))}
                </div>
              </fieldset>
              <fieldset className="checkbox-panel field-span">
                <legend><FieldLabel label={t("people.teacher.degrees")} requirement="optional" /></legend>
                <div className="checkbox-grid">
                  {singleDegrees.map((degree) => (
                    <label className="checkbox-row" key={degree.id}>
                      <input
                        type="checkbox"
                        checked={degreeIds.includes(degree.id)}
                        onChange={(event) =>
                          setDegreeIds((current) =>
                            event.target.checked
                              ? [...current, degree.id]
                              : current.filter((id) => id !== degree.id),
                          )
                        }
                      />
                      <span title={degree.name}>{degree.code}</span>
                    </label>
                  ))}
                </div>
              </fieldset>
            </>
          ) : null}

          {relationship === "STUDENT" ? (
            <>
              <label>
                <FieldLabel label={t("people.student.registrar")} requirement="optional" />
                <input
                  maxLength={REFERENCE_MAX_CHARS}
                value={registrar}
                  onChange={(event) => setRegistrar(event.target.value)}
                />
              </label>
              <label>
                <FieldLabel label={t("people.student.degree")} requirement="required" />
                <select
                  required
                  value={studentDegree}
                  onChange={(event) => setStudentDegree(event.target.value)}
                >
                  <option value="">{t("common.select")}</option>
                  {degrees.map((degree) => (
                    <option
                      value={degree.id}
                      key={degree.id}
                      title={degree.name}
                    >
                      {degree.code}
                    </option>
                  ))}
                </select>
              </label>
            </>
          ) : null}

          {relationship === "EXTERNAL" ? (
            <>
              <label>
                <FieldLabel label={t("people.external.organisation")} requirement="required" />
                <input
                  required
                  maxLength={LINE_MAX_CHARS}
                value={organisation}
                  onChange={(event) => setOrganisation(event.target.value)}
                />
              </label>
              <TextAreaField
                label={t("people.external.notes")}
                requirement="optional"
                value={notes}
                onChange={setNotes}
                maxLength={PARAGRAPH_MAX_CHARS}
                rows={4}
              />
            </>
          ) : null}
        </section>
      ) : null}

      {tab === "responsibilities" ? (
        <section
          className="drawer-tab-panel"
          {...tabPanelProps("directory-create", "responsibilities")}
        >
          <p className="drawer-section-title">
            {t("directory.optionalResponsibilities")}
          </p>
          {responsibilityOptions.length > 0 ? (
            <fieldset className="checkbox-panel field-span">
              <legend><FieldLabel label={t("directory.responsibilities")} requirement="optional" /></legend>
              <label className="checkbox-row">
                <input
                  type="radio"
                  name="create-role"
                  checked={selectedRoles.length === 0}
                  onChange={() => selectCreationRole(null)}
                />
                <span>{t("common.none")}</span>
              </label>
              {responsibilityOptions.map((option) => (
                <div key={option.value}>
                  <label className="checkbox-row">
                    <input
                      type="radio"
                      name="create-role"
                      checked={selectedRoles.includes(option.value)}
                      onChange={() => selectCreationRole(option.value)}
                    />
                    <span>
                      {t(ROLE_LABEL_KEYS[option.value])}
                      <small>{t(ROLE_DESCRIPTION_KEYS[option.value])}</small>
                    </span>
                  </label>
                  {option.value === "DEGREE_COORDINATOR" &&
                  selectedRoles.includes(option.value) ? (
                    <fieldset
                      className="role-editor"
                      aria-describedby={
                        creationScopeMissing
                          ? "create-degree-scope-error"
                          : undefined
                      }
                    >
                      <legend><FieldLabel label={t("adminUsers.degreeScope")} requirement="required" /></legend>
                      {degrees.map((degree) => (
                        <label className="checkbox-row" key={degree.id}>
                          <input
                            type="checkbox"
                            checked={(
                              roleScopes[option.value] ?? []
                            ).includes(degree.id)}
                            onChange={() => {
                              setRoleScopes((current) => {
                                const selected =
                                  current[option.value] ?? [];
                                return {
                                  ...current,
                                  [option.value]: selected.includes(
                                    degree.id,
                                  )
                                    ? selected.filter(
                                        (id) => id !== degree.id,
                                      )
                                    : [...selected, degree.id],
                                };
                              });
                            }}
                          />
                          <span title={degree.name}>{degree.code}</span>
                        </label>
                      ))}
                      {creationScopeMissing ? (
                        <span
                          className="field-error"
                          role="alert"
                          id="create-degree-scope-error"
                        >
                          {t("directory.roleScopeRequired")}
                        </span>
                      ) : null}
                    </fieldset>
                  ) : null}
                </div>
              ))}
            </fieldset>
          ) : (
            <p className="muted">{t("directory.noResponsibilities")}</p>
          )}
        </section>
      ) : null}
    </Drawer>
  );
}
