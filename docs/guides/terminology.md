<div class="revision-legend">

**Revision history.** Only the latest revision is highlighted in the body; the table below is the complete record.

</div>

| # | Date | Change set | Commit |
|---|---|---|---|
| 20 | 2026-12-24 | Added **Past / Passada** for past appointments in the teacher Agenda and clarified that **Committee participation / Participació en tribunals** is the `/my-defence` tab while the rail entry is **Agenda / Agenda**. | — |
| 19 | 2026-12-24 | Extended the **Agenda** entry note: the left navigation rail exposes a direct **Agenda** entry linking straight to the teacher agenda. | — |
| 18 | 2026-12-24 | Added **Agenda** and **Download calendar (.ics) / Descarregar el calendari (.ics)** for the teacher TFE duty agenda on `/my-defence`: committee service and supervised-student defences, upcoming plus past 30 days, teacher duty only; authenticated download, no subscription. | — |
| 17 | 2026-12-24 | Renamed the attempt-lifecycle fact in **Academic facts** to **Thesis status / Estat del treball**; the operational **Submission / Lliurament** fact is unchanged. | — |
| 16 | 2026-12-24 | Recorded **Informar incidència** for the Catalan committee issue report action. | — |
| 15 | 2026-12-24 | Adopted the dossier panel labels **Manuscript and auxiliary material / Memòria i material complementari** (description **Files of the approved version. / Fitxers de la versió aprovada.**) and **Committee / Tribunal** with `.facts-tight` member rows. | — |
| 14 | 2026-12-23 | Aligned the Catalan approver private notice label with **Informe privat del director o tutor** across UI and docs. |
| 13 | 2026-12-22 | Added **Dossier metadata / Metadades del dossier** for the dossier metadata panel and recorded the combined dossier appointment confirmation **Confirmed · date/time / Confirmat · date/time**; SHA-256 remains API/audit metadata only. |
| 12 | 2026-12-22 | Clarified that **Enrolment** shows current-call confirmation metadata rather than attempt lifecycle, added **Call status / Estat de la convocatòria** for the attempt lifecycle, and confirmed late ordinary uses **Ordinary enrolment / Matrícula ordinària**. |
| 11 | 2026-12-22 | Added the **Committee and defence / Tribunals i defenses** `/committee-defence` top-panel label, distinct from the **Oversight / Supervisió** navigation group. |
| 10 | 2026-12-21 | Adopted **Informe privat pel tribunal** for **Private notice for the committee** and related **informe privat** Catalan copy for approver/exceptional review and dossier notices; kept internal `private_notice` identifiers unchanged. Added the approval-page **Required / Optional** (**Obligatori / Opcional**) marker terms. |
| 9 | 2026-12-20 | Adopted **Memòria** for **Manuscript** and **Material complementari** for **Auxiliary file** in Catalan UI and documentation. |
| 8 | 2026-12-19 | Unified the call deadline term on **Submission deadline** and recorded that formal submission for defence requires upload and approver approval before that deadline. |
| 7 | 2026-12-18 | Distinguished an execution from its result: **Tongada de tribunals** and **Tongada de planificació** now name the result sets produced by one execution, while committee and scheduling runs are **Execució**; updated the run-state meanings and the Catalan UI. |
| 6 | 2026-12-16 | Reduced the student academic state to the clerk-controlled topic-request access gate: introduced **Allowed** and **Blocked** and removed the six academic-lifecycle states. |
| 5 | 2026-12-16 | Resolved bugs-008 observation 13: adopted **Vicedegà**, **tribunal**, **Autoritzat per a defensa**, **Committee participation**, and **Pendent d'avaluar**; removed the resolved deviations. |
| 4 | 2026-11-29 | Recorded the committee and defence overview page label and degree-scoped coordinator access. |
| 3 | 2026-11-29 | Recorded the compact overview call values **Ord./Add.** with the term and the academic-year tooltip. |
| 2 | 2026-11-28 | Added the accepted call-specific enrolment and defence-appointment labels, the Call column values, and the **Not approved for defence** process label. |
| 1 | 2026-11-28 | New document. Central bilingual terminology register with meaning, scope, internal identifiers, and known deviations. |

# Terminology

**Status:** Active — normative for user-facing English and Catalan terminology.
**Owner:** Project owner
**Applies to:** UI copy, notification copy, documentation, tests, and internal naming decisions.
**Complements:** [Architecture](../architecture.md) Appendix B for domain definitions and [Evaluation results](evaluation-results.md) for final evaluation values.

## 1. Purpose and use

This is the single place to look up the accepted English and Catalan term for an application concept. It records the meaning, the stable internal identifier, the surface where the term applies, and any known exception.

The i18n catalogs under `frontend/src/i18n/messages/{en,ca}/` remain the implementation of the strings. This register is the decision record: a new user-facing concept must be added here before a new competing label is introduced.

Rules:

1. Use the **English UI** and **Catalan UI** labels exactly as written for that surface.
2. Keep the **internal identifier** stable in code, API paths, permissions, database entities, and migrations. Internal identifiers are not translated.
3. Do not use raw data-model wording as user copy when a user-facing label exists.
4. When a term is context-dependent, the **Notes / status** column controls. Do not apply a single translation mechanically across contexts.
5. `Evaluation results` remains authoritative for final evaluation values and `NP`/MH. This register does not override that guide.
6. `Architecture` Appendix B remains authoritative for architectural definitions. This register controls the bilingual labels.

Unless a row says otherwise, the term is accepted for UI and documentation.

## 2. Identity, access, and roles

