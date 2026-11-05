# Development tooling

## Debian host bootstrap

The repository targets Debian 13 (trixie). On a fresh host, run:

```bash
tools/dev/bootstrap-debian.sh
```

The script:

- checks that the host is Debian 13 and refuses other distributions;
- installs the Debian development packages used by the project, including Pandoc, Chromium, and `pypdf`;
- installs Node.js 24.22.1, npm 11.19.1, uv 0.13.5, and Playwright 1.64.1 under `~/.local`;
- adds `~/.local/bin` to `~/.profile`, `~/.bashrc`, and the current session;
- starts Docker when systemd is available and adds the current user to the `docker` group.

Run it as a normal user with sudo access, not with `sudo`. To install the Python and frontend dependencies as well:

```bash
tools/dev/bootstrap-debian.sh --with-project
```

To audit an existing machine without changing it:

```bash
tools/dev/bootstrap-debian.sh --check
```

Debian package versions follow the current trixie repositories; Node.js, npm, uv, and Playwright are pinned by the script. Playwright is installed without downloading its bundled browsers because the architecture PDF build uses the system Chromium. Log out and back in after the first run so the Docker group membership applies. The Node major is pinned in `.nvmrc`; update the exact bootstrap version and checksum together when upgrading it.

## Development data reset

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
