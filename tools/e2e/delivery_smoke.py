"""Delivery smoke: TLS, headers, non-root containers, metrics, backup, and restore.

Run against a running development Compose stack:

    make up
    make delivery-smoke

The script uses the current ``TFEM_IMAGE_TAG`` (default ``local``).
"""

from __future__ import annotations

import json
import os
import re
import socket
import ssl
import subprocess
import time
from pathlib import Path
from urllib.parse import urlparse

import requests

PROJECT_ROOT = Path(__file__).resolve().parents[2]
IMAGE_TAG = os.environ.get("TFEM_IMAGE_TAG", "local")
API_IMAGE = f"tfemngr-api:{IMAGE_TAG}"
COMPOSE = ["docker", "compose", "-f", "deploy/compose.yaml", "--profile", "dev"]
WEB = "http://127.0.0.1:8080"
TLS = "https://127.0.0.1:8443"
RESTORE_DATA = "tfemngr_restore-data"
RESTORE_FILES = "tfemngr_restore-files"

requests.packages.urllib3.disable_warnings()  # type: ignore[attr-defined]


def run(
    args: list[str],
    *,
    check: bool = True,
    capture: bool = True,
) -> subprocess.CompletedProcess[str]:
    result = subprocess.run(args, cwd=PROJECT_ROOT, capture_output=capture, text=True)
    if check and result.returncode != 0:
        print(result.stdout)
        print(result.stderr)
        raise SystemExit(f"command failed: {' '.join(args)}")
    return result


def compose_exec(service: str, *args: str) -> str:
    return run([*COMPOSE, "exec", "-T", service, *args]).stdout.strip()


def expected_schema_revision() -> str:
    return compose_exec(
        "api",
        "python",
        "-c",
        "from backend.platform.schema import head_revision; print(head_revision())",
    )


def wait_for_http(url: str, *, verify: bool = True, timeout: float = 90) -> None:
    deadline = time.monotonic() + timeout
    last_error = ""
    while time.monotonic() < deadline:
        try:
            response = requests.get(url, timeout=3, verify=verify)
            if response.status_code == 200:
                return
            last_error = f"status {response.status_code}"
        except requests.RequestException as exc:
            last_error = str(exc)
        time.sleep(1)
    raise SystemExit(f"{url} did not become ready: {last_error}")


def assert_http2() -> None:
    parsed = urlparse(TLS)
    host = parsed.hostname or "127.0.0.1"
    port = parsed.port or 443
    context = ssl.create_default_context()
    context.check_hostname = False
    context.verify_mode = ssl.CERT_NONE
    context.set_alpn_protocols(["h2", "http/1.1"])
    with (
        socket.create_connection((host, port), timeout=5) as raw,
        context.wrap_socket(raw, server_hostname=host) as tls,
    ):
        protocol = tls.selected_alpn_protocol()
    assert protocol == "h2", f"expected HTTP/2, negotiated {protocol!r}"


def wait_for_backup_health(timeout: float = 120) -> None:
    deadline = time.monotonic() + timeout
    while time.monotonic() < deadline:
        if "healthy" in run([*COMPOSE, "ps", "backup"]).stdout:
            return
        time.sleep(2)
    raise SystemExit("backup sidecar did not become healthy")


def latest_backup() -> str:
    return compose_exec("backup", "sh", "-c", "ls -dt /backups/tfemngr-backup-* | head -1")