| Concept | English UI | Catalan UI | Meaning | Internal identifier | Scope | Notes / status |
|---|---|---|---|---|---|---|
| Person | Person | Persona | A real individual represented once in the directory, independent of login access. | `Person` | UI, docs | Accepted. |
| Account | Account | Compte | The sign-in identity attached to a person. One account may expose several profiles. | `Account` | UI, docs | Accepted. |
| Profile | Profile | Perfil | A specialization of a person: Staff, Teacher, Student, or External collaborator. A person may have several profiles. | `Profile`; legacy `PersonRelationship` | UI, docs | Accepted. Do not expose **Relationship** as a user-facing label. The API query remains `relationship`. |
| Profile type | Profile type | Tipus de perfil | The profile kind selected when adding a profile to a person. | `PersonRelationship` | Directory create and edit | Accepted. Do not use **Relationship** for this control. |
| Role | Role | Rol | A permission-bearing assignment on a profile. | `Role` | UI, docs | Accepted. |
| Responsibility | Responsibility | Responsabilitat | The user-facing name for an optional role or duty assigned to a profile. | `RoleAssignment` | UI, docs | Accepted. |
| Staff profile | Staff | PAS | The profile for university administrative and service staff. | `STAFF` | UI, docs | Accepted. |
| Teacher profile | Teacher | Professorat | The profile kind for teaching staff, used in filters and profile lists. | `TEACHER` | UI, docs | Accepted. The singular role or person label is **Professor**. |
| Teacher role | Teacher | Professor | The role label for one member of teaching staff. | `TEACHER` | UI, docs | Accepted. Distinct from the collective profile label. |
| Student profile | Student | Estudiantat | The profile kind for students, used in filters and profile lists. | `STUDENT` | UI, docs | Accepted. |
| Student role | Student | Estudiant | The role or person label for one student. | `STUDENT` | UI, docs | Accepted. Distinct from the collective profile label. |
| External collaborator | External collaborator | Col·laborador extern | An external person who may advise a thesis but does not have an account. | `EXTERNAL` | UI, docs | Accepted. |
| Superuser | Superuser | Superusuari | The bootstrap system account with full application administration. | `SUPERUSER` | UI, docs | Accepted. |
| Clerk administrator | Clerk administrator | Administrador de gestió acadèmica | The staff role that manages accounts and academic workflows. | `CLERK_ADMIN` | UI, docs | Accepted. |
| Clerk | Clerk | Administratiu | The staff role for day-to-day academic administration. | `CLERK_PLAIN` | UI, docs | Accepted. |
| Vice-dean | Vice-dean | Vicedegà | The school-wide teacher role that reviews confidentiality and committee issues. | `VICEDEAN` | UI, docs | Accepted. |
| Degree coordinator | Degree coordinator | Coordinador de titulació | The teacher role scoped to one or more degrees. | `DEGREE_COORDINATOR` | UI, docs | Accepted. |
| Sign-in access | Sign-in access | Accés d'inici de sessió | The ability to authenticate and use the application. | `AccountAccessState` | UI, docs | Accepted. The compact table label **Access / Accés** is allowed. |
| Corporate user ID | Corporate user ID | Identificador corporatiu | The unique login identifier stored on the account. | `login_id`; `UserId` | UI, docs | Accepted. Do not use the email as the login label. |
| Academic record ID | Academic record ID | Identificador de l'expedient acadèmic | The Registrar-assigned student identifier used for reconciliation. | `registrar_user_id` | UI, docs | Accepted. Do not use **Registrar user ID** in user copy. |
| Academic record reference | Academic record reference | Referència de l'expedient acadèmic | The Registrar's external reference for an inscription. | `registrar_reference` | UI, docs | Accepted. Do not use **Registrar reference** in user copy. |
| Multi-factor authentication | Multi-factor authentication (MFA) | Autenticació de doble factor (MFA) | A second sign-in factor using a time-based code. | `MFA` | UI, docs | Accepted. **MFA** is retained as the abbreviation. |
| First login | First login | Primer accés | The initial sign-in step that sets the password and completes security setup. | `FIRST_LOGIN_PENDING` | UI, docs | Accepted. |
| Profile status | Active / Disabled | Actiu / Desactivat | Whether a profile can be used. | `ACTIVE`; `DISABLED` | UI, docs | Accepted. |
| Account status | Active / Disabled / First login pending / Password change required / No account | Actiu / Desactivat / Primer accés pendent / Cal canviar la contrasenya / Sense compte | The sign-in state of an account. | `AccountAccessState` | UI, docs | Accepted. |

## 3. Academic administration, structure, and reference data

