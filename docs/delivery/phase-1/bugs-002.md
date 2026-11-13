# bugs-002 — Human-testing bugs and improvements

- **Phase:** 1
- **Type:** Bug report
- **Status:** Implemented
- **Opened:** 2026-11-11
- **Applied:** 2026-11-11
- **Verification:** `make check`; `make visual`

<mark class="revision">Revision note:</mark> Highlighted material is the assessment and resolution added on 11 Nov 2026. The original report below is unchanged.

## List of bugs

1. Student profile; topic assigned and pending of accept.
   'My thesis'
   - Buttons 'Accept agreement' and 'Reject thesis' have distinct
     heights.
	 
2. Teacher profile; topic assigned and pending of inscription.
   'My topics' > 'Assigned' > 'Requests' button
   - 'Back to assigned offers' is a text link. In the thesis view
     ('Assigned' > 'Open thesis') it is a button, on top right. Prefer
     the button.
	 
3. Teacher profile; topic assigned an thesis created.
   'My topics'
   - The tabs have a count of elements written in text but must follow
     the standard of using a count chip instead.

<div class="revision">

## Assessment (11 Nov 2026)

All three items are confirmed frontend consistency issues. None requires a backend or data change.

| # | Result | Effort |
| --- | --- | --- |
| 1 | Confirmed | S |
| 2 | Confirmed | S |
| 3 | Confirmed | S |

Effort: **S** small.

### 1. Accept and reject button heights

Confirmed. The My thesis workspace renders **Accept agreement** with `.button` (40 px minimum height) and **Reject thesis** with `.button .button-danger .button-small` (32 px minimum height). The desktop thesis view already renders both at the normal size.

Fix: remove `button-small` from the reject action so both use the standard control height, and add a regression assertion that they share the same size.

### 2. Back to assigned offers as a button

Confirmed. The request-history page renders the back action as a muted text link below the panel note. The thesis view renders the equivalent action as a top-right `button button-small button-secondary`.

Fix: move the history back action into the panel heading actions and use the same secondary-button treatment and position as the thesis view. Keep the `/topics?tab=assigned` destination.

### 3. Tab counts as count chips

Confirmed. The My topics tabs still render the count as parenthesized text through `tfe.topic.offersCount` and `tfe.topic.assignedCount`. The shared `CountChip` is already used on Home, My theses and request groups, so the tabs are the remaining text-count variant.

Fix: replace the parenthesized spans with `CountChip`, remove the unused translation keys, update the tab test, and revise the style-guide rule that currently prescribes parentheses.

### Implementation order

The three fixes are independent and can be committed separately: action heights, history back button, then tab count chips.

### Resolution

Implemented on 11 Nov 2026.

| # | Commit | Result |
| --- | --- | --- |
| 1 | `c8aa503` | Accept agreement and Reject thesis now use the same standard control height. |
| 2 | `a02bcd7` | Back to assigned offers is a top-right secondary button matching the thesis view. |
| 3 | `378ad6b` | My topics tabs use the shared `CountChip` instead of parenthesized text. |

Verification: `make check` passes with 220 frontend tests across 42 files and 139 backend tests; `make visual` passes 14/14 checks at 390×844 and 1440×900.

</div>
