<div class="revision-legend">

**Revision history.** Only the latest revision is highlighted in the body; the table below is the complete record.

</div>

| # | Date | Change set |
|---|---|---|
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

## 2. Rules

- Use **Registrar's Office / Secretaria acadèmica** when referring to the people or office that confirm inscriptions and perform formal tasks.
- Do not use **registrar** or **registry** alone as the user-facing name of that office.
- Use **Academic Administration / Gestió acadèmica** for the wider administrative domain, not as a synonym for the Registrar's Office.
- Use **Academic Record / Expedient acadèmic** for the record itself. Do not use “registre” as a generic name for the office.
- Use **Academic Information System / Sistema d'Informació Acadèmica** when referring to the applications and files used by the University to manage academic administration.
- Keep **registrar** as an internal technical identifier in code, API paths, permissions, database entities, and migrations. Internal identifiers do not need to follow user-facing terminology.
- Keep the staff role **Clerk administrator / Administrador de gestió acadèmica** distinct from the Registrar's Office. **Clerk / Administratiu** remains the role label for day-to-day academic administration work.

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

<div class="revision">

## 5. See also

- [Evaluation results](evaluation-results.md) is authoritative for final
  evaluation values, `NP`, and MH. Add new evaluation-result terms there, not in
  this glossary.

</div>
