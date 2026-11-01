<div class="revision-legend">

<mark class="revision">New document.</mark> This runbook records the host-only break-glass procedure for the single-superuser MFA-loss incident. It has no previous revision.

</div>

# Single-superuser MFA break-glass recovery

**Status:** Current
**Date:** 2026-11-01
**Audience:** A designated host operator acting under incident approval.
**Command:** `python -m backend.cli.mfa_recovery` inside the API container.
**Scope:** A sole active superuser who has lost the authenticator device and cannot use the normal superuser-only MFA reset.

## 1. Use this runbook only when all of these are true

- The target is the **only active superuser**.
- No other superuser can sign in and reset MFA through the administration UI.
- The incident is confirmed and has a ticket or incident reference.
- A second authorized person has approved the break-glass action.
- The operator has controlled host/container access.
- The current database backup is verified.

Do **not** use this command:

- when another active superuser can perform the normal reset;
- to resolve a password problem;
- to change roles, profiles, account status, or the MFA requirement;
- as a general-purpose MFA reset for ordinary accounts;
- as an HTTP endpoint, automation hook, or recurring maintenance script.

The command deliberately refuses to run for a non-superuser or when another active superuser exists.

## 2. What the command does

The command:

- locates one account by corporate login ID;
- verifies that the account is an active superuser and is the only active superuser;
- verifies that MFA is enrolled or a pending TOTP secret exists;
- clears `mfa_enabled`, `mfa_secret_encrypted`, and `mfa_confirmed_at`;
- clears failed-login and lockout state;
- revokes every active session for that account;
- writes an audit event with the supplied incident reason;
- leaves the password, profiles, roles, account status, and `mfa_required` flag unchanged.

The next successful password sign-in therefore enters the normal `/mfa/setup` flow and requires a new authenticator.

The command does **not**:

- print, export, or decrypt the TOTP secret;
- reset the password;
- promote or demote roles;
- re-enable a disabled account;
- disable MFA permanently;
- change `TFEM_SECRET_KEY`;
- create a second superuser.

## 3. Threat model and controls

This is a break-glass capability, not a new authentication boundary. Anyone who can execute commands inside the API container already has effective access to the SQLite database and `TFEM_SECRET_KEY`. The command is safer than ad-hoc SQL because it keeps state consistent and records intent, but it still carries residual risk.

| Risk | Why it matters | Required control |
|---|---|---|
| Host/operator privilege | Docker or container access is effectively root-equivalent; the operator can already inspect or alter the database. | Restrict container access to designated break-glass operators; use individual host accounts, not shared root. |
| MFA bypass | An operator who also knows the account password can use the reset to sign in without the lost second factor. | Two-person approval, incident ticket, controlled window, and post-incident review. |
| Wrong target | A typo could disrupt the wrong administrator. | Run the dry run, compare the displayed account, and repeat the exact login ID in `--confirm-login-id`. |
| Insider abuse or convenience use | A routine command can become a normal way to skip MFA. | The command refuses when another active superuser exists. Use the administration UI in every other case. |
| Audit tampering | The application audit table is append-only through the app, but a host operator can alter the database file. | Preserve host/Docker logs, ticket evidence, and a verified backup; review the audit event immediately after the action. |
| Secret leakage | The command output and shell history may be retained. | Never put passwords, TOTP codes, TOTP secrets, or private keys in `--reason`; use only a ticket/incident reference. The command never prints the secret. |
| Service interruption | All target sessions are revoked and the target must re-enrol MFA. | Perform during a planned incident window and confirm the target can sign in with its password before execution. |
| Residual risk | A host operator can bypass application controls by other means. | Treat this as a trusted-operator procedure, not as a defense against a malicious host administrator. |

## 4. Preconditions checklist

- [ ] Incident/ticket reference is recorded.
- [ ] Two authorized people have approved the action.
- [ ] The target login ID is confirmed.
- [ ] The target is the only active superuser.
- [ ] The target can sign in with its current password.
- [ ] The target is not disabled.
- [ ] A verified backup exists.
- [ ] The operator is using the production deployment, not a local development database.
- [ ] The operator has read the command output and will preserve the audit event ID.

Create and verify a backup before changing state:

```bash
make backup
# Record the backup path printed by the command.
make backup-verify BACKUP=/backups/tfemngr-backup-...
```

Adjust the backup path to the path printed by your deployment.

## 5. Procedure

Run commands from the deployment directory containing `deploy/compose.yaml`.

### 5.1 Dry run