| Concept | English UI | Catalan UI | Meaning | Internal identifier | Scope | Notes / status |
|---|---|---|---|---|---|---|
| Registrar's Office | Registrar's Office | Secretaria acadèmica | The office that performs inscriptions and formal academic acts. | `registrar` | UI, docs | Accepted. Do not use **registrar** alone as the office name in user copy. |
| Academic Administration | Academic Administration | Gestió acadèmica | The wider administrative function that includes enrolment, records, titles, and formal processes. | — | UI, docs | Accepted. Not a synonym for the Registrar's Office. |
| Academic Record | Academic Record | Expedient acadèmic | The authoritative record of a student's academic life. | — | UI, docs | Accepted. Do not use **registre** as the office. |
| Academic Information System | Academic Information System | Sistema d'Informació Acadèmica | The applications and systems used to manage academic administration. | — | Docs | Accepted. |
| Academic year | Academic year | Curs acadèmic | The container for academic periods, defence calls, and policy versions. | `AcademicYear` | UI, docs | Accepted. |
| Academic period | Term | Període acadèmic | The academic period that contains calls and deadlines. | `Term` | UI, docs | Accepted. The English UI currently uses **Term**; the Catalan UI uses **Període acadèmic**. Do not use **Semestre** in Catalan copy. |
| Degree | Degree | Titulació | An undergraduate or master study programme. | `Degree` | UI, docs | Accepted. |
| Single degree | Single degree | Titulació simple | A degree that is not a double-degree combination. | `SINGLE` | UI, docs | Accepted. |
| Double degree | Double degree | Doble grau | A degree formed from exactly two single degrees of the same level. | `DOUBLE` | UI, docs | Accepted. |
| Base degree | Base degree | Titulació base | One of the two single degrees that compose a double degree. | `DoubleDegreeBase` | UI, docs | Accepted. |
| Knowledge area | Knowledge area | Àrea de coneixement | The reference-data entity used for teacher profiles and topic classification. | `KnowledgeArea` | Reference data, teacher profile | Accepted exception. Do not rename to **Àmbit** without a separate decision. |
| Area / scope | Area / scope | Àmbit | The subject area of a topic or thesis, or the scope of an assignment or availability exclusion. | `main_area`; `secondary_area`; degree scope | UI, docs | Accepted. Use **Àmbit** for topic/thesis labels; do not use **àrea** there. |
| Defence call | Defence call | Convocatòria de defensa | The ordinary or additional defence period within an academic period. | `DefenceCall` | UI, docs | Accepted. |
| Ordinary call | Ordinary | Ordinària | The main defence call of an academic period. | `ORDINARY` | UI, docs | Accepted. |
| Additional call | Additional | Addicional | An extra defence call outside the ordinary call. | `ADDITIONAL` | UI, docs | Accepted. |
| Room | Room | Aula | A venue that can host one or more simultaneous defences. | `Room` | UI, docs | Accepted. |
| Defence slot | Defence slot | Franja de defensa | A dated and timed interval in which a defence can be scheduled. | `Slot` | UI, docs | Accepted. |
| Slot pattern | Slot pattern | Patró de franges | The daily period and slot length used to generate defence slots for a call. | `SlotPattern` | UI, docs | Accepted. |
| Daily window | Daily window | Període diari | The start and end time used to generate one day of slots. | `start_time`; `end_time` | UI, docs | Accepted. The English UI retains **Daily window**; Catalan uses **Període diari**, not **Finestra diària**. |
| Room blackout | Room blackout | Bloqueig d'aula | A room unavailability for selected slots and dates. | `RoomBlackout` | UI, docs | Accepted. |
| Issue cutoff | Issue cutoff | Termini d'incidències | The date by which a committee issue must be filed for a call. | `issue_cutoff_weeks`; `issue_cutoff_date` | UI, docs | Accepted. Do not use **Finestra d'incidències**. |
| Defence period | Defence period | Període de defensa | The date range in which defences of a call may take place. | `defence_starts_on`; `defence_ends_on` | UI, docs | Accepted. |
| Inscription deadline | Inscription deadline | Data límit d'inscripció | The last date for the Registrar's Office inscription step. | `inscription_deadline` | UI, docs | Accepted. |
| Enrolment window | Enrolment window | Període de matrícula | The period in which a student can enrol in a defence call. | `enrolment_opens_at`; `enrolment_closes_at` | UI, docs | Accepted. |
| Submission deadline | Submission deadline | Data límit de lliurament | The single call deadline by which the thesis manuscript must be uploaded and the approver must approve it for defence; the thesis is formally submitted for defence only after both. | `submission_deadline` | UI, docs | Accepted. There is no separate approval deadline. |

## 4. Topics, theses, and supervision

