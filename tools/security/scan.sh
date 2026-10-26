#!/usr/bin/env bash
set -euo pipefail

ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/../.." && pwd)"
cd "$ROOT"

mkdir -p artifacts/trivy artifacts/sbom

echo "== Python dependency audit =="
"$ROOT/.venv/bin/pip-audit" --skip-editable

echo "== npm dependency audit =="
npm --prefix frontend audit --audit-level=high

for service in api worker web; do
    image="tfemngr-${service}:local"
    echo "== Trivy HIGH/CRITICAL (fixable gate): ${image} =="
    docker run --rm \
        -v /var/run/docker.sock:/var/run/docker.sock \
        aquasec/trivy:latest image \
        --scanners vuln \
        --severity HIGH,CRITICAL \
        --ignore-unfixed \
        --exit-code 1 \
        "$image" | tee "artifacts/trivy/${service}.txt"

    echo "== CycloneDX SBOM: ${image} =="
    docker run --rm \
        -v /var/run/docker.sock:/var/run/docker.sock \
        aquasec/trivy:latest image \
        --format cyclonedx \
        "$image" > "artifacts/sbom/sbom-${service}.cdx.json"
done

echo "Security scans passed; SBOMs are in artifacts/sbom/."
