#!/usr/bin/env bash
#
# Remove development data. This is intentionally restricted to development
# and test environments and only touches this Compose project's named volumes.
#
# Usage:
#   tools/dev/reset-data.sh all
#   tools/dev/reset-data.sh data
#
# Set DRY_RUN=1 to print the planned actions without deleting anything.

set -euo pipefail

SCRIPT_DIR="$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")" && pwd)"
ROOT_DIR="$(cd -- "$SCRIPT_DIR/../.." && pwd)"
COMPOSE=(docker compose -f "$ROOT_DIR/deploy/compose.yaml" --profile dev)

usage() {
  cat <<'EOF'
Usage: tools/dev/reset-data.sh all|data

  all   Stop the stack and remove all dev volumes, including backups and TLS.
  data  Stop the stack and remove database/file/runtime data only.

The command refuses unless TFEM_ENVIRONMENT is development or test.
Set DRY_RUN=1 to print the planned actions without deleting anything.
EOF
}

fail() {
  echo "error: $*" >&2
  exit 1
}

read_environment() {
  local environment="${TFEM_ENVIRONMENT:-}"

  if [ -z "$environment" ] && [ -f "$ROOT_DIR/.env" ]; then
    environment="$(
      sed -n 's/^[[:space:]]*TFEM_ENVIRONMENT[[:space:]]*=[[:space:]]*//p' \
        "$ROOT_DIR/.env" | tail -n 1
    )"
    environment="${environment%\"}"
    environment="${environment#\"}"
    environment="${environment%\'}"
    environment="${environment#\'}"
  fi

  printf '%s' "$environment"
}

MODE="${1:-}"
case "$MODE" in
  all|data) ;;
  -h|--help)
    usage
    exit 0
    ;;
  *)
    usage >&2
    exit 2
    ;;
esac

ENVIRONMENT="$(read_environment)"
if [ -z "$ENVIRONMENT" ]; then
  fail "TFEM_ENVIRONMENT is not set; refusing to delete data. Run with TFEM_ENVIRONMENT=development."
fi
case "$ENVIRONMENT" in
  development|test) ;;
  *)
    fail "refusing to delete data with TFEM_ENVIRONMENT=$ENVIRONMENT; only development and test are allowed."
    ;;
esac

DATA_VOLUMES=(
  tfemngr_app-data
  tfemngr_file-data
  tfemngr_runtime-data
)
ALL_VOLUMES=(
  "${DATA_VOLUMES[@]}"
  tfemngr_backup-data
  tfemngr_tls-certs
)

if [ "$MODE" = "all" ]; then
  VOLUMES=("${ALL_VOLUMES[@]}")
else
  VOLUMES=("${DATA_VOLUMES[@]}")
fi

echo "Environment: $ENVIRONMENT"
echo "Compose project: tfemngr"
if [ "$MODE" = "all" ]; then
  echo "Mode: all development volumes (including backups and TLS)"
else
  echo "Mode: data volumes only (backups and TLS are preserved)"
fi
printf 'Volumes: %s\n' "${VOLUMES[*]}"

if [ "${DRY_RUN:-0}" = "1" ]; then
  echo "DRY_RUN=1: no changes made."
  exit 0
fi

"${COMPOSE[@]}" down --remove-orphans

for volume in "${VOLUMES[@]}"; do
  if docker volume inspect "$volume" >/dev/null 2>&1; then
    docker volume rm "$volume" >/dev/null
    echo "Removed $volume"
  else
    echo "Skipped $volume (not present)"
  fi
done

echo "Development data removed. Run 'make up' to recreate the stack and seed."
echo "Bootstrap the superuser again after that."