```bash
docker compose -f deploy/compose.yaml exec -T api \
  python -m backend.cli.mfa_recovery \
  --login-id admin \
  --reason "INC-2026-014: sole superuser lost authenticator" \
  --dry-run
```

The dry run prints:

- the normalized login ID;
- display name and user ID;
- account status;
- MFA enabled state;
- whether a pending MFA key exists;
- the MFA requirement;
- the active session count.

It makes no database change and writes no audit event. Stop if the account is not the expected person.

### 5.2 Execute

Only after the dry run matches the approved target:

```bash
docker compose -f deploy/compose.yaml exec -T api \
  python -m backend.cli.mfa_recovery \
  --login-id admin \
  --reason "INC-2026-014: sole superuser lost authenticator" \
  --confirm-login-id admin
```

The command requires `--confirm-login-id` to match `--login-id`. Without that confirmation it refuses to write.

Expected output includes:

- the same non-secret target summary;
- the number of revoked sessions;
- the audit event ID;
- confirmation that MFA remains required and the next sign-in must set it up.

### 5.3 Restore access

1. Sign in with the target password.
2. Follow the forced MFA setup flow at `/mfa/setup`.
3. Register a new authenticator and verify one code.
4. Confirm the account reaches its normal workspace.
5. Verify that the old authenticator no longer works.
6. Record the recovery in the incident ticket.

If the password is also unavailable, use the normal password-reset flow first. The break-glass command does not reset passwords.

## 6. Post-recovery checks

- [ ] The target can sign in with password plus the new authenticator.
- [ ] The target has its expected profiles and optional roles.
- [ ] No unrelated account was modified.
- [ ] The audit event exists with action `user.mfa_reset_break_glass`.
- [ ] The audit event has the incident reason, `actor_user_id = null`, and the expected target user ID.
- [ ] Host/Docker logs are retained in the incident record.
- [ ] The backup remains available until the incident is closed.
- [ ] The incident ticket records the approval, dry-run evidence, audit event ID, and outcome.

The audit view is not exposed through the current API UI. Authorized operators can inspect the append-only record through the existing deployment/database tooling, or verify it through the repository’s audit tooling.

## 7. Minimum-risk operating advice

1. **Maintain at least two active superusers** with separate authenticator devices and separate recovery contacts. This is the primary control; the break-glass command is the last resort.
2. Test superuser access regularly; do not discover a broken second administrator during an incident.
3. Keep a named, small group of break-glass operators. Do not grant Docker/container access to all administrators.
4. Require two-person approval and a ticket before execution.
5. Always run the dry run first and compare the full target summary.
6. Create and verify a backup before execution.
7. Use a planned maintenance window; all target sessions will be revoked.
8. Put only an incident/ticket reference in `--reason`. Never put credentials or TOTP material in command arguments, shell history, or tickets.
9. Keep the command off the network. Do not expose it through the API, a web page, or a general-purpose job runner.
10. Review audit and host logs after recovery, and document the incident.
11. If the device loss may be theft or compromise rather than simple loss, also reset the password, review recent access, and consider the full secret-rotation procedure.
12. If `TFEM_SECRET_KEY` may be compromised, follow the separate [secret rotation](runbook.md#7-secret-rotation) procedure; this MFA reset alone does not rotate the encryption key.

## 8. Failure and escalation

| Result | Meaning | Action |
|---|---|---|
| `Refusing to change state: pass --confirm-login-id...` | No execution confirmation was supplied. | Re-run the dry run, then repeat the login ID exactly. |
| `--confirm-login-id does not match --login-id` | Confirmation typo. | Stop and verify the target before retrying. |
| `not an active superuser` | The target is not an active superuser. | Use the normal administration UI for ordinary accounts. |
| `another active superuser exists` | The normal superuser reset is available. | Use the administration UI. If that account is also unavailable, escalate as a multi-superuser incident; do not delete or disable roles to force this command. |
| `no MFA enrolment to reset` | There is no enrolled or pending MFA state to clear. | Re-check the incident and the target account. |
| `the target account is not active` | The account is not in `ACTIVE` state. | Resolve account status through the normal lifecycle/administration process first. |
| Schema mismatch | The running database is not at the packaged schema head. | Stop; resolve deployment/schema readiness before any recovery. |
| Command fails before completion | The database transaction rolls back; no partial reset should commit. | Preserve the error, check readiness and schema, and escalate rather than editing the database manually. |

## 9. Related documents

- [Operations runbook](runbook.md)
- [Security baseline](../guides/security-baseline.md)
- [Authorization model](../guides/authorization-model.md)
- [Database conventions](../guides/database-conventions.md)
