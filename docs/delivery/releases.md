<div class="revision-legend">

<mark class="revision">New document.</mark> This is the authoritative release record for numeric git tags. There is no previous revision to compare against.

</div>

# Release record

**Policy:** [Release versioning and git tags](../guides/release-versioning.md)<br />
**Status:** Active

## 1. Tagged releases

| Tag | Phase | Outcome | Tagged | Commit | Schema head | Acceptance record |
|---|---|---|---|---|---|---|
| `v0.2.0` | 1 | Topics and theses | 2026-11-14 | `9f0be27` | `0020_topic_request_closed_reason` | [Phase 1 acceptance](phase-1/acceptance.md) |

## 2. Historical baselines

| Version | Phase | Outcome | Tag | Commit | Schema head | Acceptance record |
|---|---|---|---|---|---|---|
| `v0.1.0` | 0 | Foundations | Not created; historical reference only | `1507802` | `0006_outbox_request_id` | [Phase 0 acceptance](phase-0/acceptance.md) |

## 3. Reserved tags

| Tag | Phase | Intended use |
|---|---|---|
| `v0.2.1` | 1 | Post-acceptance Phase 1 fix |
| `v0.3.0-rc.1` | 2 | Phase 2 release candidate |
| `v0.3.0` | 2 | Enrolment, committees, and scheduling accepted |
| `v0.3.1` | 2 | Post-acceptance Phase 2 fix |
| `v0.4.0` | 3 | Submission accepted |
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