| Concept | English UI | Catalan UI | Meaning | Internal identifier | Scope | Notes / status |
|---|---|---|---|---|---|---|
| Topic | Topic | Oferta | A durable thesis offering owned by a teacher, independent of an academic period. | `Topic`; `ThesisTopic` | UI, docs | Accepted. Use **Oferta** or **Oferta de projecte** in Catalan; do not use **Tema**. |
| Thesis | Thesis | Treball | The durable academic project created when a topic request is accepted. | `Thesis` | UI, docs | Accepted. **TFE** names the programme and workflow; **Treball** names the record. |
| Attempt | Attempt | Intent | One enrolment and defence cycle for a thesis in a call. | `Attempt` | UI, docs | Accepted. |
| Modality A | Modality A | Modalitat A | A thesis done at the university with an internal advisor and optional co-advisor. | `A` | UI, docs | Accepted. |
| Modality B | Modality B | Modalitat B | A thesis done during an external internship with an external advisor and a university tutor. | `B` | UI, docs | Accepted. |
| Abstract | Abstract | Resum | The public summary of a topic or thesis. | `abstract` | UI, docs | Accepted. |
| Topic area | Main knowledge area / Secondary area | Àmbit principal / Àmbit secundari | The primary or optional secondary subject area of a topic or thesis. | `main_area`; `secondary_area` | UI, docs | Accepted. Use **Àmbit**; **Àrea de coneixement** is reserved for the reference entity. |
| Advisor | Advisor | Director | The teacher who directs the thesis in modality A. | `ADVISOR` | UI, docs | Accepted. |
| Co-advisor | Co-advisor | Codirector | An additional internal or external director of the thesis. | `CO_ADVISOR` | UI, docs | Accepted. |
| Tutor | Tutor | Tutor | The university teacher who acts as academic proxy in modality B. | `TUTOR` | UI, docs | Accepted. |
| External advisor | External advisor | Director extern | The external person who directs a modality B thesis and has no account. | `EXTERNAL_ADVISOR` | UI, docs | Accepted. |
| Supervision | Supervision | Supervisió | The set of advisor, co-advisor, and tutor roles on a thesis. | `supervisors` | UI, docs | Accepted. |
| Confidentiality | Confidentiality | Confidencialitat | A time-bounded restriction on public release of a thesis. | `ConfidentialityRequest` | UI, docs | Accepted. |
| Embargo | Embargo | Embargament | The period before a confidential thesis can be released publicly. | `embargo_months` | UI, docs | Accepted. |
| Topic request | Topic request | Sol·licitud d'oferta | A student's request to be assigned a topic. | `TopicRequest` | UI, docs | Accepted. |
| Agreement | Agreement | Acord | The mutual acceptance of the topic conditions by the student and the advisor or tutor. | `Agreement` | UI, docs | Accepted. |
| Acceptance | Acceptance | Acceptació | The act of accepting an agreement or a role. | `Acceptance` | UI, docs | Accepted. Some UI strings use **Acceptance** for the agreement step; use **Acord** when the agreement itself is meant. |
| Inscription | Inscription | Inscripció | The Registrar's Office confirmation that the thesis is recorded on the academic record. | `Inscription` | UI, docs | Accepted. Distinct from enrolment. |
| Enrolment | Enrolment | Matrícula | The student's registration in a defence call. | `Enrolment` | UI, docs | Accepted. Distinct from inscription. In **Academic facts**, shows current-call confirmation metadata (source, call, term/academic year, confirmation date), not attempt lifecycle. Late ordinary uses the **Ordinary enrolment / Matrícula ordinària** label. |
| Thesis status | Thesis status | Estat del treball | The current attempt lifecycle state within its call: Enrolled, Under review, Approved for defence, Defended, Expired, Closed, or Cancelled. | `ThesisAttemptStatus` | Academic facts | Accepted. Use for the attempt lifecycle fact instead of presenting lifecycle states as enrolment. Keep the operational **Submission / Lliurament** fact unchanged; do not label this fact **Call status / Estat de la convocatòria** or **Submission status**. |
| Submission | Submission | Lliurament | The delivery of the thesis manuscript for review. | `Submission` | UI, docs | Accepted. |
| Manuscript | Manuscript | Memòria | The thesis document uploaded in a submission version for review. | `MANUSCRIPT`; `manuscript` | UI, docs | Accepted. Use **Memòria** in Catalan; do not use **Manuscrit**. Internal identifiers remain unchanged. |
| Auxiliary file | Auxiliary file | Material complementari | The optional supplementary file uploaded with a submission version. | `AUXILIARY`; `auxiliary` | UI, docs | Accepted. Use **Material complementari** in Catalan; do not use **Fitxer auxiliar** or **arxiu auxiliar**. Internal identifiers remain unchanged. |
| Defence | Defence | Defensa | The academic act in which the committee evaluates the thesis. | `Defence` | UI, docs | Accepted. |

### 4.1 Topic states

| Concept | English UI | Catalan UI | Meaning | Internal identifier | Scope | Notes / status |
|---|---|---|---|---|---|---|
| Draft | Draft | Esborrany | The topic is being prepared and is private to its owner. | `DRAFT` | UI, docs | Accepted. |
| Confidentiality review | Confidentiality review | Revisió de confidencialitat | The topic waits for a vice-dean confidentiality decision before publication. | `CONFIDENTIALITY_APPROVAL` | UI, docs | Accepted. |
| Published | Published | Publicat | The topic is visible and requestable. | `OPEN` | UI, docs | Accepted. Do not use **Open** as the user-facing topic state; **OPEN** remains the internal identifier. |
| Assigned | Assigned | Assignada | The topic has been assigned to a thesis. | `ASSIGNED` | UI, docs | Accepted. |
| Withdrawn | Withdrawn | Retirada | The owner withdrew the topic before assignment. | `WITHDRAWN` | UI, docs | Accepted. |
| Closed | Closed | Tancada | The topic is no longer active. | `CLOSED` | UI, docs | Accepted. |

### 4.2 Thesis visible states

| Concept | English UI | Catalan UI | Meaning | Internal identifier | Scope | Notes / status |
|---|---|---|---|---|---|---|
| Student agreement pending | Student agreement pending | Acord de l'estudiant pendent | The advisor or tutor has accepted; the student's acceptance is still missing. | `STUDENT_AGREEMENT_PENDING` | UI, docs | Accepted. |
| Awaiting inscription | Awaiting inscription | Pendent d'inscripció | The agreement is complete and the Registrar's Office must confirm the inscription. | `AWAITING_INSCRIPTION` | UI, docs | Accepted. |
| Enrolment pending | Enrolment pending | Pendent de matrícula | The thesis is inscribed and the student must enrol in the call. | `ENROLMENT_PENDING` | UI, docs | Accepted. |
| Submission pending | Submission pending | Pendent de lliurament | Enrolment is confirmed and the manuscript is still due. | `SUBMISSION_PENDING` | UI, docs | Accepted. |
| Under review | Under review | En revisió | The manuscript has been submitted and is being reviewed. | `UNDER_REVIEW` | UI, docs | Accepted. |
| Approved for defence | Approved for defence | Autoritzat per a defensa | The uploaded manuscript is approved for defence before the call's submission deadline; the thesis is formally submitted for defence and may proceed to defence. | `APPROVED_FOR_DEFENCE` | UI, docs | Accepted. |
| Defended | Defended | Defensat | The defence act has taken place. | `DEFENDED` | UI, docs | Accepted. |
| Closed | Closed | Tancat | The thesis has completed its workflow. | `CLOSED` | UI, docs | Accepted. |

