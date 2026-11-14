# bugs-004 — Compact names, overview titles, and knowledge areas

- **Phase:** 1
- **Type:** Bug report
- **Status:** Open
- **Opened:** 2026-11-14
- **Reported by:** sebas
- **Related:** plan.md; amend-002.md (overview table style)
- **Applied:** —
- **Verification:** —

## Original report

<!-- Add the numbered report items here.
     Keep the reporter's wording unchanged. -->

1. **In tables, use reduced person names**; all profiles.

   - Expected: Person names in tables must be written in a reduced
     way.
   - Actual: Person names are written as Name+Surname
   - Context: Many tables suffer with lack of horizontal space. Person
     names could be written in a reduced format:

	 - Name is reduced to the inicial letter in capitals followed by
       a dot a space and the surname.
	 - If name has two or more words, the capitals of every initial
       are used an a single dot added.
	 - For instance: "Pere Garriga" is reduced to "P. Garriga" and
       "José Miguel Giménez" to "JM. Giménez"

	The full name is available when you consult other visualizations
    like full thesis table or topic drawer, for instance.

2. **In overview table long titles must be reduced**; vicedean; /overview.

   - Expected: Long titles in /overview table must be length limited
     and a tooltip with de full title made available on mouseover.
   - Actual: Titles are fully written.
   - Context: (see also ammend-002, style) This is an easy way to
     avoid long titles to break table aligments.

3. **Knowledge areas must be visible**; all; /account, /theses/id, ...

   - Expected: Knowledge areas (primary and, if applies, secondary)
     must be visible in all pages that show full information of an
     entity. Say, the topic drawer; the full thesis details; the user
     account.
   - Actual: is not shown
   - Context: It is an important classification attribute that must be
     known to users, but is not important enough to be shown on space
     contrained tables.


## Assessment

Assessed on 2026-11-14.

| # | Result | Effort | Notes |
|---|---|---|---|
| 1 | Confirmed | M | No short-name formatter or short-name read-model field exists; the rule needs a surname/compound-name decision |
| 2 | Not reproduced | S | Current overview titles already truncate with ellipsis and expose the full title through `title`; add a long-title regression check |
| 3 | Confirmed | M | Topics have area data but do not render it in the abstract drawer; theses and the self account lack the necessary read-model fields |

Result values: **Confirmed**, **Needs reproduction**, **Not reproduced**,
**By design**, **Needs spec**.

### 1. Reduced person names in tables

**Confirmed.** The backend projects `Person.display_name` as
`first_name + last_name` and every compact table uses that value directly.
There is no `short_name` field and no shared frontend formatter. The affected
surfaces include:

- `/admin/people` — `DirectoryTable` person names;
- `/requests` and request history — student names;
- `/topics` — assigned student names;
- `/theses-in-progress` — student names;
- `/overview` — owner and student names;
- `/registrar` — student names;
- `/confidentiality` — owner names.

Full names must remain in detail pages and drawers: the thesis detail,
the topic abstract drawer, the offer detail drawer, forms, and confirmation
dialogs.

**Needs spec.** A formatter based only on `display_name` cannot reliably
distinguish a compound surname from multiple given names. For example,
`Marta Puig Soler` could become `MP. Soler` even if her surname is
`Puig Soler`. Confirm these rules:

- the last name is always the full surname, or compound surnames need a
  separate field;
- how hyphenated or particle surnames are treated;
- whether accented initials keep their accent (`Á.` vs `A.`);
- whether names already in uppercase preserve their casing;
- whether external persons and staff follow the same rule.

**Recommended approach.** Add a shared backend `short_name` projection based on
`Person.first_name` and `Person.last_name`, then use it only in compact table
cells. A frontend-only split of `display_name` avoids API changes but is not
safe for compound surnames. Full-name fields remain unchanged for detail
views.

### 2. Long overview titles

**Not reproduced on current code.** The overview table already uses
`overview-title` / `overview-cell-text` truncation:

- the title span is limited to 30 rem on desktop and 100% on narrow screens;
- `overflow: hidden`, `text-overflow: ellipsis`, and `white-space: nowrap`
  produce the shortened visual title;
- the full title is available through the native `title` tooltip.

This was part of the overview implementation in `amend-002`. The report is
likely from an earlier build or from a table surface other than the overview
tables. Add a long-title fixture to the overview tests and verify the title
column does not widen the table. If a different table still expands, identify
that surface rather than changing the global table rules.

### 3. Knowledge areas in full entity views

**Confirmed.** Knowledge areas are not consistently available:

- **Topic abstract drawer:** `TopicRead` already includes `main_area` and
  `secondary_area`, but `AbstractDrawer` renders neither. This is a direct
  frontend omission.
- **Overview offer drawer:** `TopicOverviewRead` contains only the title,
  abstract, owner, modality, degrees, and confidentiality. It needs main and
  secondary area names if the offer drawer is included in “full information”.
- **Thesis detail:** `ThesisRead` carries `main_area_id` and
  `secondary_area_id`, but not the area names. `ThesisFactsPanel` shows degrees,
  credits, modality, and supervisors, but no areas. This affects both the
  advisor/tutor thesis page and the student’s My thesis detail.
- **Account page:** `UserRead` contains no knowledge areas. The account summary
  shows profiles, student degree, roles, and account data, but not the
  areas attached to an active Teacher profile. This needs a session/read-model
  addition (or a self-service profile endpoint).

**Fix.** Add area names or area objects to the relevant read models, then
render them as ordinary facts:

- `AbstractDrawer`: primary and optional secondary area;
- overview offer drawer: primary and optional secondary area;
- `ThesisFactsPanel`: primary and optional secondary area;
- `AccountPage`: teacher knowledge areas for the signed-in teacher.

Keep tables compact: areas belong in full entity views, not in the overview
table or other space-constrained lists. The directory edit drawer already
exposes teacher area selection; confirm that its read-only representation is
sufficient there.

## Implementation order

1. Settle the short-name and compound-surname rules.
2. Add the shared short-name projection and use it in the compact tables.
3. Add the missing area data to the topic/thesis/account read models.
4. Render areas in the topic drawer, offer drawer, thesis facts panel, and
   account summary.
5. Add a long-title regression fixture for the overview table; fix only if it
   fails.
6. Update unit and visual tests for compact names, full-name detail views, and
   area visibility.

## Resolution

| # | Commit | Result |
|---|---|---|
| 1 | — | Pending name-format decision |
| 2 | — | Current behavior verified; regression test pending |
| 3 | — | Pending read-model and view changes |

**Verification:** Not run; the report is open.

## Follow-ups

- Define compound-surname and initial formatting rules before implementing
  item 1.
- Confirm whether “tables” includes Home cards or only table rows.
- Confirm whether `/account` should show areas only for an active Teacher
  profile, or also the student’s degree/area context.
- The current overview title behavior is already covered by `amend-002`; do not
  reintroduce a second truncation rule.
