# Development data reset

The Make targets below remove only this Compose project's named volumes. They do not run `docker system prune` and do not touch unrelated containers, images, or volumes.

They refuse unless `TFEM_ENVIRONMENT` is explicitly `development` or `test` (from the shell or `.env`).

## Full reset

```bash
TFEM_ENVIRONMENT=development make dev-reset
```

Stops the stack and removes:

- database volume;
- file volume;
- runtime heartbeat volume;
- backup volume;
- development TLS volume.

Then recreate and bootstrap:

```bash
make up
docker compose -f deploy/compose.yaml exec -T \
  -e TFEM_BOOTSTRAP_PASSWORD='Dev-Admin-2026!ChangeMe' \
  api python -m backend.cli.bootstrap \
  --login-id admin --email admin@example.com \
  --first-name System --last-name Administrator
```

## Data only

```bash
TFEM_ENVIRONMENT=development make dev-reset-data
```

Keeps the backup and TLS volumes and removes the database, file, and runtime volumes.

## Dry run

```bash
TFEM_ENVIRONMENT=development DRY_RUN=1 make dev-reset
```

`DRY_RUN=1` prints the environment, mode, and volumes without stopping or deleting anything.
