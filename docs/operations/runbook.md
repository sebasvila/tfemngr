<div class="revision-legend">

**Revision history.** Only the latest revision is highlighted in the body; the table below is the complete record.

</div>

| # | Date | Change set |
|---|---|---|
| 6 | 2026-12-20 | Linked the Phase 3 handoff and acceptance records and clarified that submission files now use the verified file volume. |
| 5 | 2026-12-17 | Updated the Phase 3 handoff reference and clarified that the reserved file volume is used by the Phase 3 manuscript workflow; removed the previous revision wrapper. |
| 4 | 2026-11-26 | Added order-of-magnitude host capacity guidance for the 320-thesis, six-year retention case. |
| 3 | 2026-11-25 | Added the Registrar CSV imports section. |
| 2 | 2026-11-01 | Added the single-superuser MFA break-glass incident procedure. |
| 1 | 2026-10-26 | New document introduced with WP7. |

# TFEMngr operations runbook

**Scope:** Phase 0 container delivery, monitoring, backup, restore, updates, rollback, and secret rotation.  
**Audience:** A second operator who did not build the system.

Related records: [Phase 0 acceptance](../delivery/phase-0/acceptance.md), [reviewer demo script](demo-script.md), [Phase 1 handoff](../delivery/phase-1/handoff.md), [Phase 2 handoff](../delivery/phase-2/handoff.md) with [acceptance](../delivery/phase-2/acceptance.md), and <mark class="revision">[Phase 3 handoff](../delivery/phase-3/handoff.md) with [acceptance](../delivery/phase-3/acceptance.md)</mark>.

## 1. Delivery shape

The host needs only Docker Engine and the Compose plugin. Python, Node, Nginx, Mailpit, SQLite tooling, and OpenSSL run inside the delivered images.

| Service | Role | Host exposure | Network |
|---|---|---|---|
| `migrate` | One-off Alembic migration and synthetic seed | none | `backend` |
| `api` | FastAPI application | none; reached through `web` | `backend` |
| `worker` | Outbox and email worker | none | `backend` |
| `backup` | Scheduled verified backup sidecar | none | `backend` |
| `tls-init` | Generates a development certificate if none exists | none | none |
| `web` | SPA, TLS edge, API/health proxy, security headers | `8080` HTTP, `8443` HTTPS | `edge`, `backend` |
| `mailpit` | Development SMTP sink and inbox | `8025`, `1025` | `edge`, `backend`, profile `dev` only |

Named volumes:

- `tfemngr_app-data`: SQLite database and its WAL files.
- `tfemngr_file-data`: <mark class="revision">content-addressed submission file volume used by Phase 3 uploads; backups include every stored object and verify its SHA-256 on creation and restore.</mark>
- `tfemngr_backup-data`: verified backup directories.
- `tfemngr_tls-certs`: TLS certificate and key.
- `tfemngr_runtime-data`: worker and backup heartbeats read by metrics.

The `backend` network is internal. The API is not published directly. `mailpit` is only started with the `dev` profile.

### 1.1 Host sizing hint (order of magnitude)

This is a planning hint, not a benchmark or a vendor sizing. It uses the accepted
reference volumes: at most **320 theses per academic year**, about **224 in the
peak call**, about **60 teachers**, about **320 students per year**, and **six
academic years retained before expunge** (about 1,920 theses). The architecture's
40 GB manuscript and 60 GB auxiliary-file figures are treated as the live file
budget; the six-year variant below covers the case where those figures are annual
budgets. The minimum column is a floor, not a target; use the recommended column
unless measured data shows otherwise.

**CPU and memory**

| Resource | Minimum | Recommended | Basis |
|---|---|---|---|
| CPU | 2 vCPU | 4 vCPU | One API, one worker, web, and backup. The scheduling solver runs with one worker; the 224-target peak run measured about three minutes end to end. Headroom is for last-minute uploads and backups. |
| RAM | 4 GB | 8 GB | The peak scheduling benchmark reached about 0.9–1.0 GiB RSS. OR-Tools, the API, containers, and filesystem cache need headroom. |
| Storage type | SSD/NVMe | SSD/NVMe | SQLite latency and upload/backup throughput. Backup storage may be slower if the backup window allows it. |

