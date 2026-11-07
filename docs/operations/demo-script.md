<div class="revision-legend">

<mark class="revision">New document.</mark> This reviewer demo script was introduced with WP9 and has no previous revision.

</div>

# Phase 0 reviewer demo script

**Audience:** A reviewer or second operator who did not implement Phase 0.  
**Purpose:** Reproduce the acceptance evidence in a fresh development stack, including the automated E2E, delivery/restore checks, and a manual UI walkthrough.

> **Data warning:** the commands below use `down -v` and a destructive restore drill. They are for a disposable development environment only. Never run `down -v` against production data. The production restore procedure is in the [runbook](runbook.md).

## 1. Prerequisites

- Docker Engine and Compose are installed and usable by the current user.
- `make`, Python 3.12+, and the repository virtual environment are available for the test scripts.
- From the repository root:

```bash
make install
npm --prefix frontend ci
```

The delivered application itself uses only Docker and Compose. The host Python environment is only for the reviewer scripts and local checks.

## 2. Start clean

```bash
docker compose -f deploy/compose.yaml --profile dev down -v --remove-orphans
make up
```

Wait for readiness and inspect the service state:

```bash
curl -fsS http://localhost:8080/health/ready
curl -kfsS https://localhost:8443/health/ready
docker compose -f deploy/compose.yaml --profile dev ps
```

Expected: `api`, `worker`, `backup`, `web`, and `mailpit` are healthy; the readiness body reports <mark class="revision">`schema_revision: 0020_topic_request_closed_reason`</mark>.

Open:

- application: <http://localhost:8080> or <https://localhost:8443>
- Mailpit: <http://localhost:8025>

The HTTPS certificate is self-signed for development. Accept the browser warning.

## 3. Create the first superuser

```bash
docker compose -f deploy/compose.yaml exec -T \
  -e TFEM_BOOTSTRAP_PASSWORD='Smoke-Initial-2026!Aa' \
  api python -m backend.cli.bootstrap \
  --login-id admin --email admin@example.com \
  --first-name System --last-name Administrator
```

Sign in as `admin` with the bootstrap password. The application forces:

1. a password change;
2. TOTP enrolment.

Use a real authenticator app or a temporary TOTP tool. Do not reuse the synthetic password outside this demo.

### Optional manual UI walkthrough

Do this **before** running the automated E2E, because the E2E consumes the same bootstrap account and changes its password and MFA state.

1. Switch between Catalan and English in the header; reload and confirm the authenticated preference is restored.
2. Open Reference data and create/edit/disable a record. Try a duplicate code and an invalid date to see the validation response.
3. Open Directory and create a teacher, student, and external person. Confirm the teacher and student receive enabled first-login-pending accounts and the external person has no account.
4. Use the directory to add a vice-dean or degree-coordinator responsibility to a teacher and confirm the degree scope is required. Confirm a plain clerk can read the directory but cannot create people, change access, or open outbox administration.
5. Request a first-login link for a newly created account, open Mailpit, and use the link to set a password. Reuse the same link and confirm it is rejected.
6. Queue a test email from Outbox, open Mailpit, and confirm delivery. Replay the same dedupe key and confirm no second message.
7. Confirm keyboard-only navigation, focus visibility, and the translated empty/forbidden states.

If you need to run the automated E2E after this walkthrough, reset the environment first with §2 and re-run the clean startup. The E2E is intentionally designed for a fresh stack.

## 4. Automated foundation E2E

On a fresh stack with the bootstrap superuser created exactly as in §3:

```bash
make e2e-smoke
```

Expected coverage and output:

- forced password change and TOTP enrolment;
- clerk-admin and plain-teacher account provisioning;
- person-centric directory creation with automatic first-login accounts;
- CSRF rejection, cross-origin rejection, and plain-role denial;
- academic year, both degree levels, term, defence call, teacher, student, and external-person creation;
- duplicate and invalid-date rejection;
- degree edit and knowledge-area disable;
- audit evidence for `reference.degree.updated` and `user.roles_replaced`;
- test email through Mailpit, outbox completion, dedupe replay, and CORS rejection.

The final line is `E2E foundation smoke passed` with the created record identifiers.

## 5. Delivery, backup, and restore smoke

Run against the same running stack:

```bash
make delivery-smoke
```

This checks:

- HTTP/HTTPS readiness and security headers;
- CORS allow/reject behavior;
- the API is not published on host port 8000;
- all application containers run non-root;
- metrics, live worker/backup heartbeats, and request-ID log correlation;
- no application secret in image metadata;
- a verified backup and clean-volume restore of schema, reference data, people, audit history, and a file-volume marker.

Expected final line: `WP9 delivery smoke passed`.

## 6. Destructive restore drill

This reproduces the stronger acceptance scenario: preserve the backup off-volume, delete the live development volumes, restore, and start the stack on the restored data.

