# Amendment 002: New overview page policy

- **Phase:** 1
- **Type:** Amendment
- **Status:** Implemented
- **Opened:** 2026-11-12
- **Applied:** 2026-11-13
- **Commits:** `34af73e`, `cb77a1a`

> **New document.** This amendment records the assessment and implementation
> of the revised TFE overview policy. There is no previous revision to compare
> against.

- *Date:* 12-nov-2026 15:54

Overview is a page that shows the current open topics and running
theses. It was intended as a transparency mechanism available to all
teachers and staff.

After reviewing it, this settled policy is abandoned favouring a new
policy described in what follows.

New policy defines the overview page as a management
instrument. Details follow.

### Visibility

1. Overview page is only visible to:
   - Teacher profile with vicedean or degree coordinator roles
   - Staff profile
   
2. Teacher degree coordinator only can view records related to the
   degrees he coordines. Other profiles can view all records.
   
3. In the case the same person is coordinator of several degrees he
   can access the union of the records of each degree.

Double degree visibility are defined by previous rules. However, to
make this corner case clearly:

- A coordinator scoped to a double degree sees that double degree’s
  DDST records;
- A coordinator scoped only to base degrees does not inherit DDST
  access;
- A coordinator with both base and double-degree scopes gets the
  union; 
- One designated teacher covering all double degrees receives all
  double-degree scopes.



### Page organization

Page must be organized into two tabs:

1. Open topics. The open topics that can be currently requested by a
   student.

2. Theses. The theses currently going on, from draft state to the
   end. Cancelled theses are not shown.

If a thesis are in second tab, its topic is not shown in first tab.

Topic table must have these columns:
- Topic title (linked to abstract); modality
- Advisor/Tutor (in the sense of owner)
- Degrees ofered
- Confidentiality

Thesis table:
- Thesis title; modality
- Advisor/Tutor (in the sense of owner)
- Confidentiality
- Student assigned (and primary degree acronym between parenthesis)
- Status
- Icon giving access to the thesis description page (as presented also
  to advisor/tutor).