**Disk, assuming 40 GB + 60 GB is the total live file budget**

| Volume | Minimum | Recommended | Basis |
|---|---|---|---|
| `tfemngr_app-data` | 5 GB | 10 GB | About 1,920 theses over six years, plus topics, requests, attempts, committees, audit, indexes, and WAL. Measure the real database after the first year. |
| `tfemngr_file-data` | 100 GB | 130–150 GB | 40 GB manuscripts + 60 GB auxiliary, plus previous versions, public copies, confidentiality evidence, and 20–30% growth. |
| `tfemngr_backup-data` | 800 GB | 1 TB | The default backup sidecar keeps **seven full copies** of the database and file volume. Seven copies of 100–130 GB plus the database dominate the disk estimate. |
| Host total | 1 TB | 1.5 TB | Live volumes, backups, OS, images, logs, and about 20% free-space headroom. |

If the 40 GB and 60 GB figures are **annual** budgets, six years of files are
about 600 GB before versions and public copies, or roughly 720–780 GB with the
same 20–30% overhead. Seven full local copies of that file volume are about
5 TB, so the host would need roughly 6–8 TB unless backups are moved off-host or
the local backup retention is reduced.

The default seven full local backups are the largest storage consumer at
realistic file volumes. Plan backup capacity explicitly; if seven full local
copies are not affordable, change the backup strategy or lower
`TFEM_BACKUP_RETENTION`, and move copies off-host rather than deleting the only
verified copy. Schedule full backups outside the upload peak and monitor
`tfemngr_disk_free_bytes`; keep the existing 20% free-space warning as the
operating threshold.

Six-year retention is an input to this estimate, not an automatic guarantee:
set the retention policy to six academic years, produce and verify the archive
extract before any expunge, and include archive exports in the storage budget.
If PostgreSQL replaces SQLite, add roughly 2–4 GB RAM and separate database
storage; the CPU guidance is unchanged. Revisit these numbers after the first
full academic year with measured database, file, and backup sizes.


## 2. Start and stop

Development, including Mailpit:

```bash
make up
docker compose -f deploy/compose.yaml --profile dev ps
```

Use `make dev-accounts` to list the local account inventory, including known synthetic development passwords. Custom passwords appear as `(set; unknown)`; password hashes are never printed. It is development/test-only. Accounts without a password use the first-login/forgot-password flow.

Open <http://localhost:8080> or the self-signed development TLS endpoint at <https://localhost:8443>. Mailpit is at <http://localhost:8025>.

On a fresh volume, create the first superuser with a corporate login ID and name/surname:

```bash
make bootstrap EMAIL=admin@example.com NAME="System Administrator"
# or, inside Compose:
docker compose -f deploy/compose.yaml exec -T -e TFEM_BOOTSTRAP_PASSWORD='...' api \
  python -m backend.cli.bootstrap --login-id admin --email admin@example.com \
  --first-name System --last-name Administrator
```

The operator is prompted for a password when `TFEM_BOOTSTRAP_PASSWORD` is unset. Sign in with the corporate user ID (`admin`), not the email address. The bootstrap command refuses to run after a superuser exists.

Production-shaped startup without Mailpit:

```bash
export TFEM_IMAGE_TAG=2026-10-26
export TFEM_ENVIRONMENT=production
export TFEM_SECRET_KEY='replace-with-at-least-32-characters'
export TFEM_WEB_ORIGINS='https://thesis.example.edu'
export TFEM_COOKIE_SECURE=true
export TFEM_EMAIL_TRANSPORT=google
export TFEM_SMTP_HOST=smtp.gmail.com
export TFEM_SMTP_PORT=587
export TFEM_SMTP_SECURITY=starttls
export TFEM_SMTP_USERNAME='thesis-notifications@example.edu'
export TFEM_SMTP_PASSWORD='read-from-a-secret-store'
docker compose -f deploy/compose.yaml up -d
```