```bash
make backup
BACKUP=$(docker compose -f deploy/compose.yaml --profile dev exec -T backup \
  sh -c 'ls -dt /backups/tfemngr-backup-* | head -1')
echo "$BACKUP"

rm -rf /tmp/tfemngr-wp9-demo
mkdir -p /tmp/tfemngr-wp9-demo
docker run --rm --user "$(id -u):$(id -g)" \
  -v tfemngr_backup-data:/backups \
  -v /tmp/tfemngr-wp9-demo:/out \
  tfemngr-api:local \
  sh -c "cp -r '$BACKUP' /out/"

docker compose -f deploy/compose.yaml --profile dev down -v --remove-orphans
docker volume create tfemngr_app-data
docker volume create tfemngr_file-data

docker run --rm \
  -v /tmp/tfemngr-wp9-demo:/backups:ro \
  -v tfemngr_app-data:/data \
  -v tfemngr_file-data:/files \
  tfemngr-api:local \
  python -m backend.cli.backup restore \
  "/backups/$(basename "$BACKUP")" \
  --database-url sqlite:////data/tfemngr.db \
  --files /files

make up
curl -fsS http://localhost:8080/health/ready
```

Verify the restored data and file marker:

```bash
docker compose -f deploy/compose.yaml exec -T api python -c "
import json
from sqlalchemy import func, select
from backend.config import settings
from backend.modules.audit.models import AuditEvent
from backend.modules.people.models import Teacher, Student, ExternalPerson
from backend.modules.reference.models import AcademicYear, Degree, KnowledgeArea
from backend.platform.db import Database
db = Database(settings.database_url)
with db.read_session() as session:
    print(json.dumps({
        'years': session.scalar(select(func.count()).select_from(AcademicYear)),
        'degrees': session.scalar(select(func.count()).select_from(Degree)),
        'areas': session.scalar(select(func.count()).select_from(KnowledgeArea)),
        'teachers': session.scalar(select(func.count()).select_from(Teacher)),
        'students': session.scalar(select(func.count()).select_from(Student)),
        'external': session.scalar(select(func.count()).select_from(ExternalPerson)),
        'audit': session.scalar(select(func.count()).select_from(AuditEvent)),
    }))
db.dispose()
"

docker run --rm -v tfemngr_file-data:/files tfemngr-api:local \
  cat /files/wp9-evidence.txt
```

Expected after the recorded acceptance run: schema <mark class="revision">`0020_topic_request_closed_reason`</mark>, 2 years, 4 degrees, 5 areas, 4 teachers, 3 students, 2 external persons, at least 28 audit events, and `wp9-evidence` in the file volume.

Clean the host copy after the drill:

```bash
rm -rf /tmp/tfemngr-wp9-demo
```

## 7. Tag rollback check

The migration chain is forward-only; use a restore-first procedure when a release changes the schema. For a compatible image rollback, rehearse the tag switch:

```bash
for service in api worker web; do
  docker tag "tfemngr-${service}:local" "tfemngr-${service}:acceptance-prev"
done

TFEM_IMAGE_TAG=acceptance-prev docker compose -f deploy/compose.yaml --profile dev up -d
curl -fsS http://localhost:8080/health/ready
docker inspect --format '{{.Config.Image}}' "$(docker compose -f deploy/compose.yaml ps -q api)"

TFEM_IMAGE_TAG=local docker compose -f deploy/compose.yaml --profile dev up -d
curl -fsS http://localhost:8080/health/ready
docker inspect --format '{{.Config.Image}}' "$(docker compose -f deploy/compose.yaml ps -q api)"
```

Expected: the API image changes to `tfemngr-api:acceptance-prev`, then back to `tfemngr-api:local`, with readiness healthy at both points.

## 8. Teardown

```bash
docker compose -f deploy/compose.yaml --profile dev down -v --remove-orphans
```

This deletes the development database, files, backups, and TLS material. It is intentional for a demo.

## 9. Reviewer checklist

- [ ] Clean `make up` reaches readiness and runs schema `<mark class="revision">0020_topic_request_closed_reason</mark>`.
- [ ] Bootstrap enforces password change and MFA.
- [ ] CSRF and cross-origin rejection return `403`.
- [ ] Catalan/English switching and accessibility checks pass.
- [ ] All foundation records can be created, edited, disabled, and validated.
- [ ] Role restrictions match the authorization matrix.
- [ ] Audit entries contain actor, request ID, entity, and before/after values.
- [ ] Mailpit receives the test email and replay is deduplicated.
- [ ] `make e2e-smoke` passes.
- [ ] <mark class="revision">A double degree with two single bases can be created and is immutable.</mark>
- [ ] <mark class="revision">A teacher can create a modality A or B topic; a pending confidentiality request blocks opening until the vice-dean decides.</mark>
- [ ] <mark class="revision">A student sees only published topics for the enrolled degree and can submit one pending request.</mark>
- [ ] <mark class="revision">Owner acceptance creates a draft thesis with the owner agreement auto-signed; the student acceptance creates the registrar task and moves the thesis to `PENDING_REGISTRAR_INSCRIPTION`.</mark>
- [ ] <mark class="revision">A clerk confirmation sets `INSCRIBED`; a rejection is visible; duplicate confirmation is idempotent.</mark>
- [ ] <mark class="revision">A degree disable cancels non-inscribed work and preserves inscribed theses; the inactivity threshold is visible to the clerk admin and writable only by the superuser.</mark>
- [ ] `make delivery-smoke` passes with live heartbeats.
- [ ] The destructive restore drill preserves schema, data, audit, and the file marker.
- [ ] The previous image tag can be selected and the current tag restored.
- [ ] No undocumented manual step was needed outside this script and the runbook.

Record any deviation in the acceptance record and stop before Phase 1 if a security, data-integrity, or restore check fails.
