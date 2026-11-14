# bugs-005 — Request topic access and table simplification

- **Phase:** 1
- **Type:** Bug report
- **Status:** Implemented
- **Opened:** 2026-11-14
- **Reported by:** sebas
- **Related:** plan.md; amend-002.md (overview table); bugs-003 (overview interactions)
- **Applied:** 2026-11-14
- **Verification:** `make check`; `make visual`

## Original report

<!-- Add the numbered report items here. Keep the reporter's wording unchanged. -->

1. **Student requests must allow to consult full topic**; student; /requests.

	- Expected: A student should be able to open a request topic full
      description when in /requests. A new icon in the requests row
      should open a right drawer with full topic details.
	- Actual: After a student requested a topic, catalogue disapears
      and only the request remains; but then full topic description
      cannot be consulted anymore.

2. **In full views co-advisors must be shown**; all; /thesis/id, topics.

	- Expected: when you open a full view of a topic or a thesis you
      expect to find all advisors and tutors related to it.
    - Actual: only owner advisor is shown.

3. **Simpler teacher open topics table**; teacher; /topics > offers.

    - Expected: Open topics table (and tab) simpler:
	  - Owner isn't printed in first column. Only coadvisor/external
        director if any.
	  - Title has no link associated, instead row ends with an always
        visible icon that opens the full topic rigth drawer.
	- Actual: owner is always shown and 'open full topic' is linked to
      title.

4. **Simpler teacher assigned topics table**; teacher; /topics > assigned.

    - Expected: Degree acronym in assigned topics table must appear
      between parenthesis after th student.
	- Actual: Degree acronym is printed under the title.