The base Compose file defaults to Mailpit for local use. Staging and production must set the Google transport variables above; the application refuses `TFEM_EMAIL_TRANSPORT=mailpit` outside development/tests.

Stop:

```bash
docker compose -f deploy/compose.yaml --profile dev down
```

Do not add `-v` unless you intend to delete the database, files, backups, and TLS material.

Development-only reset helpers are available. They refuse unless `TFEM_ENVIRONMENT` is `development` or `test`:

```bash
TFEM_ENVIRONMENT=development make dev-reset       # all dev volumes, including backups and TLS
TFEM_ENVIRONMENT=development make dev-reset-data  # database/files/runtime only
TFEM_ENVIRONMENT=development DRY_RUN=1 make dev-reset
```

These targets remove only this Compose project’s named volumes; they do not run `docker system prune`. After a reset, run `make up` and bootstrap the superuser again. See [development data reset](../../tools/dev/README.md).

## 3. TLS and security headers

`tls-init` creates a self-signed certificate with SAN `localhost`/`127.0.0.1` in the `tfemngr_tls-certs` volume when the volume is empty. `web` serves both HTTP `8080` and HTTPS `8443`, adds HSTS, CSP, frame, MIME-sniffing, referrer, and permissions headers, and disables server tokens.

For production, mount the school certificate and key into `/certs` and let `tls-init` leave them unchanged. A Compose override can bind-mount them:

```yaml
services:
  web:
    volumes:
      - ./certs/tls.crt:/certs/tls.crt:ro
      - ./certs/tls.key:/certs/tls.key:ro
  tls-init:
    volumes:
      - ./certs/tls.crt:/certs/tls.crt:ro
      - ./certs/tls.key:/certs/tls.key:ro
```

After replacing a certificate:

```bash
docker compose -f deploy/compose.yaml restart tls-init web
curl -fsS https://thesis.example.edu/health/ready
```

The private key must be readable only by UID/GID `101` inside the web container. Keep certificate private keys out of the repository.

## 4. Health, logs, and metrics

Readiness checks the database and exact Alembic head:

```bash
curl -fsS http://localhost:8080/health/ready
curl -kfsS https://localhost:8443/health/ready
```

A stale schema or unreachable database returns `503 NOT_READY`; the API and worker also refuse to start outside the test harness when the schema is stale.

Metrics are intentionally available only on the internal API network. They are not proxied by `web`:

```bash
docker compose -f deploy/compose.yaml exec -T api \
  python -c "import urllib.request; print(urllib.request.urlopen('http://127.0.0.1:8000/metrics').read().decode())"
```

Key signals:

- `tfemngr_database_up` and `tfemngr_schema_current`.
- `tfemngr_outbox_events{status=...}` and `tfemngr_outbox_oldest_pending_age_seconds`.
- `tfemngr_disk_free_bytes` and `tfemngr_disk_total_bytes`.
- `tfemngr_worker_heartbeat_age_seconds` and `tfemngr_backup_heartbeat_age_seconds`.
- `tfemngr_http_requests_total` and `tfemngr_http_requests_in_progress`.

Logs are JSON lines. API access logs include `request_id`, `actor_user_id`, route, status, and duration. Outbox worker logs include `event_id` and the originating `request_id`, so an API request can be correlated with its email delivery attempt.

```bash
docker compose -f deploy/compose.yaml logs --since=30m api worker backup web
```

## 5. Backup and restore

The `backup` sidecar creates a verified backup immediately at startup and then every 24 hours. It retains seven copies by default. Each backup contains:

