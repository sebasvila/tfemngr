import { type FormEvent, useState } from "react";

import { isStaleVersionError } from "../../api/client";
import type { Role } from "../../auth/session";
import { Drawer } from "../../components/Drawer";
import { FieldLabel } from "../../components/FieldRequirement";
import { TextAreaField } from "../../components/TextAreaField";
import { CODE_MAX_CHARS, EMAIL_MAX_CHARS, LINE_MAX_CHARS, PARAGRAPH_MAX_CHARS, REFERENCE_MAX_CHARS } from "../../forms/textLimits";
import { ProblemAlert } from "../../components/ProblemAlert";
import { Tabs } from "../../components/Tabs";
import { tabPanelProps } from "../../components/tabIds";
import { LocalizedError } from "../../errors";
import {
  addPersonProfile,
  changeProfileStatus,
  replacePersonRoles,
  updateExternalPerson,
  updatePerson,
  updateStaffProfile,
  updateStudent,
  updateTeacher,
} from "../../features/directory/api";
import { useI18n } from "../../i18n";
import { ROLE_DESCRIPTION_KEYS } from "../../i18n/labels";
import { ROLE_LABEL_KEYS } from "../../i18n/roles";
import type { TranslationKey } from "../../i18n/resources";
import {
  OPTIONAL_ROLES,
  RELATIONSHIP_KEYS,
  ROLE_PROFILE_TYPE,
  STATE_KEYS,
  accountOptionalRoles,
  baselineRoles,
  draftRolesFor,
  editRoleScopeMissing,
  missingProfileKinds,
  sameStrings,
  type DirectoryArea,
  type DirectoryDegree,
  type DirectoryPerson,
  type PersonRelationship,
  type RoleOption,
} from "./directoryRules";

type DirectoryEditDrawerProps = {
  person: DirectoryPerson;
  degrees: DirectoryDegree[];
  areas: DirectoryArea[];
  roleOptions: RoleOption[];
  roleLabel: Map<Role, string>;
  busy: boolean;
  setBusy: (busy: boolean) => void;
  error: Error | null;
  setError: (error: Error | null) => void;
  setNotice: (notice: string | null) => void;
  onClose: () => void;
  onSaved: (name: string) => Promise<void>;
  onProfileAdded: (name: string) => Promise<void>;
  onStale: (error: Error) => Promise<void>;
  onRefresh: () => Promise<void>;
};