5. **Long titles overflow overview table**; vicedean; /overview.

    - Expected: table rows to be inside table framework although title
      is long.
	- Actual: long titles (ie: "Un Titol Extremadament Llarg que
      Ofereix Possibilitats Per Veure Com es Presentat") makes table
      row overflow (window size 1184).

6. **Remove footer text of topics>offers**; teacher; /topics>offers.

    - Expected: no footer text.
	- Actual: footer "Les ofertes assignades no apareixen a
      Ofertes. Aquí hi ha l'estudiant, l'etapa del treball i
      l'historial de sol·licituds."

7. **Remove header text of topics>assigned**; teacher; /topics>assigned.

    - Expected: no header text; hrule delimites table header.
	- Actual: header "Només consulta. L'acció és al treball."; hrule
      do not delimites clearly the table head.






## Assessment

Assessed on 2026-11-14.

| # | Result | Effort | Notes |
|---|---|---|---|
| 1 | Confirmed | M | Students have no topic-detail action on `/requests`, and the existing topic read guard rejects assigned topics |
| 2 | Partially confirmed | S | Catalogue and thesis detail already show all supervisors; the overview offer drawer and the new request drawer show only the owner |
| 3 | Confirmed | S | Teacher offers show the owner and a title button to the abstract drawer; the requested icon/trailing action is missing |
| 4 | Confirmed | S | Assigned rows show the degree code under the title instead of after the student |
| 5 | Confirmed | S | At 1184 px a long title expands the table beyond its wrapper; the text truncates, but the table layout still overflows |
| 6 | Confirmed | S | The assigned-offers footnote is rendered under the offers table |
| 7 | Confirmed | S | The assigned-tab lede is rendered above the table, and the table head has no clear top rule |

Result values: **Confirmed**, **Partially confirmed**, **Needs reproduction**,
**Not reproduced**, **By design**, **Needs spec**.

### 1. Students cannot open a requested topic

**Confirmed.** `/requests` renders the topic title as plain text for students.
The row has no topic-detail icon or drawer. The request payload carries only the
topic title, so the full description is not available from the request row.

The direct `GET /api/v1/topics/{id}` path is not a safe shortcut as-is:
`TopicService.get_topic` allows a student only while the topic is `OPEN` and
offered to their degree. A request can remain visible after the topic becomes
`ASSIGNED` or closed, at which point the student gets `403`.

**Fix.** Add a request-scoped topic read path. The preferred route is to let an
active student read a topic when they have a request for it, regardless of the
topic's current request-flow status, while keeping unrelated topics private.
Then add a trailing icon to the student request row, using the right-side
drawer and the existing full topic/abstract drawer content.

The drawer must include the full topic fields, including owner, co-advisors,
areas, confidentiality, degrees, and modality. Do not duplicate topic data in
`TopicRequestRead` if the existing topic read model can be reused.

### 2. Co-advisors in full views

**Partially confirmed.** The two existing full views already render the full
supervisor relationships:

- `TopicSupervisors` in `AbstractDrawer` shows the owner and optional
  co-advisor or external advisor;
- `ThesisFactsPanel` renders every thesis supervisor returned by the API,
  including co-advisors and tutors.

The gap is in the newer overview offer drawer, which has only `owner_name` and
does not expose co-advisor/external data. The request-topic drawer from item 1
would have the same gap unless it reuses the full topic model.

**Fix.** Add co-advisor/external-advisor data to the overview offer read model
or reuse `TopicRead` for that drawer. Keep the owner visible in full views; only
the teacher offers table should omit it.

### 3. Simplify the teacher offers table

**Confirmed.** The offers table currently renders `TopicSupervisors` in the
title cell, which always includes the owner, and uses the title as a button for
the abstract drawer.

**Fix.** The table should show the title as plain text and omit the owner from
the first column. Show a co-advisor or external advisor line only when one
exists. Add a trailing detail icon that opens the full topic in the existing
right-side drawer. The drawer itself keeps the owner and all supervisors.

**Decision.** The icon is rendered at the end of the existing actions cell,
after the `RowActions` group, rather than as a new final column. It remains
visible regardless of the action-count policy and fits the existing mobile
card action block.

### 4. Degree acronym in assigned rows

**Confirmed.** The assigned table puts `topic.degrees` under the title. The
student column shows only the short student name.

**Fix.** Move the degree acronym to the student cell:
`A. Student (GINF)`. For a double-degree thesis, use the primary degree code,
not the complete base-degree snapshot list. Add `primary_degree_code` to
`TopicThesisRead` if it is not already available from the topic projection.

### 5. Long overview titles overflow the table

**Confirmed at 1184 px.** The title text itself is truncated, but the table's
automatic layout expands the columns beyond the table wrapper; measured at
1184 px, the table was about 955 px wide inside an 856 px wrapper, causing
44 px of document overflow.

**Fix.** Make the overview table use `table-layout: fixed` at all widths, with
explicit column widths and the title cell as a truncating cell. Keep the title
tooltip. Do not rely on the text’s `max-width` alone; the table layout must also
respect the wrapper.

### 6. Remove the offers footnote

**Confirmed.** The offers tab renders `tfe.topic.assignedHint` beneath the table.
Remove the paragraph and its translation key.

### 7. Remove the assigned-tab lede and clarify the table head

**Confirmed.** The assigned tab renders `tfe.topic.assignedLede` before the
table. Remove it.

**Decision.** Do not add a new table border yet. The tab row already carries a
bottom rule; with the lede removed, that rule sits directly above the table
header, and the first body row already supplies the line below the header. If
the visual check still looks ambiguous, add a page-specific top rule to the
assigned table only; do not change the global `.data-table` header rule.

## Implementation order

1. Extend student topic-read authorization and add the request-row topic icon/drawer.
2. Simplify the teacher offers table, move the assigned degree acronym, and remove the two explanatory texts.
3. Fix the overview table layout for long titles.
4. Complete co-advisor data in the overview offer drawer and the request-topic drawer.
5. Update unit and visual tests, including the 1184 px long-title case.

## Resolution

| # | Commit | Result |
|---|---|---|
| 1 | `be8fe25` | Students can fetch their requested topic and open the full topic drawer from the request row |
| 2 | `be8fe25` | Overview offer drawer includes co-advisors and external advisors; request drawer reuses the full topic view |
| 3 | `be8fe25` | Teacher offers omit the owner, render the title as plain text, and end with a detail icon |
| 4 | `be8fe25` | Assigned rows show the primary degree acronym after the student |
| 5 | `be8fe25` | Overview tables use a fixed layout and stay inside the wrapper at 1184 px |
| 6 | `be8fe25` | Removed the offers footer |
| 7 | `be8fe25` | Removed the assigned-tab lede; the existing tab-row rule delimits the header |

**Verification:** `make check` passed with 168 backend tests, 1 skipped
PostgreSQL test, and 239 frontend tests. `make visual` passed 19 checks with 3
project-specific skips.

## Follow-up — long overview titles still overlap (2026-11-14)

**Report.**

> long titles in /overview tables continue having problems. Review the last
> modification applied.

**Confirmed.** The first fix set `table-layout: fixed` and added percentage
widths to the body cells, but the first row is the header row, and the `<th>`
cells did not carry those width classes. The browser therefore divided the
columns evenly instead of applying the intended percentages. The title span
also kept `max-width: 30rem`: it rendered 480 px wide inside a 216 px cell at
1440 px and inside a 164 px cell at 1184 px, painting over the next columns.
The previous visual check compared only the table and wrapper widths, which
matched while the title overflowed inside the table.

**Fix.**

- Apply the width classes to the header cells as well as the body cells, so
  `table-layout: fixed` uses the intended column widths.
- Truncate titles and owner names at 100% of their cell instead of a fixed rem
  cap.
- Clip non-detail body cells and let status/confidentiality text wrap inside
  their column.
- Rebalance the thesis columns; drop modality below 1200 px and the remaining
  lower-priority columns below 980 px so the overview keeps readable columns
  at every width.
- Extend the 1184 px visual check to both overview tables and assert that the
  title rectangle stays inside its cell and does not cross the next visible
  column.

**Applied:** `c12e237`.

**Verification:** `make check` passed with 168 backend tests, 1 skipped
PostgreSQL test, and 239 frontend tests. `make visual` passed 19 checks with 3
project-specific skips.

## Follow-ups

- No open follow-ups. The icon placement, assigned-header treatment and
  request-drawer reuse decisions are implemented.