- `database.sqlite`: a consistent SQLite online-backup snapshot.
- `files/`: a copy of the reserved file volume.
- `manifest.json`: checksums, byte counts, schema revision, and creation time.

The database and file volume are captured in one backup operation. The backup volume is separate from the live data volumes.

Create and verify on demand:

```bash
make backup
make backup-verify BACKUP=/backups/tfemngr-backup-20261026T174658Z-49b1d433
```

Or directly:

```bash
docker compose -f deploy/compose.yaml exec -T backup \
  python -m backend.cli.backup create
docker compose -f deploy/compose.yaml exec -T backup \
  python -m backend.cli.backup verify /backups/tfemngr-backup-20261026T174658Z-49b1d433
```

### Restore into a clean environment

The restore command verifies the manifest and every checksum before writing. It refuses to overwrite an existing database or non-empty file directory unless `--force` is supplied.

```bash
BACKUP=/backups/tfemngr-backup-20261026T174658Z-49b1d433
docker volume create tfemngr_restore-data
docker volume create tfemngr_restore-files

docker run --rm \
  -v tfemngr_restore-data:/data \
  -v tfemngr_restore-files:/files \
  -v tfemngr_backup-data:/backups \
  tfemngr-api:2026-10-26 \
  python -m backend.cli.backup restore "$BACKUP" \
  --database-url sqlite:////data/tfemngr.db --files /files

docker run --rm \
  -v tfemngr_restore-data:/data \
  -v tfemngr_restore-files:/files \
  tfemngr-api:2026-10-26 \
  python -c "from backend.platform.db import Database; from backend.platform.schema import require_current_schema; d=Database('sqlite:////data/tfemngr.db'); print(require_current_schema(d).head_revision); d.dispose()"
```

To replace a failed production volume, stop `api`, `worker`, and `backup`, then run the same restore with `--force` against `tfemngr_app-data` and `tfemngr_file-data`, then restart the stack. Take a fresh backup first whenever the current volume is readable.

```bash
docker compose -f deploy/compose.yaml stop api worker backup
docker run --rm \
  -v tfemngr_app-data:/data \
  -v tfemngr_file-data:/files \
  -v tfemngr_backup-data:/backups \
  tfemngr-api:2026-10-26 \
  python -m backend.cli.backup restore "$BACKUP" \
  --database-url sqlite:////data/tfemngr.db --files /files --force
docker compose -f deploy/compose.yaml up -d
curl -fsS http://localhost:8080/health/ready
```

A restore drill is not complete until the restored database reports the expected schema revision and a known row/file checksum can be read.

## 6. Image updates and rollback

Images are tagged through `TFEM_IMAGE_TAG`; the default local tag is `local`. Build and start a versioned release:

```bash
export TFEM_IMAGE_TAG=2026-10-26
docker compose -f deploy/compose.yaml build
docker compose -f deploy/compose.yaml up -d
```

The `migrate` service runs before API and worker start. It fails the stack when Alembic cannot reach head.

Rollback:

1. Keep the previous image tag available locally or in the registry.
2. Stop the current stack.
3. Set `TFEM_IMAGE_TAG` to the previous tag.
4. Start the stack and verify `/health/ready` and a representative read.

```bash
export TFEM_IMAGE_TAG=2026-10-25
docker compose -f deploy/compose.yaml up -d
curl -fsS http://localhost:8080/health/ready
```

Alembic migrations are forward-only in production. If the new release changed the schema incompatibly, restore the pre-release backup and run the previous image tag; do not attempt an ad-hoc downgrade.

## 7. Secret rotation

### Single-superuser MFA loss

If the only active superuser loses the authenticator device and no other superuser can perform the normal administrative reset, use the dedicated [MFA break-glass recovery runbook](mfa-recovery-break-glass.md). The command is host-only, refuses when another active superuser exists, and records an audit event. Do not use raw database edits, bootstrap, or secret-key rotation as a substitute.

### SMTP / Google credentials

