<div class="revision-legend">

<mark class="revision">New document.</mark> This guide establishes the numeric release-versioning and git-tag policy. There is no previous revision to compare against.

</div>

# Release versioning and git tags

**Status:** Current working policy<br />
**Applies to:** phase baselines, release candidates, and post-acceptance fixes<br />
**Record:** [Release record](../delivery/releases.md)<br />
**Related:** [CI and verification policy](ci-policy.md), [Operations runbook](../operations/runbook.md)

## 1. Tag format

Use annotated tags in this form:

```text
v<major>.<minor>.<patch>[-rc.N]
```

While the product is pre-1.0:

- **Minor** identifies the delivery phase. Phase 0 is `v0.1.x`, Phase 1 is
  `v0.2.x`, Phase 2 is `v0.3.x`, and so on.
- **Patch** identifies a post-acceptance fix within the phase.
- **`-rc.N`** identifies a release candidate; `v0.3.0-rc.1` precedes
  `v0.3.0`.
- Do not use build-metadata suffixes such as `+phase1`; Git and container
  tooling handle them inconsistently.

After 1.0.0, use normal SemVer rules and record the phase in the tag annotation
and release record.

## 2. Phase mapping

| Phase | Tag series | Scope |
|---|---|---|
| 0 | `v0.1.x` | Foundations |
| 1 | `v0.2.x` | Topics and theses |
| 2 | `v0.3.x` | Enrolment, committees, and scheduling |
| 3 | `v0.4.x` | Submission |
| 4 | `v0.5.x` | Defence and results |
| 5 | `v0.6.x` | Public information, honors, and retention |
| 6 | `v0.7.x` | Evolution and scale |

The phase mapping follows the [architecture delivery roadmap](../architecture.md#16-delivery-roadmap).

## 3. Rules

1. **Tag from `main`.** The commit must be reachable from the main branch.
2. **Tag after verification.** `make check` and, for UI phases, `make visual`
   must be green. The phase acceptance record must exist or the tag must state
   why acceptance is pending.
3. **Use annotated tags only.** `git tag -a`, never a lightweight tag. The tag
   message is the release note.
4. **Tags are immutable.** Never move or delete a published tag. Fix a bad
   release with a new patch tag.
5. **Push tags explicitly.** Use `git push origin v0.2.0`; do not rely on
   `git push --tags` from a busy working tree.
6. **Keep the release record current.** Add or update the row in
   [releases.md](../delivery/releases.md) in the same change that prepares the
   tag.
7. **Align artifact metadata.** For a release build, set `APP_VERSION` and
   `TFEM_IMAGE_TAG` from the git tag. The authoritative release identity is the
   git tag, not the date-based local image tag.
8. **Do not retag a phase.** A phase baseline gets one accepted tag. Later fixes
   use patch tags.

## 4. Tag annotation

Every annotated tag must contain:

- the phase and outcome;
- the schema head at the tagged commit;
- the acceptance record path;
- the verification commands and counts;
- the release image tag;
- any migration or rollback note.

Template:

```text
Phase 2 — Enrolment, committees, and scheduling

Schema: 0022_<migration_name>
Acceptance: docs/delivery/phase-2/acceptance.md
Verification: make check (<counts>); make visual (<counts>)
Image: tfemngr-api:v0.3.0
Versioning: established numeric release policy; see docs/guides/release-versioning.md
```

## 5. Current baseline

The Phase 1 baseline is tagged `v0.2.0` on commit `9f0be27`. The tag was
created after Phase 1 was recorded as finished, so the repository metadata at
that commit still reports `APP_VERSION=0.1.0`. Treat the git tag as the release
identity for `v0.2.0`, and set `APP_VERSION=0.2.0` and `TFEM_IMAGE_TAG=v0.2.0`
when building release artifacts from it. Repository defaults should be aligned
in the next release-preparation commit.

## 6. Release record

Use the [release record](../delivery/releases.md) as the authoritative list of
tagged and reserved versions. Do not maintain a second table in this guide.