export function DirectoryEditDrawer({
  person,
  degrees,
  areas,
  roleOptions,
  roleLabel,
  busy,
  setBusy,
  error,
  setError,
  setNotice,
  onClose,
  onSaved,
  onProfileAdded,
  onStale,
  onRefresh,
}: DirectoryEditDrawerProps) {
  const { t } = useI18n();
  const [editTab, setEditTab] = useState<
    "identity" | "profiles" | "responsibilities"
  >("identity");
  const [editFirstName, setEditFirstName] = useState(person.first_name);
  const [editLastName, setEditLastName] = useState(person.last_name);
  const [editEmail, setEditEmail] = useState(person.email ?? "");
  const [editIdCard, setEditIdCard] = useState(
    person.id_card_number ?? "",
  );
  const editVersion = person.version;
  const [editRoles, setEditRoles] = useState<Role[]>(
    (person.account?.role_grants ?? [])
      .map((grant) => grant.role)
      .filter((role): role is Role => OPTIONAL_ROLES.has(role)),
  );
  const [editScopes, setEditScopes] = useState<Record<string, string[]>>(
    Object.fromEntries(
      (person.account?.role_grants ?? [])
        .filter((grant) => OPTIONAL_ROLES.has(grant.role))
        .map((grant) => [grant.role, [...(grant.degree_ids ?? [])]]),
    ),
  );
  const editAccountVersion = person.account?.version ?? 1;
  const [editStaffPosition, setEditStaffPosition] = useState(
    person.staff?.position ?? "",
  );
  const [editStaffUnit, setEditStaffUnit] = useState(
    person.staff?.organisational_unit ?? "",
  );
  const [editStaffEmployeeId, setEditStaffEmployeeId] = useState(
    person.staff?.employee_id ?? "",
  );
  const [editFullTime, setEditFullTime] = useState(
    person.teacher?.full_time ?? true,
  );
  const [editAreaIds, setEditAreaIds] = useState<string[]>([
    ...(person.teacher?.area_ids ?? []),
  ]);
  const [editDegreeIds, setEditDegreeIds] = useState<string[]>([
    ...(person.teacher?.degree_ids ?? []),
  ]);
  const [editRegistrar, setEditRegistrar] = useState(
    person.student?.registrar_user_id ?? "",
  );
  const [editStudentDegree, setEditStudentDegree] = useState(
    person.student?.degree_id ?? "",
  );
  const [editOrganisation, setEditOrganisation] = useState(
    person.external?.organisation ?? "",
  );
  const [editNotes, setEditNotes] = useState(person.external?.notes ?? "");
  const [addKind, setAddKind] = useState<PersonRelationship>(
    missingProfileKinds(person)[0] ?? "STAFF",
  );
  const [addOrganisation, setAddOrganisation] = useState("");
  const [addStudentDegree, setAddStudentDegree] = useState("");
  const [editStatuses, setEditStatuses] = useState<
    Record<string, "ACTIVE" | "DISABLED">
  >(
    Object.fromEntries(
      (person.profiles ?? []).map((profile) => [
        profile.kind,
        profile.status,
      ]),
    ),
  );

  const singleDegrees = degrees.filter((degree) => degree.kind === "SINGLE");
  const missingEditProfiles = missingProfileKinds(person);

  function identityChanged(): boolean {
    return (
      editFirstName !== person.first_name ||
      editLastName !== person.last_name ||
      editEmail !== (person.email ?? "") ||
      editIdCard !== (person.id_card_number ?? "")
    );
  }

  function profileChanged(kind: PersonRelationship): boolean {
    if (kind === "STAFF" && person.staff) {
      return (
        editStaffPosition !== (person.staff.position ?? "") ||
        editStaffUnit !== (person.staff.organisational_unit ?? "") ||
        editStaffEmployeeId !== (person.staff.employee_id ?? "")
      );
    }
    if (kind === "TEACHER" && person.teacher) {
      return (
        editFullTime !== person.teacher.full_time ||
        !sameStrings(
          [...editAreaIds].sort(),
          [...person.teacher.area_ids].sort(),
        ) ||
        !sameStrings(
          [...editDegreeIds].sort(),
          [...person.teacher.degree_ids].sort(),
        )
      );
    }
    if (kind === "STUDENT" && person.student) {
      return (
        editRegistrar !== (person.student.registrar_user_id ?? "") ||
        editStudentDegree !== person.student.degree_id
      );
    }
    if (kind === "EXTERNAL" && person.external) {
      return (
        editOrganisation !== (person.external.organisation ?? "") ||
        editNotes !== (person.external.notes ?? "")
      );
    }
    return false;
  }

  function statusChanged(kind: PersonRelationship): boolean {
    const profile = (person.profiles ?? []).find(
      (item) => item.kind === kind,
    );
    return Boolean(
      profile && (editStatuses[kind] ?? profile.status) !== profile.status,
    );
  }

  function effectiveProfileStatus(
    kind: PersonRelationship,
  ): "ACTIVE" | "DISABLED" | null {
    const profile = (person.profiles ?? []).find(
      (item) => item.kind === kind,
    );
    return editStatuses[kind] ?? profile?.status ?? null;
  }

  function effectiveActiveInternalProfiles(): number {
    return (["STAFF", "TEACHER", "STUDENT"] as const).filter(
      (kind) => effectiveProfileStatus(kind) === "ACTIVE",
    ).length;
  }

  function canDisableProfile(kind: PersonRelationship): boolean {
    if (kind === "EXTERNAL") return false;
    if (effectiveProfileStatus(kind) !== "ACTIVE") return false;
    if (effectiveActiveInternalProfiles() <= 1) return false;
    return !(
      kind === "STAFF" &&
      Boolean(person.account?.is_last_active_superuser)
    );
  }

  function profileDisableBlockedReason(
    kind: PersonRelationship,
  ): TranslationKey | null {
    if (effectiveProfileStatus(kind) !== "ACTIVE") return null;
    if (kind === "STAFF" && person.account?.is_last_active_superuser) {
      return "directory.profileDisableBlockedLastSuperuser";
    }
    if (effectiveActiveInternalProfiles() <= 1) {
      return person.account && person.account.state !== "DISABLED"
        ? "directory.profileDisableBlockedLastActiveAccount"
        : "directory.profileDisableBlockedLastActive";
    }
    return null;
  }

  function roleScopeMissing(): boolean {
    return editRoleScopeMissing(
      effectiveProfileStatus("TEACHER"),
      editRoles,
      editScopes,
    );
  }

  function addProfileBlocked(): boolean {
    if (addKind === "STUDENT") return !addStudentDegree;
    if (addKind === "EXTERNAL") return !addOrganisation.trim();
    return false;
  }

  function rolesChanged(): boolean {
    if (!person.account) return false;
    const original = new Map(
      person.account.role_grants
        .filter((grant) => OPTIONAL_ROLES.has(grant.role))
        .map((grant) => [
          grant.role,
          [...(grant.degree_ids ?? [])].sort(),
        ]),
    );
    const next = new Map(
      editRoles.map((role) => [role, [...(editScopes[role] ?? [])].sort()]),
    );
    if (original.size !== next.size) return true;
    for (const [role, scopes] of next) {
      if (
        !original.has(role) ||
        !sameStrings(original.get(role) ?? [], scopes)
      ) {
        return true;
      }
    }
    return false;
  }

  function hasEditChanges(): boolean {
    return (
      identityChanged() ||
      profileChanged("STAFF") ||
      profileChanged("TEACHER") ||
      profileChanged("STUDENT") ||
      profileChanged("EXTERNAL") ||
      statusChanged("STAFF") ||
      statusChanged("TEACHER") ||
      statusChanged("STUDENT") ||
      rolesChanged()
    );
  }

  function removeDraftRolesFor(kind: PersonRelationship): void {
    const removed = draftRolesFor(editRoles, kind);
    setEditRoles((current) =>
      current.filter((role) => ROLE_PROFILE_TYPE[role] !== kind),
    );
    setEditScopes((current) => {
      const next = { ...current };
      for (const role of removed) {
        delete next[role];
      }
      return next;
    });
  }

  function selectEditRole(kind: PersonRelationship, role: Role | null) {
    setEditRoles((current) => {
      const withoutKind = current.filter(
        (item) => ROLE_PROFILE_TYPE[item] !== kind,
      );
      return role ? [...withoutKind, role] : withoutKind;
    });
    if (kind === "TEACHER" && role !== "DEGREE_COORDINATOR") {
      setEditScopes((current) => {
        const next = { ...current };
        delete next.DEGREE_COORDINATOR;
        return next;
      });
    }
  }

  function toggleRoleScope(role: Role, degreeId: string) {
    setEditScopes((current) => {
      const selected = current[role] ?? [];
      return {
        ...current,
        [role]: selected.includes(degreeId)
          ? selected.filter((item) => item !== degreeId)
          : [...selected, degreeId],
      };
    });
  }

  function profileStatusField(kind: PersonRelationship) {
    const status = effectiveProfileStatus(kind);
    if (!status) return null;
    if (kind === "EXTERNAL") {
      return (
        <div className="profile-status-field">
          <span className="profile-status-label">
            {t("directory.profileStatus")}
          </span>
          <span className="status-badge status-badge-ok">
            {t("directory.profileActive")}
          </span>
          <span className="field-help">
            {t("directory.externalAlwaysActive")}
          </span>
        </div>
      );
    }
    const blockedReason = profileDisableBlockedReason(kind);
    if (status === "ACTIVE" && !canDisableProfile(kind)) {
      return (
        <div className="profile-status-field">
          <span className="profile-status-label">
            {t("directory.profileStatus")}
          </span>
          <span className="status-badge status-badge-ok">
            {t("directory.profileActive")}
          </span>
          {blockedReason ? (
            <span className="field-help">{t(blockedReason)}</span>
          ) : null}
        </div>
      );
    }
    return (
      <div className="profile-status-field">
        <span className="profile-status-label">
          {t("directory.profileStatus")}
        </span>
        <label className="checkbox-row">
          <input
            type="checkbox"
            checked={status === "ACTIVE"}
            onChange={(event) => {
              const next = event.target.checked ? "ACTIVE" : "DISABLED";
              setEditStatuses((current) => ({
                ...current,
                [kind]: next,
              }));
              if (next === "DISABLED") {
                removeDraftRolesFor(kind);
              }
            }}
          />
          <span>{t("directory.profileEnabledLabel")}</span>
        </label>
        {status === "DISABLED" &&
        accountOptionalRoles(person, kind).length > 0 ? (
          <div className="profile-role-loss-warning">
            <span className="field-help">
              {t("directory.rolesRemovedOnDisable")}
            </span>
            <span className="role-tags">
              {accountOptionalRoles(person, kind).map((role) => (
                <span className="role-tag" key={role}>
                  {roleLabel.get(role) ?? t(ROLE_LABEL_KEYS[role])}
                </span>
              ))}
            </span>
          </div>
        ) : null}
      </div>
    );
  }

  async function savePerson(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    if (!hasEditChanges() || roleScopeMissing()) return;
    setBusy(true);
    setError(null);
    setNotice(null);
    let current = person;
    const versions = new Map<PersonRelationship, number>(
      (person.profiles ?? []).map((profile) => [profile.kind, profile.version]),
    );
    try {
      if (identityChanged()) {
        current = await updatePerson(person.id, {
          first_name: editFirstName,
          last_name: editLastName,
          email: editEmail,
          id_card_number: editIdCard,
          version: editVersion,
        });
      }

      if (person.staff && profileChanged("STAFF")) {
        current = await updateStaffProfile(person.id, {
          position: editStaffPosition || null,
          organisational_unit: editStaffUnit || null,
          employee_id: editStaffEmployeeId || null,
          version: person.staff.version,
        });
        if (current.staff) versions.set("STAFF", current.staff.version);
      }

      if (person.teacher && profileChanged("TEACHER")) {
        const data = await updateTeacher(person.teacher.id, {
          full_time: editFullTime,
          area_ids: editAreaIds,
          degree_ids: editDegreeIds,
          version: person.teacher.version,
        });
        versions.set("TEACHER", data.version);
      }

      if (person.student && profileChanged("STUDENT")) {
        const data = await updateStudent(person.student.id, {
          registrar_user_id: editRegistrar || null,
          degree_id: editStudentDegree,
          version: person.student.version,
        });
        versions.set("STUDENT", data.version);
      }

      if (person.external && profileChanged("EXTERNAL")) {
        const data = await updateExternalPerson(person.external.id, {
          organisation: editOrganisation || null,
          notes: editNotes || null,
          version: person.external.version,
        });
        versions.set("EXTERNAL", data.version);
      }

      const statusKinds = ["STAFF", "TEACHER", "STUDENT"] as const;
      const enabledKinds = statusKinds.filter(
        (kind) =>
          statusChanged(kind) && editStatuses[kind] === "ACTIVE",
      );
      const disabledKinds = statusKinds.filter(
        (kind) =>
          statusChanged(kind) && editStatuses[kind] === "DISABLED",
      );
      for (const kind of [...enabledKinds, ...disabledKinds]) {
        const desired = editStatuses[kind];
        const profile = (current.profiles ?? []).find(
          (item) => item.kind === kind,
        );
        if (!desired || !profile) continue;
        current = await changeProfileStatus(
          person.id,
          kind,
          desired,
          versions.get(kind) ?? profile.version,
        );
        for (const updated of current.profiles ?? []) {
          versions.set(updated.kind, updated.version);
        }
      }

      if (rolesChanged() && current.account) {
        const grants = editRoles.map((role) => ({
          role,
          degree_ids:
            role === "DEGREE_COORDINATOR" ? (editScopes[role] ?? []) : [],
        }));
        current = await replacePersonRoles(person.id, {
          grants,
          version: current.account.version ?? editAccountVersion,
        });
      }

      await onSaved(current.display_name);
    } catch (caught) {
      const next =
        caught instanceof Error
          ? caught
          : new LocalizedError(t("directory.personUpdateFailed"));
      if (isStaleVersionError(caught)) {
        await onStale(next);
      } else {
        setError(next);
        await onRefresh();
      }
    } finally {
      setBusy(false);
    }
  }

  async function addProfile(event?: FormEvent<HTMLFormElement>) {
    event?.preventDefault();
    if (addProfileBlocked()) return;
    setBusy(true);
    setError(null);
    setNotice(null);
    try {
      const body: {
        kind: PersonRelationship;
        staff?: { status: "ACTIVE" };
        teacher?: { full_time: boolean; status: "ACTIVE" };
        student?: { degree_id: string; status: "ACTIVE" };
        external?: { organisation: string; status: "ACTIVE" };
      } = { kind: addKind };
      if (addKind === "STAFF") body.staff = { status: "ACTIVE" };
      if (addKind === "TEACHER") {
        body.teacher = { full_time: true, status: "ACTIVE" };
      }
      if (addKind === "STUDENT") {
        body.student = { degree_id: addStudentDegree, status: "ACTIVE" };
      }
      if (addKind === "EXTERNAL") {
        body.external = { organisation: addOrganisation, status: "ACTIVE" };
      }
      const data = await addPersonProfile(person.id, body);
      await onProfileAdded(data.display_name);
    } catch (caught) {
      const next =
        caught instanceof Error
          ? caught
          : new LocalizedError(t("directory.profileAddFailed"));
      if (isStaleVersionError(caught)) {
        await onStale(next);
      } else {
        setError(next);
        await onRefresh();
      }
    } finally {
      setBusy(false);
    }
  }

  const editRoleGroups: Array<{
    kind: "STAFF" | "TEACHER";
    active: boolean;
    locked: boolean;
    selected: Role[];
    options: RoleOption[];
  }> = [];
  if (person.account) {
    for (const kind of ["STAFF", "TEACHER"] as const) {
      const profile = kind === "STAFF" ? person.staff : person.teacher;
      if (!profile) continue;
      const selected = draftRolesFor(editRoles, kind);
      const active = effectiveProfileStatus(kind) === "ACTIVE";
      const options = roleOptions.filter(
        (option) => ROLE_PROFILE_TYPE[option.value] === kind,
      );
      editRoleGroups.push({
        kind,
        active,
        locked:
          kind === "STAFF" &&
          Boolean(person.account.is_last_active_superuser) &&
          selected.includes("SUPERUSER"),
        selected,
        options: active ? options : [],
      });
    }
  }

  return (
    <Drawer
      titleId="edit-person-title"
      kicker={t("directory.editKicker")}
      title={t("directory.editTitle", { name: person.display_name })}
      description={t("directory.editHelp")}
      onClose={onClose}
      onSubmit={(event) => void savePerson(event)}
      wide
      beforeForm={
        <Tabs
          id="directory-edit"
          variant="drawer"
          label={t("directory.editTabs")}
          value={editTab}
          onChange={setEditTab}
          items={[
            { value: "identity", label: t("directory.editTab.identity") },
            { value: "profiles", label: t("directory.editTab.profiles") },
            {
              value: "responsibilities",
              label: t("directory.editTab.responsibilities"),
            },
          ]}
        />
      }
      footer={
        <>
          <span
            className={`save-state${roleScopeMissing() || hasEditChanges() ? " changed" : ""}`}
          >
            {roleScopeMissing()
              ? t("directory.roleScopeRequired")
              : hasEditChanges()
                ? t("directory.unsavedChanges")
                : t("directory.noChanges")}
          </span>
          <div className="link-row">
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
              disabled={busy || !hasEditChanges() || roleScopeMissing()}
            >
              {busy ? t("common.working") : t("directory.saveChanges")}
            </button>
          </div>
        </>
      }
    >
      {error ? <ProblemAlert error={error} /> : null}

      {editTab === "identity" ? (
        <section
          className="drawer-tab-panel"
          {...tabPanelProps("directory-edit", "identity")}
        >
          <p className="drawer-section-title">
            {t("directory.sectionIdentity")}
          </p>
          <div className="form-grid">
            <label>
              <FieldLabel label={t("adminUsers.firstName")} requirement="required" />
              <input
                aria-required="true"
                maxLength={CODE_MAX_CHARS}
                  value={editFirstName}
                onChange={(event) => setEditFirstName(event.target.value)}
              />
            </label>
            <label>
              <FieldLabel label={t("adminUsers.lastName")} requirement="required" />
              <input
                aria-required="true"
                maxLength={CODE_MAX_CHARS}
                  value={editLastName}
                onChange={(event) => setEditLastName(event.target.value)}
              />
            </label>
            <label className="field-span">
              <FieldLabel label={t("adminUsers.email")} requirement="required" />
              <input
                type="email"
                aria-required="true"
                maxLength={EMAIL_MAX_CHARS}
                  value={editEmail}
                onChange={(event) => setEditEmail(event.target.value)}
              />
            </label>
            <label>
              <FieldLabel label={t("adminUsers.idCardNumber")} requirement="optional" />
              <input
                maxLength={CODE_MAX_CHARS}
                  value={editIdCard}
                onChange={(event) => setEditIdCard(event.target.value)}
              />
            </label>
          </div>
          <p className="drawer-section-title">
            {t("directory.accountSummary")}
          </p>
          <div className="access-note">
            <strong>
              {person.account?.login_id ?? t("directory.noAccount")}
            </strong>
            <br />
            {person.account
              ? t(STATE_KEYS[person.account.state])
              : t("directory.noAccount")}
            <br />
            {t("directory.accessManagedFromRow")}
          </div>
        </section>
      ) : null}

      {editTab === "profiles" ? (
        <section
          className="drawer-tab-panel"
          {...tabPanelProps("directory-edit", "profiles")}
        >
          <p className="drawer-section-title">
            {t("directory.profilesFor", { name: person.display_name })}
          </p>
          {person.staff ? (
            <fieldset className="role-editor">
              <legend>{t("directory.relationship.STAFF")}</legend>
              <div className="form-grid">
                <label>
                  <FieldLabel label={t("people.staff.position")} requirement="optional" />
                  <input
                    maxLength={REFERENCE_MAX_CHARS}
                  value={editStaffPosition}
                    onChange={(event) =>
                      setEditStaffPosition(event.target.value)
                    }
                  />
                </label>
                <label>
                  <FieldLabel label={t("people.staff.unit")} requirement="optional" />
                  <input
                    maxLength={REFERENCE_MAX_CHARS}
                  value={editStaffUnit}
                    onChange={(event) => setEditStaffUnit(event.target.value)}
                  />
                </label>
                <label>
                  <FieldLabel label={t("people.staff.employeeId")} requirement="optional" />
                  <input
                    maxLength={REFERENCE_MAX_CHARS}
                  value={editStaffEmployeeId}
                    onChange={(event) =>
                      setEditStaffEmployeeId(event.target.value)
                    }
                  />
                </label>
                {profileStatusField("STAFF")}
              </div>
            </fieldset>
          ) : null}
          {person.teacher ? (
            <fieldset className="role-editor">
              <legend>{t("directory.relationship.TEACHER")}</legend>
              <label className="checkbox-row">
                <input
                  type="checkbox"
                  checked={editFullTime}
                  onChange={(event) => setEditFullTime(event.target.checked)}
                />
                <span>{t("people.teacher.fullTime")}</span>
              </label>
              <fieldset className="checkbox-panel">
                <legend><FieldLabel label={t("people.teacher.areas")} requirement="optional" /></legend>
                <div className="checkbox-grid">
                  {areas.map((area) => (
                    <label className="checkbox-row" key={area.id}>
                      <input
                        type="checkbox"
                        checked={editAreaIds.includes(area.id)}
                        onChange={(event) =>
                          setEditAreaIds((current) =>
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
              <fieldset className="checkbox-panel">
                <legend><FieldLabel label={t("people.teacher.degrees")} requirement="optional" /></legend>
                <div className="checkbox-grid">
                  {singleDegrees.map((degree) => (
                    <label className="checkbox-row" key={degree.id}>
                      <input
                        type="checkbox"
                        checked={editDegreeIds.includes(degree.id)}
                        onChange={(event) =>
                          setEditDegreeIds((current) =>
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
              {profileStatusField("TEACHER")}
            </fieldset>
          ) : null}
          {person.student ? (
            <fieldset className="role-editor">
              <legend>{t("directory.relationship.STUDENT")}</legend>
              <label>
                <FieldLabel label={t("people.student.registrar")} requirement="optional" />
                <input
                  maxLength={REFERENCE_MAX_CHARS}
                  value={editRegistrar}
                  onChange={(event) => setEditRegistrar(event.target.value)}
                />
              </label>
              <label>
                <FieldLabel label={t("people.student.degree")} requirement="required" />
                <select
                  aria-required="true"
                  value={editStudentDegree}
                  onChange={(event) =>
                    setEditStudentDegree(event.target.value)
                  }
                >
                  {degrees.map((degree) => (
                    <option
                      key={degree.id}
                      value={degree.id}
                      title={degree.name}
                    >
                      {degree.code}
                    </option>
                  ))}
                </select>
              </label>
              {profileStatusField("STUDENT")}
            </fieldset>
          ) : null}
          {person.external ? (
            <fieldset className="role-editor">
              <legend>{t("directory.relationship.EXTERNAL")}</legend>
              <label>
                <FieldLabel label={t("people.external.organisation")} requirement="required" />
                <input
                  aria-required="true"
                  maxLength={LINE_MAX_CHARS}
                  value={editOrganisation}
                  onChange={(event) =>
                    setEditOrganisation(event.target.value)
                  }
                />
              </label>
              <TextAreaField
                label={t("people.external.notes")}
                requirement="optional"
                value={editNotes}
                onChange={setEditNotes}
                maxLength={PARAGRAPH_MAX_CHARS}
                rows={4}
              />
              {profileStatusField("EXTERNAL")}
            </fieldset>
          ) : null}
          {missingEditProfiles.length > 0 ? (
            <div className="form-stack">
              <fieldset className="role-editor">
                <legend>
                  {t("directory.addProfile", {
                    name: person.display_name,
                  })}
                </legend>
                <label>
                  <FieldLabel label={t("directory.profileKind")} requirement="required" />
                  <select
                    aria-required="true"
                    value={addKind}
                    onChange={(event) =>
                      setAddKind(
                        event.target.value as PersonRelationship,
                      )
                    }
                  >
                    {missingEditProfiles.map((kind) => (
                      <option key={kind} value={kind}>
                        {t(RELATIONSHIP_KEYS[kind])}
                      </option>
                    ))}
                  </select>
                </label>
                {addKind === "STUDENT" ? (
                  <label>
                    <FieldLabel label={t("people.student.degree")} requirement="required" />
                    <select
                      aria-required="true"
                      value={addStudentDegree}
                      onChange={(event) =>
                        setAddStudentDegree(event.target.value)
                      }
                    >
                      <option value="">{t("common.select")}</option>
                      {degrees.map((degree) => (
                        <option
                          key={degree.id}
                          value={degree.id}
                          title={degree.name}
                        >
                          {degree.code}
                        </option>
                      ))}
                    </select>
                    {!addStudentDegree ? (
                      <span className="field-help">
                        {t("directory.addProfileDegreeRequired")}
                      </span>
                    ) : null}
                  </label>
                ) : null}
                {addKind === "EXTERNAL" ? (
                  <label>
                    <FieldLabel label={t("people.external.organisation")} requirement="required" />
                    <input
                      aria-required="true"
                      maxLength={LINE_MAX_CHARS}
                  value={addOrganisation}
                      onChange={(event) =>
                        setAddOrganisation(event.target.value)
                      }
                    />
                    {!addOrganisation.trim() ? (
                      <span className="field-help">
                        {t("directory.addProfileOrganisationRequired")}
                      </span>
                    ) : null}
                  </label>
                ) : null}
                <button
                  className="button button-secondary"
                  type="button"
                  onClick={() => void addProfile()}
                  disabled={busy || addProfileBlocked()}
                >
                  {t("directory.addProfileAction")}
                </button>
              </fieldset>
            </div>
          ) : null}
        </section>
      ) : null}

      {editTab === "responsibilities" ? (
        <section
          className="drawer-tab-panel"
          {...tabPanelProps("directory-edit", "responsibilities")}
        >
          <p className="drawer-section-title">
            {t("directory.baselineResponsibilities")}
          </p>
          <div className="role-tags">
            {baselineRoles(person, editStatuses).map((role) => (
              <span className="role-tag role-tag-baseline" key={role}>
                {roleLabel.get(role) ?? t(ROLE_LABEL_KEYS[role])}
              </span>
            ))}
            {baselineRoles(person, editStatuses).length === 0 ? (
              <span className="muted">
                {t("directory.noResponsibilities")}
              </span>
            ) : null}
          </div>
          <p className="drawer-section-title">
            {t("directory.optionalResponsibilities")}
          </p>
          {editRoleGroups.length === 0 ? (
            <p className="muted">{t("directory.noResponsibilities")}</p>
          ) : (
            editRoleGroups.map((group) => (
              <fieldset className="role-editor" key={group.kind}>
                <legend>
                  {group.locked || !group.active || group.options.length === 0 ? (
                    t(RELATIONSHIP_KEYS[group.kind])
                  ) : (
                    <FieldLabel
                      label={t(RELATIONSHIP_KEYS[group.kind])}
                      requirement="optional"
                    />
                  )}
                </legend>
                {group.locked ? (
                  <div className="role-lock">
                    <span className="role-tag">
                      {t(ROLE_LABEL_KEYS.SUPERUSER)}
                    </span>
                    <span className="field-help">
                      {t("directory.lastSuperuserRoleRequired")}
                    </span>
                  </div>
                ) : group.options.length === 0 ? (
                  <p className="field-help">
                    {group.active
                      ? t("directory.noResponsibilities")
                      : t("directory.roleRequiresActiveProfile")}
                  </p>
                ) : (
                  <>
                    <label className="checkbox-row">
                      <input
                        type="radio"
                        name={`edit-role-${group.kind}`}
                        checked={group.selected.length === 0}
                        onChange={() =>
                          selectEditRole(group.kind, null)
                        }
                      />
                      <span>{t("common.none")}</span>
                    </label>
                    {group.options.map((option) => (
                      <label className="checkbox-row" key={option.value}>
                        <input
                          type="radio"
                          name={`edit-role-${group.kind}`}
                          checked={editRoles.includes(option.value)}
                          onChange={() =>
                            selectEditRole(group.kind, option.value)
                          }
                        />
                        <span>
                          {t(ROLE_LABEL_KEYS[option.value])}
                          <small>{t(ROLE_DESCRIPTION_KEYS[option.value])}</small>
                        </span>
                      </label>
                    ))}
                    {!group.active ? (
                      <p className="field-help">
                        {t("directory.roleRequiresActiveProfile")}
                      </p>
                    ) : null}
                  </>
                )}
                {group.kind === "TEACHER" &&
                group.active &&
                editRoles.includes("DEGREE_COORDINATOR") ? (
                  <fieldset
                    className="role-editor"
                    aria-describedby={
                      roleScopeMissing()
                        ? "edit-degree-scope-error"
                        : undefined
                    }
                  >
                    <legend><FieldLabel label={t("adminUsers.degreeScope")} requirement="required" /></legend>
                    {degrees.map((degree) => (
                      <label className="checkbox-row" key={degree.id}>
                        <input
                          type="checkbox"
                          checked={(
                            editScopes.DEGREE_COORDINATOR ?? []
                          ).includes(degree.id)}
                          onChange={() =>
                            toggleRoleScope(
                              "DEGREE_COORDINATOR",
                              degree.id,
                            )
                          }
                        />
                        <span title={degree.name}>{degree.code}</span>
                      </label>
                    ))}
                    {roleScopeMissing() ? (
                      <span
                        className="field-error"
                        role="alert"
                        id="edit-degree-scope-error"
                      >
                        {t("directory.roleScopeRequired")}
                      </span>
                    ) : null}
                  </fieldset>
                ) : null}
              </fieldset>
            ))
          )}
          <p className="field-help">{t("directory.rolesNotRestored")}</p>
        </section>
      ) : null}
    </Drawer>
  );
}