1. Create the new credential in the school secret store.
2. Update `TFEM_SMTP_PASSWORD` (and username if changed) for the API/worker environment.
3. Restart `api` and `worker`.
4. Queue a test email from the Outbox screen and confirm Mailpit or the Google mailbox receives it.
5. Revoke the old credential.

### `TFEM_SECRET_KEY`

This key derives the encryption key for TOTP secrets. Phase 0 does not implement a key-ring or online re-encryption, so rotation is a planned maintenance operation:

1. Back up the database and confirm the backup verifies.
2. Ensure at least two superuser accounts exist.
3. With the old key, reset MFA for every account that must keep access, using the Accounts and roles screen. Accounts that have no TOTP secret can enrol again after rotation.
4. Replace `TFEM_SECRET_KEY` with a new unique value of at least 32 characters.
5. Restart `api` and `worker`; confirm `/health/ready` and `/metrics`.
6. Sign in with a superuser, complete the new MFA enrolment, and reset MFA for any account that was missed.
7. Record the rotation and the re-enrolment list in the audit/operations log.

Rotating the key invalidates existing session cookies? Sessions are opaque and server-side, so they remain valid until revoked; the key is used for TOTP encryption, not session token storage. Revoke sessions through account security controls as part of the maintenance window.

## 8. Monitoring and failure response

| Signal | Action |
|---|---|
| Readiness `503` | Check `docker compose logs api migrate`; verify database volume and schema head. |
| Sole superuser cannot complete MFA | Confirm that no other active superuser exists, obtain incident approval, create a backup, then use the [MFA break-glass recovery runbook](mfa-recovery-break-glass.md). |
| Worker heartbeat stale | Check worker logs, SMTP configuration, and outbox backlog; restart worker if the process is wedged. |
| Backup heartbeat stale | Check backup logs and free space in `backup-data`; run `make backup` manually. |
| Outbox backlog or oldest age rising | Check worker health, SMTP credentials, Mailpit/Google reachability, and dead letters in `/admin/outbox`. |
| Disk free below 20% | Expand the host volume or prune verified backups; never delete the live database. |
| Dead-letter events | Inspect `last_error`, correct credentials/connectivity, then retry from the Outbox screen. |
| TLS certificate expired | Replace files in `/certs`, restart `tls-init` and `web`. |
| API unavailable but container healthy | Check readiness, internal network, and reverse-proxy logs; verify `api:8000` resolves on `backend`. |
| Restore failed verification | Do not force it; investigate the manifest and source backup, and choose an older verified copy. |

## 9. Host cleanup and data handling

`docker compose down` stops containers but retains named volumes. `down -v` deletes the database, files, backups, and TLS volume. Never use `down -v` during an incident unless the operator has a verified off-host backup.

## 10. Registrar CSV imports

The Registrar's Office task console links to `/registrar/imports` for bulk CSV exchange. The screen is available to `CLERK_ADMIN`, `CLERK_PLAIN`, and `SUPERUSER`; the API returns only the templates allowed by `ELIGIBILITY_IMPORT`, `ENROLMENT_IMPORT`, and `PEOPLE_IMPORT`.

1. Open **CSV imports** from `/registrar`.
2. Select the matching template and download its header if needed.
3. Upload the CSV. The upload only validates and stages the file; it does not change domain data.
4. Review the batch row outcomes, including invalid rows and error codes. Download the row-outcome report when a separate record is needed.
5. Apply the batch after confirming the valid-row count. Valid rows are applied; invalid rows stay unapplied and remain in the report.
6. Discard a validated batch when it should not be applied. Discard removes the staged file.
7. Re-uploading an identical file returns the existing batch by checksum instead of creating a duplicate. Do not attempt to force a second batch by re-uploading the same content.

Staged raw files live under the runtime directory and abandoned validated batches are pruned after the configured retention window. Monitor disk use with the normal host checks. The UI uses the existing registrar import API; no separate worker or shared filesystem is required.
