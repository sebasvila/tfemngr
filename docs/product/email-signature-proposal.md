# Email signature proposal

<div class="revision-legend">

<mark class="revision">New document.</mark> This proposal adds an institutional signature at the end of workflow emails, editable by an administrator. It is a discussion document: no code has been written for it.

</div>

**Status:** <mark class="revision">Proposal for review · not scheduled</mark>
**Scope:** Transactional email signature, its storage, its settings screen and the templates it reaches
**Related:** `backend/modules/notifications/templates.py`, `backend/modules/notifications/dispatcher.py`, `backend/platform/mail.py`, `backend/modules/admin/`

## 1. Question

Every workflow email currently ends with whatever sentence its template happens to
have. There is no institutional sign-off, no contact line and no consistency
between the twenty-odd templates. Should the application carry a signature that
an administrator can edit, and where should it appear?

## 2. Current behaviour

- Each template in `backend/modules/notifications/templates.py` holds a subject
  and a plain-text body per locale. The body is the whole message.
- `render_template` formats `{app_name}`, `{sent_at}`, `{recipient}` and the
  event variables. It appends nothing.
- `EmailMessage` has an unused `html_body` field; every message is plain text.
- The `From` display name is hard-coded as `OficinaTFE` in
  `backend/platform/mail.py`.
- Rendering happens in the worker at send time, not when the event is queued.

## 3. Decisions already taken

1. **One field, named Signature.** It covers who sends the message and the
   institutional line. It is not split into signature and footer.
2. **No versioning and no history.** Saving records one audit event; there are no
   stored versions and no restore.
3. **Short.** A hard limit of **200 characters**, shown in the form and enforced
   by the API.
4. **One field per language.** Catalan and English are edited side by side on the
   same settings panel.
5. **Excluded from risky mail.** Password reset, account activation and any other
   security message never carry the signature.
6. **Applied at send time**, so an edit also reaches events already queued.
7. **Default when empty.** A cleared field restores the institutional default
   rather than removing the sign-off.

## 4. Storage

The existing `FoundationSetting` key/value store already holds
`topic.inactivity_terms` with version checks, defaults and audit. The signature
uses the same mechanism, with one key per language:

| Key | Value |
| --- | --- |
| `email.signature.ca` | the Catalan signature, plain text |
| `email.signature.en` | the English signature, plain text |

Missing or empty values fall back to the institutional default. No migration is
needed: the table is generic.

<mark class="revision">The default is the current closing line of the operational
test template, so no new copy is introduced:</mark>

| Language | Default signature | Length |
| --- | --- | --- |
| ca | Aquest correu forma part de la configuració inicial del sistema. | 64 |
| en | This message is part of the initial system verification. | 56 |

<mark class="revision">Both fit well inside the 200-character limit. When this setting
is empty the same line is sent, exactly as today.</mark>

## 5. Rendering

For every workflow template except the excluded security ones, the rendered body
gains, after a blank line:

```
--
<signature>
```

The `--` line is the conventional plain-text signature delimiter and marks where
the message stops and the sign-off begins. The template bodies are not modified.

The `From` display name follows the same institutional name, so the header and
the signature agree. `platform/mail.py` receives the name from its caller instead
of hard-coding `OficinaTFE`.

## 6. Validation

- Plain text only; markup is sent literally and is rejected in the form.
- Line breaks normalised, surrounding whitespace trimmed.
- **200 characters** after normalisation; the form shows the remaining count and
  the API returns a field error beyond it.
- Empty means “use the default”.

## 7. Settings screen

Below the existing topic-inactivity setting on `/admin/settings`:

- one field per language, each with a live character count;
- a preview rendering the current signature exactly as a recipient sees it;
- a test-send button that uses the operational test template, so the
  administrator can confirm the footer in their own inbox.

## 8. Permissions

Unchanged from the existing settings: read for clerk admins, write for the
superuser (`FOUNDATION_SETTINGS_READ` / `FOUNDATION_SETTINGS_WRITE`).

## 9. Consequences

- **Queued events change too.** An email enqueued before the edit is sent with
  the new signature. That is the intended behaviour and should be stated in the
  form.
- **Untrusted content in trusted mail.** A signature is weaker than a body
  override, but it is still administrator content inside institutional messages.
  Excluding the security flows removes the risky case.
- **Deliverability.** At 200 characters the sign-off stays a few lines and does
  not turn every message into a letter.

## 10. Out of scope

- HTML signatures and images.
- Per-template signatures.
- Signature history and restore.
- Different signatures per sender or per degree.
- Localised signatures beyond Catalan and English.

## 11. Resolved points

<mark class="revision">1. **Default text:** the current closing line of the test
template, per language, as listed in section 4. That sentence leaves the test
template body and becomes the default signature, so the rendered test message
ends with the same words as today, now delivered by the signature.</mark>

<mark class="revision">2. **Test message:** keeps the signature. It is how the
administrator checks the result.</mark>
