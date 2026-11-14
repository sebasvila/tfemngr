# bugs-004 — Compact names and knowledge areas

- **Phase:** 1
- **Type:** Bug report
- **Status:** Implemented
- **Opened:** 2026-11-14
- **Reported by:** sebas
- **Related:** plan.md
- **Applied:** 2026-11-14
- **Verification:** `make check`; `make visual`

## Original report

<!-- Add the numbered report items here.
     Keep the reporter's wording unchanged. -->

1. **In tables, use reduced person names**; all profiles.

   - Expected: Person names in tables must be written in a reduced
     way.
   - Actual: Person names are written as Name+Surname
   - Context: Many tables suffer with lack of horizontal space. Person
     names could be written in a reduced format:

     - use last_name exactly as stored;
     - split only first_name on whitespace;
     - skip lowercase connector words;
     - uppercase each initial with the active locale;
     - preserve accents;
     - join initials without spaces and append one dot;
     - fall back to display_name when the structured fields cannot
       produce a valid short name.
	 - For instance: "Pere Garriga" is reduced to "P. Garriga" and
       "José Miguel Giménez" to "JM. Giménez"

	The full name is available when you consult other visualizations
    like full thesis table or topic drawer, for instance.

	Sorting of tables or searching are don considering full name.

2. **Knowledge areas must be visible**; all; /account, /theses/id, ...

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
| 1 | Confirmed | M | No short-name projection exists; the computation rule is now specified, with a few edge cases still to lock down |
| 2 | Confirmed | M | Topics have area data but do not render it in the abstract drawer; theses and the self account lack the necessary read-model fields |

Result values: **Confirmed**, **Needs reproduction**, **Not reproduced**,
**By design**, **Needs spec**.

### 1. Reduced person names in tables

**Confirmed.** The backend projects `Person.display_name` as
`first_name + last_name` and every compact table uses that value directly.
There is no `short_name` field and no shared formatter. The computation must be
derived centrally from `Person.first_name` and `Person.last_name`; it is not a
user-entered or user-editable field. The affected surfaces include:

- `/admin/people` — `DirectoryTable` person names;
- `/requests` and request history — student names;
- `/topics` — assigned student names;
- `/theses-in-progress` — student names;
- `/overview` — owner and student names;
- `/registrar` — student names;
- `/confidentiality` — owner names.

Full names must remain in detail pages and drawers: the thesis detail,
the topic abstract drawer, the offer detail drawer, forms, and confirmation
dialogs. Search and sorting must continue to use the full name.

The report now fixes the main rule: use the full `last_name`, split only
`first_name` on whitespace, skip lowercase connector words, uppercase initials
with the active locale, preserve accents, join initials without spaces and
append one dot, and fall back to `display_name` when the structured fields
cannot produce a valid short name. This resolves the compound-surname case:
`Marta Puig Soler` becomes `M. Puig Soler`, not `MP. Soler`.

**Remaining edge cases to lock down:**

- define the exact connector-word set and whether capitalized forms are
  treated as names;
- confirm that hyphenated given names remain one token, so `Jean-Pierre`
  becomes `J.` rather than `JP.`;
- confirm that already punctuated initials are normalised (`J. R. R.` becomes
  `JRR.`);
- define the fallback for mononyms, empty names, and external persons whose
  name is an organisation;
- confirm that duplicate short names are acceptable because the full name
  remains in the tooltip and detail views.

**Implemented defaults.** The shared projection uses the full `last_name` and
splits only `first_name`. The lowercase particles skipped are:
`da`, `das`, `de`, `del`, `dels`, `den`, `der`, `di`, `dos`, `du`, `el`,
`els`, `i`, `la`, `las`, `los`, `van`, `von`, and `y`. Matching is
case-sensitive; capitalized words are treated as names. Hyphenated given names
stay one token, existing punctuation is ignored when taking the first letter,
accents are preserved, and mononyms or unparseable names fall back to the full
display name. A computed `short_name` is present in the table read models; the
full-name fields remain for search, sorting, tooltips, and detail views. No
stored column or user-editable field was added.

### 2. Knowledge areas in full entity views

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

1. Lock down the remaining short-name edge cases and add the shared projection.
2. Use the short name only in compact table cells; keep full names for search,
   sorting, tooltips, and detail views.
3. Add the missing area data to the topic/thesis/account read models.
4. Render areas in the topic drawer, offer drawer, thesis facts panel, and
   account summary.
5. Update unit and visual tests for compact names, full-name detail views, and
   area visibility.

## Resolution

| # | Commit | Result |
|---|---|---|
| 1 | `79256f1` | Added the computed short-name projection and used it in compact tables; full names remain in detail views and tooltips |
| 2 | `79256f1` | Added primary/secondary areas to topic, offer, thesis, and account read models and rendered them in full entity views |

**Verification:** `make check` passed with 168 backend tests, 1 skipped
PostgreSQL test, and 237 frontend tests. `make visual` passed 18 checks with 2
project-specific skips.

## Follow-ups

- Home cards still use full names because they are not tables; confirm whether
  they should follow the compact rule later.
- Duplicate short names are accepted because the full name remains available
  in the tooltip and detail views.
- `/account` shows teacher knowledge areas only for an active Teacher profile.