### 4.3 Thesis record statuses

| Concept | English UI | Catalan UI | Meaning | Internal identifier | Scope | Notes / status |
|---|---|---|---|---|---|---|
| Awaiting Registrar's Office | Awaiting Registrar's Office | Pendent de la Secretaria acadèmica | The thesis is waiting for the Registrar's Office to confirm inscription. | `PENDING_REGISTRAR_INSCRIPTION` | UI, docs | Accepted. |
| Inscribed | Inscribed | Inscrit | The Registrar's Office confirmed the inscription. | `INSCRIBED` | UI, docs | Accepted. |
| Registrar inscription rejected | Rejected by the Registrar's Office | Rebutjat per la Secretaria acadèmica | The Registrar's Office rejected the inscription and the topic was published again. | `REGISTRAR_INSCRIPTION_REJECTED` | UI, docs | Accepted. |
| Cancelled | Cancelled | Cancel·lat | The thesis workflow was cancelled. | `CANCELLED` | UI, docs | Accepted. |
| Rejected | Rejected | Rebutjat | The thesis draft was rejected and the request was closed. | `REJECTED` | UI, docs | Accepted. |

### 4.4 Student topic-request access

This is the only clerk-controlled progression gate. It controls whether an onboarded student may create a new topic request; it is not an academic lifecycle state and does not block assignment, agreement acceptance, Registrar inscription, enrolment confirmation, or candidate eligibility.

| Concept | English UI | Catalan UI | Meaning | Internal identifier | Scope | Notes / status |
|---|---|---|---|---|---|---|
| Topic request access | Topic requests | Sol·licituds d'oferta | Clerk-controlled permission to create new topic requests. | `student_topic_request_access` | People policy, staff only | Accepted. No student-facing visibility. |
| Allowed | Allowed | Permeses | The student may create new topic requests. | `ALLOWED` | People policy, staff only | Accepted. Default for every student. |
| Blocked | Blocked | Bloquejades | The student may not create new topic requests; existing work continues. | `BLOCKED` | People policy, staff only | Accepted. Requires a fresh reason and confirmation. |

## 5. Committees, scheduling, and defence

