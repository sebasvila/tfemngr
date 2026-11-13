# bugs-001 — Human-testing bugs and improvements

- **Phase:** 1
- **Type:** Bug report
- **Status:** Implemented
- **Opened:** 2026-11-11
- **Applied:** 2026-11-11
- **Verification:** `make check`; `make visual`

<mark class="revision">Revision note:</mark> Highlighted material is the assessment added on 11 Nov 2026. The original report below is unchanged.

## Bugs list

1. Teacher profile; with one assigned topic. 
   'My topics' > 'Assigned' tab > 'Requests'
   
   Opens the historical requests page of this topic but changes the
   rail page to 'request inbox'. This is, the historical record is
   shown as being in the 'request inbox' what is false, because it is
   an historical record. Moreover, this page contains a link with text
   'show the whole inbox' that makes no sense. Page lacks a return to
   assigned requests button despite this is the default
   policy. Additionally:
   - The 'Assigned' label makes no sense because you are inspecting
     always assignted opics.
   - The 'Open thesis' makes no sense because is redundant respect the
     same button in the corresponding topic.
   - A column with request timestamps would be useful
   - Instead of 'Requests: 1' standarize the same aesthetics used in
     YYYY: a small circle with the number inside just after the title.
   
2. Teacher profile; some theses active.
   'My theses' > 'waiting for the registrars office' group.
   - Instead of '1' at end of group head, standarize the same
     aesthetics used in YYYY: a small circle with the number inside
     just after the title of the group.

3. Teacher profile; published topic.
   'My topics' 
   - Topic title is a link but do not follows the standard style fot
     links in this application: thin underline that becames thick when
     pointer over link.
	 
4. Student profile; a topic accepted pennding of inscription,
   'My requests'
   - Requests lack request timestamps. Just for historical record.
   
5. Teacher profile; a topic published requested by two students.
   'My requests'
   - The group that encloses both requests has a label 'published' in
     the group head that makes no sense. All topics in 'My requests'
     should be published.
   - Instead of 'Requests: 1' standarize the same aesthetics used in
     YYYY: a small circle with the number inside just after the title.
	 
6. Teacher profile; a topic created.
   'My topics'
   - Buttons associated to each topic have a neutral aesthetics as
     said by standard, but these buttons do not give feed back when
     mouseover (or feedback coincides with background sometimes).

<div class="revision">

## Assessment (11 Nov 2026)

All six items are confirmed UX/UI defects. None requires a data migration. Items 1, 4 and 5 change the same request page; items 2, 3 and 6 are small independent fixes.

| # | Result | Effort |
| --- | --- | --- |
| 1 | Confirmed | M |
| 2 | Confirmed | S |
| 3 | Confirmed | S |
| 4 | Confirmed | S |
| 5 | Confirmed | S |
| 6 | Confirmed | S |

Effort: **S** small, **M** medium.

### 1. Topic request history is presented as the inbox

Confirmed. The Assigned tab links to `/requests?topic=<id>`, so the rail and page title stay on **Request inbox**. The filtered view keeps the **Show the whole inbox** link, has no route back to the Assigned tab, repeats **Open thesis** inside every request row, shows the topic status badge, has no timestamp column, and uses the text count **Requests: 1**.

Recommended fix: move the history destination under My topics, for example `/topics/assigned/requests?topic=<id>`, and label it **Request history**. Add a named back link to the Assigned tab, remove the inbox link, the group status badge and the redundant per-request **Open thesis** action, add a **Requested** column and replace the text count with the shared count chip. Query the endpoint by `topic_id` instead of fetching the first page of all teacher requests and filtering it client-side. Keep the old URL as a redirect if bookmarks matter.

The meaning of the **Assigned** tab label is still useful: it distinguishes Assigned from Offers. The meaningless label is the status badge shown inside the request group.

### 2. Group count in My theses

Confirmed. The count is rendered as plain muted text instead of a count chip. Extract the chip already used on Home into a shared component and place it immediately after the group title. Reconcile the chip with the style guide rule that counts use a neutral chip before reusing the clay tone.

### 3. Topic title link treatment

Confirmed. The offer title is a button that opens the abstract drawer, not an anchor, so the global anchor rules do not reach it. It lacks the base 1 px underline and the 2 px hover underline, and it inherits the muted abstract colour instead of the bold ink title colour.

Recommended fix: keep the button semantics and apply the title-link treatment to `.abstract-preview.cell-link`: bold ink, 1 px underline, 2 px on hover, and the shared focus ring. Cover the stylesheet rule in the teacher-topics test because jsdom does not apply the external stylesheet.

### 4. Request timestamps

Confirmed. `TopicRequestRead.created_at` is already available and used for sorting, but no timestamp column is rendered in either the teacher history or the student **My requests** view.

Recommended fix: add a localized **Requested** column using `formatSchoolDateTime(request.created_at, locale)` after the Request column. Do not use `updated_at` as a decision time; the API does not currently expose a reliable decision timestamp.

### 5. Published label in My requests

Confirmed. Teacher request groups render the topic status badge. In the inbox it reads **Published**; in topic history it reads **Assigned**. Neither adds information in context.

Recommended fix: remove the topic status badge from request group heads. Replace **Requests: N** with the shared count chip. Filter the inbox explicitly to `PENDING` and `OPEN` so it matches the rail badge and the page's pending-decision count.

### 6. Neutral button hover feedback

Confirmed. The secondary-button hover background uses `--surface-2` (#f8f4ea), while a hovered table row uses `--row-hover` (#f8f2e5). The two colours are almost identical, so the button appears to have no hover feedback while the pointer is over a row.

Recommended fix: introduce a distinct neutral-control hover token, for example a slightly darker paper tone or a low-contrast accent tint, and keep the border change. Verify the difference at 390×844 and 1440×900, then update the style guide if the token is new.

### Implementation order

1. Items 1, 4 and 5 together: one request-route, column and group-header change.
2. Item 2: shared count chip.
3. Items 3 and 6: link and control CSS with visual checks.
4. Update the affected tests and the style guide. The existing tests currently assert the old **Show the whole inbox** link, the **Requests: 1** text and the `/requests?topic=` route.

No backend change is required for items 1–6 beyond optionally using the existing `topic_id` filter for request history.

### Resolution

Implemented on 11 Nov 2026.

| # | Commit | Result |
| --- | --- | --- |
| 1 | `586ea4a`, `b242823` | Request history moved under My topics, with its own title, back link, topic-scoped query and legacy redirect. |
| 2 | `c92a2fb` | Shared neutral `CountChip` used for My theses group counts and Home. |
| 3 | `e57a43b` | Offer titles now use the standard bold-ink link treatment with a 1 px underline that thickens on hover. |
| 4 | `32ee250` | Teacher and student request tables show the localized **Requested** timestamp. |
| 5 | `eda322c` | Redundant topic status removed from request group heads; counts use `CountChip`; the inbox shows only pending requests for published topics. |
| 6 | `5d43c72` | Neutral row actions use a distinct control hover wash and border. |

Verification: `make check` passes with 219 frontend tests across 42 files and 139 backend tests; `make visual` passes 14/14 checks at 390×844 and 1440×900.

</div>