Both tables must have these filters if apply (depending on if it is
the full table or a projected table on a degree(s):
- Search by title, student, advisor/tutor
- Degree
- Confidentiality


### Style (aesthetics)

Regarding tables style, an effort must be done to obtain dense but
readable tables. Expect a number between 200-300 rows. Row typesetting
must be done preferably in text without labels or other graphic
elements (this is to achieve small interline skips). Text decorations
included color can be used. Titles, that sometimes could be long, must
be limited to a reasonable lenght and a tooltip used to access the
full title. When exist, like in degrees, the acronym must
be used. Tables are preferably continuous and not paginated.

In the case of small width devices, like mobile phones, the preferred
solution is to reduce the columns distilling the more important
ones. This is not a big issue given the possibility to open the full
thesis description, with all the data available. A proposed (sub)set
of fields is as follows:

Topic table:
- Topic title (linked to abstract)
- Advisor/Tutor (in the sense of owner)
- Degrees ofered

Thesis table:
- Thesis title
- Advisor/Tutor (in the sense of owner)
- Student assigned (and primary degree acronym between parenthesis)
- Icon giving access to the thesis description page (as presented also
  to advisor/tutor).

## Assessment

Reviewed on 2026-11-13 against the implemented overview page.

### Settled policy points

- The overview is a management view for `VICEDEAN`, `DEGREE_COORDINATOR`,
  and staff profiles. Plain teachers do not see or reach it.
- Staff and vice-deans see all records. A degree coordinator sees only the
  union of their exact degree scopes.
- Double-degree scopes are exact: a double-degree coordinator sees its DDST
  records; a base-degree coordinator does not inherit them. A coordinator
  with both scopes gets the union.
- The earlier “vice-dean and coordinator on the same teacher profile” case is
  gone. It is incompatible with the current user model, which permits at most
  one optional Teacher responsibility.
- The overview has two tabs: requestable open topics and current theses.
  A topic with a current thesis is not listed among open topics.
- Mobile uses a reduced column set rather than record cards.
- Areas, date since open, and confidentiality-reason tooltips are out of
  scope. This keeps the implementation read-only and avoids a topic schema
  migration.

### Gaps found and addressed

1. The route and backend admitted plain teachers, and coordinators received
   unscoped results.
2. The open-topics query included assigned topics and topics with a current
   thesis.
3. The topic overview did not expose the abstract, so the title could not open
   it.
4. The thesis overview did not expose the source-topic owner or the primary
   degree acronym.
5. The page had no search, degree, or confidentiality filters.
6. Both APIs capped lists at 100 records, while the policy expects 200–300
   continuous rows.
7. The page used status and confidentiality chips, two-line subtitles, and
   responsive record cards, which did not meet the dense-table or mobile
   column-reduction policy.
8. Staff could not open the thesis detail route, and coordinators could not
   read a thesis outside their own supervision even when it was in scope.
9. Architecture, authorization, style-guide, route, shell, overview, and
   oversight tests still encoded the old policy.

## Implementation record

- Backend implementation: `34af73e` — Scope the TFE overview read model.
- Frontend implementation: `cb77a1a` — Rebuild the TFE overview page.

### Backend: access and read model

- Added `backend/modules/identity/overview.py` with one shared policy:
  superuser, both clerk roles, and vice-dean are global readers;
  `DEGREE_COORDINATOR` receives its exact `actor.scopes`; every other account
  is denied.
- `GET /tfe-overview/topics` now returns only `OPEN` topics and applies a
  `NOT EXISTS`-style anti-join for topics with a non-cancelled thesis.
- Coordinator topic filtering matches the exact offered degree IDs. It does
  not expand base-degree scopes through `DoubleDegreeBase`.
- `GET /tfe-overview/theses?scope=ALL` is available to coordinators and filters
  on the thesis primary degree. Base-degree snapshots do not grant DDST access.
- `GET /theses/{id}` now allows a coordinator to read a thesis whose primary
  degree is in scope; existing owner, supervisor, student, staff, and
  vice-dean access remains unchanged.
- `TopicOverviewRead` now carries title, abstract, owner name, modality,
  offered degree codes, confidentiality status, and embargo months. Obsolete
  assigned-student and thesis-state fields were removed.
- `ThesisOverviewRead` now carries the source-topic owner name and the
  `PRIMARY` degree code. The existing supervisor, registrar, and agreement
  fields remain available to the My theses view.
- Both overview endpoints accept up to 500 rows. Pagination remains in the API
  for compatibility, but the overview requests the full visible set and has no
  pagination controls.

### Frontend: dense management view

- `/overview` is now gated to vice-deans, coordinators, and staff in
  `routeMeta.ts`; plain teachers see the unavailable page.
- Both tabs are available to every allowed reader. The first tab is labelled
  **Open topics**.
- The page uses a dedicated dense table instead of `ResourceTable`’s
  record-card mode:
  - text statuses and confidentiality, with colour and no chips;
  - compact padding;
  - titles truncated with the full title in a `title` tooltip;
  - degree acronyms;
  - topic titles open an abstract drawer;
  - thesis rows link to `/theses/{id}?from=overview` through an accessible
    document icon.
- Mobile removes lower-priority columns instead of turning rows into cards:
  - topics keep title, advisor/tutor, and degrees;
  - theses keep title, advisor/tutor, student with primary degree, and the
    detail icon.
- Filters are applied in place over the loaded rows:
  - title and advisor/tutor for topics;
  - title, student, and advisor/tutor for theses;
  - degree;
  - confidentiality.
- Degree options are derived from the visible rows, so vice-deans and
  coordinators do not need `REFERENCE_READ`. A degree filter with only one
  option is omitted.
- `ThesisPage` gained a `from=overview` return path and a staff fallback back
  to the overview.

### Documentation

- Updated `docs/architecture.md` for the new overview audience, endpoint
  surface, and coordinator layout.
- Updated `docs/guides/authorization-model.md` for scoped coordinator access
  and the exact overview endpoint rules.
- Updated `docs/guides/frontend-style-guide.md` with the dense overview-table
  exception and mobile column reduction rule.

### Verification

- `make check` passed: 157 backend tests passed, 1 PostgreSQL test skipped,
  234 frontend tests passed, schema and OpenAPI checks passed, and the
  production build passed.
- `make visual` passed: 18 checks passed and 2 project-specific checks were
  skipped. The new overview scenario covers the desktop dense table and the
  mobile reduced-column table.
- Added `tests/test_overview_scope.py` for exact single, double, and combined
  coordinator scopes, including the DDST-base isolation and thesis detail
  access.
- Updated `tests/test_oversight.py` so plain teachers are denied, while
  vice-deans and staff see the full overview.
- Extended the frontend overview tests for coordinator and staff access,
  abstract opening, filtering, the thesis detail link, and the new columns.

### Deliberate limits

This implementation does not add `opened_at`, area columns, confidentiality
reasons, or server-side overview filters. Those are outside the revised policy.
Filters operate client-side because the expected volume is 200–300 rows and the
page loads the full visible set.

