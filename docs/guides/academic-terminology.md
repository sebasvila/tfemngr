<div class="revision-legend">

**Revision history.** Only the latest revision is highlighted in the body; the table below is the complete record.

</div>

| # | Date | Change set |
|---|---|---|
| 3 | 2026-11-28 | Added the accepted UI terms for academic period, topic/thesis scope, committee participation, time window, and run; retained `Incidència`. |
| 2 | 2026-11-17 | Added a cross-reference to the evaluation-results guide. |
| 1 | 2026-11-04 | New document. This glossary records the academic-administration terminology adopted on 2026-11-04. |

# Academic terminology

## 1. Terms

| Concept | English | Catalan | Use |
|---|---|---|---|
| The office or team that performs inscriptions and formal academic acts | **Registrar's Office** | **Secretaria acadèmica** | People, office, workspace, contact point |
| The broader administrative function that includes enrolment, records, titles, and formal processes | **Academic Administration** | **Gestió acadèmica** | Domain descriptions and documentation |
| The authoritative record of a student's academic life | **Academic Record** | **Expedient acadèmic** | Record labels, identifiers, references |
| The applications and systems used to manage academic administration | **Academic Information System** | **Sistema d'Informació Acadèmica** | References to the supporting systems |
| The staff role that administers accounts and academic workflows | **Clerk administrator** | **Administrador de gestió acadèmica** | Role labels; not the office |
| The act of registering a thesis | **Inscription** | **Inscripció** | Workflow state, actions, status copy |
| <mark class="revision">The academic period that contains terms, calls, and deadlines</mark> | <mark class="revision">**Academic period**</mark> | <mark class="revision">**Període acadèmic**</mark> | <mark class="revision">Replaces Term/Semestre in Catalan UI; keep `Term` as the internal identifier.</mark> |
| <mark class="revision">The area of a topic or thesis</mark> | <mark class="revision">**Area / scope**</mark> | <mark class="revision">**Àmbit**</mark> | <mark class="revision">Topic/thesis labels, committee/area matching, and availability scope.</mark> |
| <mark class="revision">The reference-data knowledge-area entity</mark> | <mark class="revision">**Knowledge area**</mark> | <mark class="revision">**Àrea de coneixement**</mark> | <mark class="revision">Reference-data catalogue and teacher profile scope until a separate rename is ordered.</mark> |
| <mark class="revision">A teacher's service on a committee</mark> | <mark class="revision">**Committee participation**</mark> | <mark class="revision">**Participació en tribunals**</mark> | <mark class="revision">Teacher-facing navigation, headings, and back links; not “servei al tribunal”.</mark> |
| <mark class="revision">A time window for enrolment, defence, or issue reporting</mark> | <mark class="revision">**Window**</mark> | <mark class="revision">**Període**</mark> | <mark class="revision">Use “període de matrícula”, “període de defensa”, “període d'incidències”; avoid “finestra”.</mark> |
| <mark class="revision">One committee-assignment or scheduling run</mark> | <mark class="revision">**Run**</mark> | <mark class="revision">**Tongada**</mark> | <mark class="revision">Committee/scheduling run noun only; keep “execució” for system execution and verbs.</mark> |
| <mark class="revision">A committee member's issue</mark> | <mark class="revision">**Issue**</mark> | <mark class="revision">**Incidència**</mark> | <mark class="revision">Retained by owner decision; do not introduce “impediment”.</mark> |

## 2. Rules

- Use **Registrar's Office / Secretaria acadèmica** when referring to the people or office that confirm inscriptions and perform formal tasks.
- Do not use **registrar** or **registry** alone as the user-facing name of that office.
- Use **Academic Administration / Gestió acadèmica** for the wider administrative domain, not as a synonym for the Registrar's Office.
- Use **Academic Record / Expedient acadèmic** for the record itself. Do not use “registre” as a generic name for the office.
- Use **Academic Information System / Sistema d'Informació Acadèmica** when referring to the applications and files used by the University to manage academic administration.
- Keep **registrar** as an internal technical identifier in code, API paths, permissions, database entities, and migrations. Internal identifiers do not need to follow user-facing terminology.
- Keep the staff role **Clerk administrator / Administrador de gestió acadèmica** distinct from the Registrar's Office. **Clerk / Administratiu** remains the role label for day-to-day academic administration work.
- <mark class="revision">Use **Període acadèmic** for the Catalan UI concept previously called **Terme** or **Semestre**. Keep `Term` as the internal technical identifier.</mark>
- <mark class="revision">Use **Àmbit** for the area of a topic or thesis and for committee/area matching. Keep **Àrea de coneixement** for the reference-data catalogue and teacher profile scope until the reference entity is explicitly renamed.</mark>
- <mark class="revision">Use **Participació en tribunals**, not **Servei al tribunal**, for the teacher-facing committee role. Use natural verb forms such as “participeu” where a verb is needed.</mark>
- <mark class="revision">Use **Període** for enrolment, defence, and issue-reporting windows. Do not use **Finestra** for those user-facing periods.</mark>
- <mark class="revision">Use **Tongada** for one committee-assignment or scheduling run. Keep **Execució** for system execution, runtime state, and the verb “executar”.</mark>
- <mark class="revision">Keep **Incidència** for a committee member's issue. Do not use **Impediment** in the current UI.</mark>

## 3. Preferred examples

| Avoid | Prefer |
|---|---|
| “The registrar confirmed the inscription.” | “The Registrar's Office confirmed the inscription.” |
| “Pending registrar” | “Awaiting Registrar's Office” |
| “Registrar user ID” | “Academic record ID” |
| “Registrar reference” | “Academic record reference” |
| “Clerk MFA” | “Academic administration MFA” |
| “Registre” as the office | “Secretaria acadèmica” |
| “Pendent de registre” | “Pendent de la Secretaria acadèmica” or “Pendent d'inscripció” |
| “Referència del registre” | “Referència de l'expedient acadèmic” |

## 4. Change rule

New user-facing copy, templates, and documentation must use this glossary. If a new concept is needed, add it here before introducing a competing label.

## 5. See also

- [Evaluation results](evaluation-results.md) is authoritative for final
  evaluation values, `NP`, and MH. Add new evaluation-result terms there, not in
  this glossary.