| Concept | English UI | Catalan UI | Meaning | Internal identifier | Scope | Notes / status |
|---|---|---|---|---|---|---|
| Committee | Committee | Tribunal | The three teachers who evaluate a defence: one president and two vocals. | `Committee` | UI, docs | Accepted. Do not use **comissió** in Catalan UI. On the defence dossier panel, use **Committee / Tribunal** without **Current** and render its members as role/name `.facts-tight` rows like **Defence appointment**. |
| Committee participation | Committee participation | Participació en tribunals | The teacher-facing view of committees in which the teacher is a member. | `CommitteeMember`; `nav.committeeService` | `/my-defence` tab; UI | Accepted. <mark class="revision">Second tab on `/my-defence`; the left-rail entry is **Agenda / Agenda**.</mark> |
| Committee issue | Committee issue | Incidència | A member's report that they cannot take part in a committee or defence. | `CommitteeIssue` | UI, docs | Accepted. Do not introduce **Impediment**. The teacher report action is **Report issue / Informar incidència**; do not use **Informar d'una incidència**. |
| Issue window | Issue window | Període d'incidències | The period in which a committee issue can be filed. | `issue_cutoff` | UI, docs | Accepted. |
| Committee replacement | Committee replacement | Substitució de tribunal | The replacement of a committee member after an issue or an administrative decision. | `CommitteeReplacement` | UI, docs | Accepted. |
| President | President | President | The committee member who chairs the defence. | `PRESIDENT` | UI, docs | Accepted. |
| First vocal | First vocal | Primer vocal | The first evaluating member of the committee. | `FIRST_VOCAL` | UI, docs | Accepted. |
| Second vocal | Second vocal | Segon vocal | The second evaluating member of the committee. | `SECOND_VOCAL` | UI, docs | Accepted. |
| Defence appointment | Defence appointment | Cita de defensa | A scheduled defence with a date, time, and room. | `Appointment` | UI, docs | Accepted. Some compact labels use **Defence / Defensa**. |
| Dossier metadata | Dossier metadata | Metadades del dossier | The first panel title on the committee defence dossier, listing the thesis, student, degree, call, term, deadline, and approved version. | `p35.dossier.metadataTitle` | `/my-defence/dossier/{attemptId}`; UI | Accepted. Keep **Defence dossier / Dossier de defensa** as the route/top-bar page label. |
| Dossier files | Manuscript and auxiliary material | Memòria i material complementari | The files of the approved submission version: the mandatory manuscript and optional auxiliary material. | `p35.dossier.files`; `p35.dossier.filesDescription` | `/my-defence/dossier/{attemptId}`; UI | Accepted. Panel description: **Files of the approved version. / Fitxers de la versió aprovada.** |
| Provisional | Provisional | Provisional | An appointment that is not yet firm and may change. | `PROVISIONAL` | UI, docs | Accepted. |
| Confirmed | Confirmed | Confirmada | An appointment that is firm for later planning. | `CONFIRMED` | UI, docs | Accepted. In the dossier appointment fact, use **Confirmat** with **Nomenament de defensa** and combine it with the confirmation timestamp (`Confirmat · date/time`). |
| Scheduling | Scheduling | Planificació | The process of assigning defence slots and rooms. | `Scheduling` | UI, docs | Accepted. |
| Scheduling run | Scheduling run | Execució de la planificació | One execution of the scheduling planner for a call. | `SchedulingRun` | UI, docs | Accepted. UI headings use **Execucions de planificació**; **Tongada de planificació** names the set of provisional appointments and diagnostics produced by one execution. |
| Committee assignment run | Committee run | Execució de l'assignació | One execution of committee assignment for a call or attempt. | `CommitteeRun` | UI, docs | Accepted. UI headings use **Execucions de l'assignació**; **Tongada de tribunals** names the set of committees produced by one execution. |
| Committee assignment result | — | Tongada de tribunals | The set of committees assigned or reused by one committee-assignment execution. | `Committee.run_id` | UI, docs | Accepted. Additive: each execution adds committees for targets without an active committee and never recalculates existing active committees. |
| Scheduling result | — | Tongada de planificació | The set of provisional appointments and diagnostics proposed by one scheduling execution. | Scheduling run plan snapshot | UI, docs | Accepted. Each new execution recalculates the current provisional set; confirmed appointments stay fixed and historical tongades are not recalculated. |
| Run | Run | Execució | One committee-assignment or scheduling run. | `run` | Committee and scheduling UI | Accepted. Use **Execució** for the operation instance that has a state; reserve **Tongada** for its result. |
| Execution | Execution | Execució | One execution of a process, job, committee assignment, or scheduling planner. | `execution`; `run` | System status, runtime, committee and scheduling UI | Accepted. Keep **Execució** for runtime state, for each committee-assignment or scheduling run, and for the verb **executar**. Do not use **Tongada** for the execution itself. |
| Diagnostics | Diagnostics | Diagnòstics | The reasons that blocked or changed a planning or assignment result. | `diagnostics` | UI, docs | Accepted. |
| Policy | Policy | Política | The versioned rules used by committee assignment or scheduling. | `Policy` | UI, docs | Accepted. |
| Scope | Scope | Abast | The set of records a run, role, or view covers. | `scope` | UI, docs | Accepted. |
| Trigger | Trigger | Disparador | The event that starts a run. | `trigger` | UI, docs | Accepted. |
| Target | Target | Objectiu | A thesis or appointment that a run must assign. | `target` | UI, docs | Accepted. |
| Availability exclusion | Availability exclusion | Exclusió de disponibilitat | An approved period in which a teacher cannot be assigned. | `TeacherAvailabilityExclusion` | UI, docs | Accepted. |
| Whole period | Whole term | Període complet | The whole academic period, not a single call. | `whole_term` | UI, docs | Accepted. **Període complet** is the approved Catalan compact label. |
| Service capacity | Service capacity | Capacitat | The maximum committee load a teacher may carry. | `capacity_factor` | UI, docs | Accepted. |
| Service count | Service count | Participacions | The number of committee participations counted for a teacher. | `memberServiceCount` | UI, docs | Accepted. |
| Full-time | Full-time | Temps complet | A teacher contracted full-time. | `full_time` | UI, docs | Accepted. |
| Part-time | Part-time | Temps parcial | A teacher contracted part-time. | `full_time` false | UI, docs | Accepted. |

### 5.1 Issue, replacement, and run states

| Concept | English UI | Catalan UI | Meaning | Internal identifier | Scope | Notes / status |
|---|---|---|---|---|---|---|
| Issue open | Open | Oberta | The issue is filed and awaits a vice-dean decision. | `OPEN` | UI, docs | Accepted. |
| Issue replacement pending | Replacement pending | Substitució pendent | The issue was accepted and a replacement is still being completed. | `REPLACEMENT_PENDING` | UI, docs | Accepted. |
| Issue resolved | Resolved | Resolta | The issue and its replacement are complete. | `RESOLVED` | UI, docs | Accepted. |
| Issue dismissed | Dismissed | Descartada | The issue was rejected or closed without a replacement. | `DISMISSED` | UI, docs | Accepted. |
| Issue withdrawn | Withdrawn | Retirada | The reporting teacher withdrew the issue. | `WITHDRAWN` | UI, docs | Accepted. |
| Replacement pending | Pending | Pendent | The replacement is waiting to be completed. | `PENDING` | UI, docs | Accepted. |
| Replacement completed | Completed | Completada | The replacement was completed. | `COMPLETED` | UI, docs | Accepted. |
| Replacement rejected | Rejected | Rebutjada | The replacement could not be completed and was rejected. | `REJECTED` | UI, docs | Accepted. |
| Run pending | Pending | Pendent | The execution has not started. | `PENDING` | UI, docs | Accepted. |
| Run running | Running | En curs | The execution is in progress. | `RUNNING` | UI, docs | Accepted. |
| Run completed | Completed | Completat | The execution has finished successfully. | `COMPLETED` | UI, docs | Accepted. |
| Committee run partial | Partial | Parcial | The committee-assignment execution finished with at least one diagnostic. | `PARTIAL` | UI, docs | Accepted. |
| Run failed | Failed | Fallit | The execution failed before producing a result. | `FAILED` | UI, docs | Accepted. |
| Run infeasible | Infeasible | No factible | The scheduling execution completed without a feasible plan. | `INFEASIBLE` | UI, docs | Accepted. |

### 5.2 Call-specific labels

These are the compact labels used in the registered stamps, the call column, and
the two-call process diagram. They do not replace the full concepts in §5.

