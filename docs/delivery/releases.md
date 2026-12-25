<div class="revision-legend">

**Revision history.** Only the latest revision is highlighted in the body; the table below is the complete record.

</div>

| # | Date | Change set | Commit |
|---|---|---|---|
| 5 | 2026-12-25 | Recorded the accepted Phase 3 release tag `v0.4.0` at schema head `0047_defence_calendar_agenda` on closure commit `956e592` and removed its reservation entry. | `956e592` |
| 4 | 2026-12-20 | Corrected the release record after premature publication: removed the `v0.4.0` tag from origin and restored it to reserved because Phase 3 owner acceptance remains pending. | — |
| 3 | 2026-12-20 | Recorded the annotated Phase 3 release tag `v0.4.0` at schema head `0043_dossier_access_deadlines_reminders` and removed its reservation entry. | `144d315` |
| 2 | 2026-12-17 | Recorded the annotated Phase 2 release tag `v0.3.0` at schema head `0039_topic_request_access` and removed its reservation entries. | `30702db` |
| 1 | 2026-11-14 | New document. Authoritative release record for numeric git tags. | — |

# Release record

**Policy:** [Release versioning and git tags](../guides/release-versioning.md)<br />
**Status:** Active

## 1. Tagged releases

| Tag | Phase | Outcome | Tagged | Commit | Schema head | Acceptance record |
|---|---|---|---|---|---|---|
| `v0.2.0` | 1 | Topics and theses | 2026-11-14 | `9f0be27` | `0020_topic_request_closed_reason` | [Phase 1 acceptance](phase-1/acceptance.md) |
| `v0.3.0` | 2 | Enrolment, committees, and scheduling | 2026-12-17 | `30702db` | `0039_topic_request_access` | [Phase 2 acceptance](phase-2/acceptance.md) |
| <mark class="revision">`v0.4.0`</mark> | <mark class="revision">3</mark> | <mark class="revision">Submission, approver review, and term-enrolment lifecycle</mark> | <mark class="revision">2026-12-25</mark> | <mark class="revision">`956e592`</mark> | <mark class="revision">`0047_defence_calendar_agenda`</mark> | <mark class="revision">[Phase 3 acceptance](phase-3/acceptance.md)</mark> |

## 2. Historical baselines

| Version | Phase | Outcome | Tag | Commit | Schema head | Acceptance record |
|---|---|---|---|---|---|---|
| `v0.1.0` | 0 | Foundations | Not created; historical reference only | `1507802` | `0006_outbox_request_id` | [Phase 0 acceptance](phase-0/acceptance.md) |

## 3. Reserved tags

| Tag | Phase | Intended use |
|---|---|---|
| `v0.2.1` | 1 | Post-acceptance Phase 1 fix |
| `v0.3.1` | 2 | Post-acceptance Phase 2 fix |
| `v0.5.0` | 4 | Defence and results accepted |
| `v0.6.0` | 5 | Public information, honors, and retention accepted |
| `v0.7.0` | 6 | Evolution and scale accepted |

Reserved tags are planning aids. They do not exist until the tag is created and
pushed.

## 4. Notes

- `v0.2.0` is retroactive on the last Phase 1 code and fix commit. The
  repository metadata at that commit still reports `APP_VERSION=0.1.0`; the git
  tag is the release identity. Set `APP_VERSION=0.2.0` and
  `TFEM_IMAGE_TAG=v0.2.0` for release builds from this tag.
- `v0.1.0` was never created. The Phase 0 commit is recorded for traceability
  only; do not create the tag retroactively without an explicit decision.
- `v0.3.0` is the accepted Phase 2 baseline. The tag annotation records the
  schema head `0039_topic_request_access`, the Phase 2 acceptance record,
  verification counts, and the `tfemngr-api:v0.3.0` release image tag.
<mark class="revision">- `v0.4.0` was previously created and pushed on 2026-12-20 before Phase 3
  owner acceptance was recorded and was removed from origin. The accepted
  Phase 3 release was recorded and tagged on 2026-12-25 after Project owner
  acceptance and final verification on code commit `97b2981` at schema head
  `0047_defence_calendar_agenda`. The tag annotation records the schema head,
  Phase 3 acceptance record, verification counts, and the
  `tfemngr-api:v0.4.0` release image tag.</mark>