def main() -> None:
    wait_for_http(f"{WEB}/health/ready")
    wait_for_http(f"{TLS}/health/ready", verify=False)
    wait_for_backup_health()

    readiness = requests.get(f"{WEB}/health/ready", timeout=5).json()
    expected_revision = expected_schema_revision()
    assert readiness["checks"]["schema_revision"] == expected_revision, readiness
    assert_http2()

    index_response = requests.get(f"{TLS}/", timeout=5, verify=False)
    headers = index_response.headers
    assert headers["Strict-Transport-Security"]
    assert "Content-Security-Policy" in headers
    assert headers["X-Content-Type-Options"] == "nosniff"
    assert headers["X-Frame-Options"] == "DENY"
    assert "Permissions-Policy" in headers
    assert headers.get("Cache-Control") == "no-cache"
    assert headers.get("Vary") == "Accept-Encoding"

    asset_match = re.search(r'/assets/[^"\']+\.js', index_response.text)
    assert asset_match, "the index does not reference a JavaScript asset"
    asset = requests.get(f"{TLS}{asset_match.group(0)}", timeout=5, verify=False)
    assert asset.status_code == 200
    assert asset.headers.get("Cache-Control") == "public, max-age=31536000, immutable"
    for name in (
        "Strict-Transport-Security",
        "X-Content-Type-Options",
        "X-Frame-Options",
        "Referrer-Policy",
        "Permissions-Policy",
        "Content-Security-Policy",
    ):
        assert asset.headers.get(name), f"missing {name} on a hashed asset"

    missing_asset = requests.get(f"{WEB}/assets/does-not-exist.js", timeout=5)
    assert missing_asset.status_code == 404
    logo = requests.get(f"{TLS}/upc-logo.svg", timeout=5, verify=False)
    assert logo.headers.get("Cache-Control") == "no-cache"

    allowed = requests.get(
        f"{WEB}/api/v1/system/info",
        headers={"Origin": "https://localhost:8443"},
        timeout=5,
    )
    assert allowed.headers.get("Access-Control-Allow-Origin") == "https://localhost:8443"
    assert "immutable" not in allowed.headers.get("Cache-Control", "")
    rejected = requests.get(
        f"{WEB}/api/v1/system/info",
        headers={"Origin": "https://evil.example"},
        timeout=5,
    )
    assert "Access-Control-Allow-Origin" not in rejected.headers

    try:
        requests.get("http://127.0.0.1:8000/health/live", timeout=2)
    except requests.RequestException:
        pass
    else:
        raise SystemExit("API unexpectedly published on host port 8000")

    for service in ("api", "worker", "backup", "web"):
        identity = compose_exec(service, "id")
        assert "uid=0" not in identity, f"{service} is running as root: {identity}"

    metrics = compose_exec(
        "api",
        "python",
        "-c",
        "import urllib.request; print(urllib.request.urlopen('http://127.0.0.1:8000/metrics').read().decode())",
    )
    for required in (
        "tfemngr_database_up 1",
        "tfemngr_schema_current 1",
        "tfemngr_disk_free_bytes",
        "tfemngr_outbox_events",
    ):
        assert required in metrics, required
    for heartbeat in ("worker", "backup"):
        line = next(
            line
            for line in metrics.splitlines()
            if line.startswith(f"tfemngr_{heartbeat}_heartbeat_age_seconds ")
        )
        age = float(line.rsplit(" ", 1)[1])
        assert 0 <= age < 300, f"{heartbeat} heartbeat is stale: {line}"

    request_id = "wp9-log-correlation-1"
    response = requests.get(
        f"{WEB}/api/v1/system/info",
        headers={
            "X-Request-ID": request_id,
            "X-Forwarded-For": "203.0.113.10",
        },
        timeout=5,
    )
    assert response.headers["X-Request-ID"] == request_id
    time.sleep(1)
    logs = run([*COMPOSE, "logs", "api", "--no-color", "--since=3m"]).stdout
    assert request_id in logs
    assert '"message": "request completed"' in logs
    assert '"route": "/api/v1/system/info"' in logs
    assert '"client_ip": "127.0.0.1"' in logs
    assert "203.0.113.10" not in logs

    inspect = run(
        [
            "docker",
            "image",
            "inspect",
            "--format",
            "{{.Config.User}} {{json .Config.Env}} {{json .Config.Labels}}",
            API_IMAGE,
        ]
    ).stdout
    assert "TFEM_SECRET_KEY" not in inspect
    assert "TFEM_SMTP_PASSWORD" not in inspect
    assert "org.opencontainers.image.version" in inspect

    run(
        [
            "docker",
            "run",
            "--rm",
            "-v",
            "tfemngr_file-data:/files",
            API_IMAGE,
            "sh",
            "-c",
            "printf 'wp9-evidence' > /files/wp9-evidence.txt",
        ]
    )
    compose_exec("backup", "python", "-m", "backend.cli.backup", "create")
    backup = latest_backup()
    compose_exec("backup", "python", "-m", "backend.cli.backup", "verify", backup)

    run(["docker", "volume", "rm", "-f", RESTORE_DATA, RESTORE_FILES], check=False)
    run(["docker", "volume", "create", RESTORE_DATA])
    run(["docker", "volume", "create", RESTORE_FILES])
    try:
        run(
            [
                "docker",
                "run",
                "--rm",
                "-v",
                f"{RESTORE_DATA}:/data",
                "-v",
                f"{RESTORE_FILES}:/files",
                "-v",
                "tfemngr_backup-data:/backups",
                API_IMAGE,
                "python",
                "-m",
                "backend.cli.backup",
                "restore",
                backup,
                "--database-url",
                "sqlite:////data/tfemngr.db",
                "--files",
                "/files",
            ]
        )
        restored = run(
            [
                "docker",
                "run",
                "--rm",
                "-v",
                f"{RESTORE_DATA}:/data",
                "-v",
                f"{RESTORE_FILES}:/files",
                API_IMAGE,
                "python",
                "-c",
                (
                    "import json\n"
                    "from sqlalchemy import func, select\n"
                    "from backend.modules.audit.models import AuditEvent\n"
                    "from backend.modules.people.models import ExternalPerson, Student, Teacher\n"
                    "from backend.modules.reference.models import (\n"
                    "    AcademicYear, Degree, KnowledgeArea\n"
                    ")\n"
                    "from backend.platform.db import Database\n"
                    "from backend.platform.schema import require_current_schema\n"
                    "db=Database('sqlite:////data/tfemngr.db')\n"
                    "status=require_current_schema(db)\n"
                    "with db.read_session() as s:\n"
                    "    counts={\n"
                    "        'schema': status.head_revision,\n"
                    "        'years': s.scalar(select(func.count()).select_from(AcademicYear)),\n"
                    "        'degrees': s.scalar(select(func.count()).select_from(Degree)),\n"
                    "        'areas': s.scalar(select(func.count()).select_from(KnowledgeArea)),\n"
                    "        'teachers': s.scalar(select(func.count()).select_from(Teacher)),\n"
                    "        'students': s.scalar(select(func.count()).select_from(Student)),\n"
                    "        'external': s.scalar(\n"
                    "            select(func.count()).select_from(ExternalPerson)\n"
                    "        ),\n"
                    "        'audit': s.scalar(select(func.count()).select_from(AuditEvent)),\n"
                    "    }\n"
                    "print(json.dumps(counts))\n"
                    "db.dispose()\n"
                ),
            ]
        ).stdout.strip()
        counts = json.loads(restored)
        assert counts["schema"] == expected_revision, counts
        assert counts["years"] >= 1, counts
        assert counts["degrees"] >= 2, counts
        assert counts["areas"] >= 3, counts
        assert counts["teachers"] >= 1, counts
        assert counts["students"] >= 1, counts
        assert counts["external"] >= 1, counts
        assert counts["audit"] >= 1, counts
        evidence = run(
            [
                "docker",
                "run",
                "--rm",
                "-v",
                f"{RESTORE_FILES}:/files",
                API_IMAGE,
                "cat",
                "/files/wp9-evidence.txt",
            ]
        ).stdout
        assert evidence == "wp9-evidence"
        print(f"clean-volume restore verified: {counts}")
    finally:
        run(["docker", "volume", "rm", "-f", RESTORE_DATA, RESTORE_FILES], check=False)

    print("WP9 delivery smoke passed")


if __name__ == "__main__":
    main()