| Concept | English UI | Catalan UI | Meaning | Internal identifier | Scope | Notes / status |
|---|---|---|---|---|---|---|
| Ordinary enrolment | Ordinary enrolment | Matrícula ordinària | The enrolment stamp for the ordinary call. | `ORDINARY`; `LATE_ORDINARY` | Thesis detail stamps | Accepted. Late ordinary uses the same label; no separate late label. |
| Additional enrolment | Additional enrolment | Matrícula addicional | The enrolment stamp for the additional call. | `ADDITIONAL` | Thesis detail stamps | Accepted. |
| Ordinary defence appointment | Ordinary defence appointment | Cita de defensa ordinària | The defence-appointment stamp for the ordinary call. | Ordinary-call appointment | Thesis detail stamps | Accepted. Show **Cancelled** when the ordinary appointment was cancelled. |
| Additional defence appointment | Additional defence appointment | Cita de defensa addicional | The defence-appointment stamp for the additional call. | Additional-call appointment | Thesis detail stamps | Accepted. |
| Call | Call | Convocatòria | The call of the current or latest attempt in the overview and My theses lists. | `call_kind`; `term_code`; `academic_year_code` | `/overview`, `/theses-in-progress` | Accepted. Full values are **Ordinary/Additional** or **Ordinària/Addicional**. The overview call cell uses **Ord./Add. (term)** and shows the academic year in the tooltip; `-` when there is no attempt. |
| Not approved for defence | Not approved for defence | No autoritzat per a defensa | The ordinary manuscript was not uploaded and approved for defence before the ordinary submission deadline. | `additional_call_eligible_at`; ordinary attempt status | Student process diagram | Accepted. This is the trigger for the additional-call branch. |

## 6. Evaluation and results

The [Evaluation results](evaluation-results.md) guide remains authoritative for the full rules. These are the shared labels:

| Concept | English UI | Catalan UI | Meaning | Internal identifier | Scope | Notes / status |
|---|---|---|---|---|---|---|
| Evaluation | Evaluation | Avaluació | The assessment of a thesis by the advisor or committee. | `Evaluation` | Docs, API | Accepted. |
| Final evaluation value | Final evaluation value | Valor final d'avaluació | The value recorded for an academic act: a numeric value or `NP`. | `final evaluation value` | Docs, API | Accepted. The Catalan label is used in documentation; no standalone UI label is fixed yet. The detailed rules are in the evaluation-results guide. |
| Pass | Pass | Aprovat | A numeric final evaluation value from 5.00 to 10.00. | `PASSED` | UI, docs | Accepted. |
| Fail | Fail | Suspès | A numeric final evaluation value below 5.00. | `FAILED` | UI, docs | Accepted. |
| Not presented | Not presented | No presentat | A final non-evaluation value; it is a fail and is not an unrecorded evaluation. | `NP` | UI, docs | Accepted. |
| Honors distinction | Honors distinction | Matrícula d'Honor | A distinction that qualifies a passing final evaluation value; it is not itself a value. | `MH` | UI, docs | Accepted. |
| Unrecorded | Unrecorded | Pendent d'avaluar | No final evaluation value has been recorded. It is not `NP`. | `UNRECORDED` | UI, docs | Accepted. |
| Result | Result | Resultat | The recorded final evaluation value plus any MH qualifier. | `Result` | UI, docs | Accepted. |
| Rubric | Rubric | Rúbrica | A weighted set of evaluation dimensions. | `Rubric` | Docs, API | Accepted. |
| Evaluation scheme | Evaluation scheme | Esquema d'avaluació | The versioned definition of rubrics, weights, thresholds, and rounding. | `EvaluationScheme` | Docs, API | Accepted. |

## 7. Shared navigation and interface labels

