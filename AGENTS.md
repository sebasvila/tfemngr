# Project instructions

## Working notes

- `docs/notes/` holds the developer's working notes. Commit changes there
  whenever they are modified.
- Do not read, quote, summarize, or use those notes as context for any project
  task, reasoning, or decision unless the owner explicitly asks for a specific
  file.
- The `docs/notes/README.md` file is the exception; it defines the rule.
- These notes are not project records and do not override this file, the
  delivery documents, or the architecture.

## Document revision marking policy

When changing a document under `docs/` — especially `docs/architecture.md` —
mark only the material that changed since the immediately previous revision.
Do not accumulate inline revision marks across revisions. The document head
keeps the complete revision history in a table, so the latest delta and the
full changelist are visible in the same document.

- **Only the newest revision is marked in the body.** At the start of each
  revision, remove the previous revision's `<mark class="revision">` and
  `<div class="revision">` wrappers before applying new ones. Highlights show
  the delta from the last version, not the full history.
- **Full revision history table.** Keep a table near the top with one row per
  revision: revision number or date, a summary of that revision's complete
  change set, and optionally the commit or tag. Never remove earlier rows. The
  latest row describes the changes highlighted in the body; earlier rows are
  unhighlighted history. New documents start with a “New document” row.
- **Legend:** keep one short legend adjacent to the table explaining that only
  the latest revision is highlighted and that the table is the complete
  history. Do not add separate revision legends.
- **Inline changes:** wrap the new text in
  `<mark class="revision">...</mark>`.
- **Block changes:** wrap a replaced paragraph, list, or diagram in
  `<div class="revision">...</div>`.
- **Source of truth:** keep the marks in the Markdown source. Generated HTML
  inherits them through the shared template.
- **New documents:** start with a “New document” row in the revision table.
  There is no previous revision to compare against, so inline marks are not
  required for every paragraph. On a later revision, add a row and highlight
  only the new delta.
- **Existing accumulated marks:** clean them up when the document is next
  revised; do not add new marks on top of them. Reconstruct the revision table
  from the available record when the document is brought into this format.
- **Plain Markdown:** for documents without the generated HTML template, use
  the same markup; renderers that support HTML show the default `<mark>`
  highlight.
- **Manuals:** do not highlight changes in manuals under `docs/manuals/`. Keep
  the complete version history table near the top, but leave the body
  unhighlighted; remove any existing revision wrappers when revising a manual.
- **PDF:** the PDF is generated from the marked HTML. Rebuild it only when
  requested; if it is rebuilt, it carries the same marks.

## Release versioning

- Follow `docs/guides/release-versioning.md` for every phase baseline, release candidate, and post-acceptance fix.
- Use annotated SemVer tags in the form `v<major>.<minor>.<patch>[-rc.N]`; while pre-1.0, the minor version identifies the delivery phase.
- Tag from `main` only after the phase acceptance evidence and verification gates are green.
- Never move or delete a published tag; use a new patch tag for corrections.
- Update `docs/delivery/releases.md` whenever a tag is created or reserved.

## Frontend style

- Follow `docs/guides/frontend-style-guide.md` for all frontend visual and interaction work.
- Use `docs/design/frontend-style-reference.html` as the visual reference; it is not a production page specification.
- Page-specific information architecture and content can be discussed separately, but do not introduce one-off palettes, navigation patterns, or component styles without updating the guide.
- Error copy must describe the user's intent and next action. Do not render API `detail`, data-model wording, internal identifiers, or raw field messages as the primary UI message. Use `ProblemAlert` with localized action-specific copy; keep diagnostics secondary and opt-in as defined in the style guide.

## Working with generated architecture files

1. Edit `docs/architecture.md`.
2. Mark changed material per the policy above.
3. Rebuild the HTML with `make architecture-html`, or both deliverables with
   `make architecture ARCHITECTURE_FORMAT=both`.
4. Generated files live in `build/architecture.html` and
   `build/architecture.pdf`; they are build artifacts and are not committed.
5. Do not rebuild the PDF unless the user asks for it.
6. Never edit `build/architecture.html` or `build/architecture.pdf` by hand;
   they are generated.

## CI and verification policy

- Follow `docs/guides/ci-policy.md`.
- Keep the fast lane quick and required: backend/frontend lint, types, tests, OpenAPI/client drift, and builds.
- Treat the container/Compose smoke lane as the asynchronous integration lane. Do not rebuild images inside it; reuse cached CI images with `--no-build`.
- API and worker share one runtime image. Keep the worker as a command override, not a separate image build.
- Documentation-only changes skip code jobs but not the secret scan.
- Do not wait interactively for the integration lane after every push; act on notifications. Do not merge or deploy with a red `main`.

## Workflow notifications

- Follow `docs/guides/notification-policy.md`.
- Never email the person who performed a workflow action; confirm it in the UI instead.
- Notify the other affected person or the role queue that has a pending action.
- Consolidate multiple messages to one recipient per state change.
- Security/account emails are the explicit exception and always reach the account owner.

## Academic terminology

- Follow `docs/guides/terminology.md`.
- Use **Registrar's Office / Secretaria acadèmica** for the office and **Academic Administration / Gestió acadèmica** for the wider administrative domain.
- Use **Academic Record / Expedient acadèmic** for records and **Academic Information System / Sistema d'Informació Acadèmica** for the supporting applications.
- Do not use “registrar” or “registry” alone as the user-facing name of the office.
- Keep `registrar` as an internal technical identifier.