| Concept | English UI | Catalan UI | Meaning | Internal identifier | Scope | Notes / status |
|---|---|---|---|---|---|---|
| Home | Home | Inici | The role-aware landing page. | `nav.home` | UI | Accepted. |
| Workspace | Workspace | Espai de treball | The current role workspace. | `nav.workspace` | UI | Accepted. |
| My TFE | My TFE | El meu TFE | The student or teacher TFE workspace group. | `nav.tfeGroup` | UI | Accepted. |
| My thesis | My thesis | El meu TFE | The student's thesis workspace. | `nav.myThesis` | UI | Accepted. |
| My topics | My topics | Les meves ofertes | The teacher's topic workspace. | `nav.topics` | UI | Accepted. |
| Topics catalogue | Topics catalogue | Catàleg d'ofertes | The student catalogue of published topics. | `nav.studentCatalogue` | UI | Accepted. |
| Request inbox | Request inbox | Safata de sol·licituds | The teacher's pending topic requests. | `nav.requests` | UI | Accepted. |
| My requests | My requests | Les meves sol·licituds | The student's own topic requests. | `tfe.student.requestsTitle` | UI | Accepted. |
| My theses | My theses | Els meus TFEs | The teacher's theses in progress. | `nav.myTheses` | UI | Accepted. |
| My defence | My defence | La meva defensa | The teacher's defence calendar and committee participation. | `p27.myDefence.kicker` | UI | Accepted. |
| Agenda | Agenda | Agenda | The chronological list of the teacher's confirmed TFE duty appointments: committee service and supervised-student defences, upcoming plus the past 30 days. | `p27.myDefence.agendaTitle` | `/my-defence`; UI | Accepted. Teacher duty only; confirmed appointments only; excludes provisional appointments and a dual-profile user's own student defence. The left navigation rail exposes a direct **Agenda** entry linking straight to this agenda. |
| Download calendar | Download calendar (.ics) | Descarregar el calendari (.ics) | Authenticated iCalendar download of the teacher's confirmed TFE duty agenda. | `p27.myDefence.downloadCalendar` | `/my-defence`; UI | Accepted. Authenticated download only; no automatic subscription, capability URL, or feed. |
| Past appointment | Past | Passada | An appointment whose confirmed end time has passed, grouped under **Past appointments · last 30 days** / **Defenses passades · darrers 30 dies** with an explicit badge and muted treatment. | `p27.myDefence.agendaPastBadge`; `p27.myDefence.agendaPastGroup` | `/my-defence`; UI | <mark class="revision">Accepted. Past appointments remain within the past-30-days agenda window and are visually distinct from upcoming duties.</mark> |
| TFE overview | TFE overview | Visió general del TFE | The management view of topics and theses. | `nav.tfeOverview` | UI | Accepted. |
| Oversight | Oversight | Supervisió | The management and review navigation group. | `nav.oversightGroup` | UI | Accepted. |
| Committee and defence overview | Committee and defence overview | Visió general de tribunals i defenses | The read-only oversight view of enrolled theses, their active committee, and current defence appointment. | `nav.committeeDefenceOverview` | `/committee-defence`; UI | Accepted. Vice-dean sees all degrees; degree coordinator is restricted to the exact degree scopes already used by `/overview`; superuser sees all. |
| Committee and defence panel | Committee and defence | Tribunals i defenses | The top panel title on the read-only oversight view of enrolled theses, their committees, and their defence appointments. | `tfe.committeeDefence.kicker` | `/committee-defence`; UI | Accepted. Distinct from the **Oversight / Supervisió** navigation group label and aligned with **Committee and defence overview / Visió general de tribunals i defenses**. |
| Scheduling | Scheduling | Planificació | The defence scheduling workspace. | `nav.scheduling` | UI | Accepted. |
| Committees | Committees | Tribunals | The committee management workspace. | `nav.committeeManagement` | UI | Accepted. |
| Committee issues | Committee issues | Incidències de tribunals | The vice-dean issue queue. | `nav.committeeReview` | UI | Accepted. |
| Committee replacements | Committee replacements | Substitucions de tribunals | The clerk replacement queue. | `nav.committeeReplacements` | UI | Accepted. |
| Directory | Directory | Directori | The person and access directory. | `nav.directory` | UI | Accepted. |
| Profile filter | Profile | Perfil | The directory filter that selects people by profile kind: Teacher, Student, Staff, or External collaborator. | `relationship` | `/admin/people` | Accepted. The empty option is **All profiles / Tots els perfils**. The API parameter remains `relationship`; do not expose it as a UI label. |
| Reference data | Reference data | Dades de referència | Academic years, periods, degrees, knowledge areas, rooms, and calls. | `nav.reference` | UI | Accepted. |
| Outbox | Outbox | Cua de sortida | Transactional side effects waiting to be delivered. | `nav.outbox` | UI, docs | Accepted. |
| People policy | People policy | Política de persones | Account, profile, and availability policy. | `nav.peoplePolicy` | UI | Accepted. |
| Defence slots | Defence slots | Franges de defensa | Slot patterns, generated slots, and room blackouts. | `nav.slots` | UI | Accepted. |
| Account | Account | Compte | The current user's account page. | `nav.account` | UI | Accepted. |
| Sign out | Sign out | Tanca la sessió | End the current session. | `auth.signOut` | UI | Accepted. |
| Administration sections | Administration sections | Seccions d'administració | The group label for administrative navigation. | `nav.adminSections` | UI | Accepted. |
| Committee private notice | Private notice for the committee | Informe privat pel tribunal | The private plain-text notice visible to the current committee after approval. | `private_notice`; `PrivateApproverNotice` | Approver review, exceptional approval, dossier, UI, docs | Accepted. Use **informe privat** consistently in related Catalan copy; do not use **avís privat** or **avis privat**. Internal identifiers remain unchanged. |
| Approver private notice | Private approver notice | Informe privat del director o tutor | The private notice saved by the current approver for the committee. | `private_notice`; `PrivateApproverNotice` | Approver review, exceptional approval, dossier, UI, docs | Accepted. Related labels include **Informe privat desat**, **Esborrany d'informe privat reutilitzable**, and **No s'ha afegit cap informe privat.** Do not use **avís privat**. |
| Field requirement marker | Required / Optional | Obligatori / Opcional | Visible marker distinguishing mandatory and optional fields on the approval pages. | — | Approval pages (bugs-001 item 4); application-wide rollout tracked in bugs-002 item 1 | Accepted for the approval pages. Reuse the shared requirement tag and do not embed “optional” in the field label copy. |

## 8. Known deviations

There are no known deviations. The profile filter keeps the internal API query `relationship` as recorded in §7.

## 9. Change rule

Add a new row here before introducing a new user-facing term or changing an existing one. When a term changes, update the i18n catalogs, the affected documentation, and the tests in the same change. If a specialized guide owns the concept, link to it from this register instead of duplicating its rules.

## 10. See also

- [Evaluation results](evaluation-results.md) — authoritative for final evaluation values, `NP`, MH, and the unrecorded distinction.
- [Architecture](../architecture.md) — Appendix B contains the English domain glossary and the wider system design.
- [Frontend style guide](frontend-style-guide.md) — visual and interaction rules, including the terminology rules that apply to specific pages.
- [Teacher manual](../manuals/teacher.ca.md) — teacher-facing Catalan glossary and workflow states.
