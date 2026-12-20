"""Diagnostic HTTP API baseline for the realistic-volume stack."""

from __future__ import annotations

import argparse
import contextlib
import http.cookiejar
import json
import statistics
import sys
import time
import urllib.error
import urllib.parse
import urllib.request
from dataclasses import dataclass
from pathlib import Path
from typing import Any

from backend.cli.volume.specs import PASSWORD

QUERY_COUNT_HEADER = "X-TFEM-Query-Count"


API_MEDIAN_BUDGET_MS = 1000.0
API_MAX_BUDGET_MS = 3000.0
DEFAULT_QUERY_BUDGET = 40


@dataclass(frozen=True)
class Probe:
    name: str
    login_id: str
    path: str
    params: dict[str, Any]
    repetitions: int = 3
    max_queries: int = DEFAULT_QUERY_BUDGET


class _Session:
    def __init__(self, base_url: str, login_id: str) -> None:
        self.base_url = base_url.rstrip("/")
        self.login_id = login_id
        self.jar = http.cookiejar.CookieJar()
        self.opener = urllib.request.build_opener(urllib.request.HTTPCookieProcessor(self.jar))
        self._login()

    def _login(self) -> None:
        request = self._request(
            "POST",
            "/api/v1/auth/login",
            body={"login_id": self.login_id, "password": PASSWORD},
        )
        status, payload, _headers = self._send(request)
        if status != 200:
            raise RuntimeError(f"Login for {self.login_id} failed: {status} {payload[:300]}")
        body = json.loads(payload)
        if body.get("next_step") is not None:
            raise RuntimeError(
                f"Login for {self.login_id} requires another step: {body.get('next_step')}"
            )

    def _request(
        self,
        method: str,
        path: str,
        *,
        params: dict[str, Any] | None = None,
        body: dict[str, Any] | None = None,
        count_queries: bool = False,
    ) -> urllib.request.Request:
        url = f"{self.base_url}{path}"
        if params:
            cleaned = {key: value for key, value in params.items() if value is not None}
            if cleaned:
                url = f"{url}?{urllib.parse.urlencode(cleaned)}"
        data = json.dumps(body).encode("utf-8") if body is not None else None
        headers = {"Accept": "application/json"}
        if body is not None:
            headers["Content-Type"] = "application/json"
        if count_queries:
            headers[QUERY_COUNT_HEADER] = "1"
        return urllib.request.Request(url, data=data, headers=headers, method=method)

    def _send(self, request: urllib.request.Request) -> tuple[int, str, dict[str, str]]:
        try:
            with self.opener.open(request, timeout=60) as response:
                return (
                    int(response.status),
                    response.read().decode("utf-8"),
                    {key.lower(): value for key, value in response.headers.items()},
                )
        except urllib.error.HTTPError as exc:
            return (
                int(exc.code),
                exc.read().decode("utf-8", errors="replace"),
                {key.lower(): value for key, value in exc.headers.items()},
            )
        except OSError as exc:
            raise RuntimeError(f"HTTP request failed: {exc}") from exc

    def get(
        self, path: str, params: dict[str, Any] | None = None
    ) -> tuple[int, str, dict[str, str]]:
        return self._send(self._request("GET", path, params=params, count_queries=True))


def _summary(body: Any) -> dict[str, Any]:
    if not isinstance(body, dict):
        return {}
    result: dict[str, Any] = {}
    if isinstance(body.get("total"), int):
        result["total"] = body["total"]
    if isinstance(body.get("items"), list):
        result["returned"] = len(body["items"])
    if isinstance(body.get("summary"), dict):
        result["summary"] = body["summary"]
    return result


def _probe_endpoints(manifest_ids: dict[str, str] | None = None) -> list[Probe]:
    ids = manifest_ids or {}
    dossier_login = ids.get("submission.dossier_login", "volteacher2")
    return [
        Probe(
            "vice.overview.topics.first-page",
            "volvice",
            "/api/v1/tfe-overview/topics",
            {"limit": 100, "offset": 0},
        ),
        Probe(
            "vice.overview.topics.second-page",
            "volvice",
            "/api/v1/tfe-overview/topics",
            {"limit": 100, "offset": 100},
        ),
        Probe(
            "vice.overview.topics.filtered",
            "volvice",
            "/api/v1/tfe-overview/topics",
            {"degree_code": "GINF", "confidentiality": "APPROVED", "limit": 100, "offset": 0},
        ),
        Probe(
            "vice.overview.theses.first-page",
            "volvice",
            "/api/v1/tfe-overview/theses",
            {"scope": "ALL", "limit": 100, "offset": 0},
        ),
        Probe(
            "vice.overview.theses.search",
            "volvice",
            "/api/v1/tfe-overview/theses",
            {"scope": "ALL", "search": "sistemes", "limit": 100, "offset": 0},
        ),
        Probe(
            "vice.overview.committee-defence.first-page",
            "volvice",
            "/api/v1/tfe-overview/committee-defence",
            {"limit": 100, "offset": 0},
        ),
        Probe(
            "vice.overview.committee-defence.later-page",
            "volvice",
            "/api/v1/tfe-overview/committee-defence",
            {"limit": 100, "offset": 200},
        ),
        Probe(
            "vice.committee.issues",
            "volvice",
            "/api/v1/committee-issues",
            {"limit": 50, "offset": 0},
        ),
        Probe(
            "clerk.committees.calls",
            "volclerk",
            "/api/v1/committee-calls",
            {},
        ),
        Probe(
            "clerk.committees.runs",
            "volclerk",
            "/api/v1/defence-calls/{t2_ord}/committee-runs",
            {"limit": 25, "offset": 0},
        ),
        Probe(
            "clerk.committees.first-page",
            "volclerk",
            "/api/v1/defence-calls/{t2_ord}/committees",
            {"limit": 50, "offset": 0},
        ),
        Probe(
            "clerk.committees.second-page",
            "volclerk",
            "/api/v1/defence-calls/{t2_ord}/committees",
            {"limit": 50, "offset": 50},
        ),
        Probe(
            "clerk.scheduling.runs",
            "volclerk",
            "/api/v1/defence-calls/{t2_ord}/scheduling-runs",
            {"limit": 50, "offset": 0},
        ),
        Probe(
            "clerk.scheduling.appointments.first-page",
            "volclerk",
            "/api/v1/defence-calls/{t2_ord}/appointments",
            {"limit": 50, "offset": 0},
        ),
        Probe(
            "clerk.scheduling.appointments.provisional",
            "volclerk",
            "/api/v1/defence-calls/{t2_ord}/appointments",
            {"limit": 50, "offset": 0, "state": "PROVISIONAL"},
        ),
        Probe(
            "clerk.scheduling.rooms",
            "volclerk",
            "/api/v1/rooms",
            {"limit": 100, "offset": 0},
        ),
        Probe(
            "teacher.topics",
            "volteacher",
            "/api/v1/topics",
            {"limit": 25, "offset": 0},
        ),
        Probe(
            "teacher.inbox.pending",
            "volteacher",
            "/api/v1/topic-requests",
            {"workspace": "TEACHER", "status": "PENDING", "limit": 50, "offset": 0},
        ),
        Probe(
            "teacher.my-committees",
            "volteacher",
            "/api/v1/me/committees",
            {"limit": 50, "offset": 0},
        ),
        Probe(
            "teacher.my-defence",
            "volteacher",
            "/api/v1/me/defence-appointments",
            {"limit": 50, "offset": 0},
        ),
        Probe(
            "student.catalogue",
            "volstud3",
            "/api/v1/topics",
            {"limit": 25, "offset": 0},
        ),
        Probe(
            "student.my-thesis",
            "volstud1",
            "/api/v1/my-thesis",
            {},
        ),
        Probe(
            "student.my-defence",
            "volstud1",
            "/api/v1/me/defence-appointments",
            {"limit": 50, "offset": 0},
        ),
        Probe(
            "teacher.approver.queue",
            "volteacher",
            "/api/v1/approver/submissions",
            {"limit": 25, "offset": 0},
            max_queries=25,
        ),
        Probe(
            "teacher.approver.review",
            "volteacher",
            "/api/v1/submission-versions/{submission_review_version_id}/review",
            {},
            max_queries=35,
        ),
        Probe(
            "teacher.submission.status",
            "volteacher",
            "/api/v1/attempts/{submission_review_attempt_id}/submission",
            {},
            max_queries=15,
        ),
        Probe(
            "teacher.submission.versions",
            "volteacher",
            "/api/v1/submissions/{submission_review_submission_id}/versions",
            {"limit": 25, "offset": 0},
            max_queries=15,
        ),
        Probe(
            "teacher.dossier",
            dossier_login,
            "/api/v1/attempts/{submission_approved_attempt_id}/dossier",
            {},
            max_queries=35,
        ),
        Probe(
            "vice.access-log",
            "volvice",
            "/api/v1/submission-versions/{submission_approved_version_id}/access-log",
            {"limit": 25, "offset": 0},
            max_queries=20,
        ),
    ]


def _resolve_call_ids(session: _Session) -> dict[str, str]:
    status, payload, _headers = session.get("/api/v1/defence-calls", {"limit": 100, "offset": 0})
    if status != 200:
        raise RuntimeError(f"Could not read defence calls: {status} {payload[:300]}")
    result: dict[str, str] = {}
    for item in json.loads(payload).get("items", []):
        if item.get("code") == "T2-ORD":
            result["t2_ord"] = str(item["id"])
    if "t2_ord" not in result:
        raise RuntimeError("The volume fixture T2-ORD call is missing from the API.")
    return result


def _probe_budget_violations(
    probe: Probe,
    *,
    status_code: int,
    median_ms: float | None,
    max_ms: float | None,
    query_counts: list[int],
) -> list[str]:
    violations: list[str] = []
    if status_code != 200:
        return violations
    if median_ms is not None and median_ms > API_MEDIAN_BUDGET_MS:
        violations.append(f"median {median_ms}ms > {API_MEDIAN_BUDGET_MS}ms")
    if max_ms is not None and max_ms > API_MAX_BUDGET_MS:
        violations.append(f"max {max_ms}ms > {API_MAX_BUDGET_MS}ms")
    if query_counts and max(query_counts) > probe.max_queries:
        violations.append(f"queries {max(query_counts)} > {probe.max_queries}")
    return violations


def collect_baseline(
    base_url: str,
    *,
    manifest: dict[str, Any] | None = None,
    database_size_bytes: int | None = None,
) -> dict[str, Any]:
    sessions: dict[str, _Session] = {}

    def session_for(login_id: str) -> _Session:
        if login_id not in sessions:
            sessions[login_id] = _Session(base_url, login_id)
        return sessions[login_id]

    call_ids = _resolve_call_ids(session_for("volclerk"))
    manifest_data = manifest or {}
    raw_manifest_ids = manifest_data.get("ids", {})
    manifest_ids = (
        {str(key).replace(".", "_"): str(value) for key, value in raw_manifest_ids.items()}
        if isinstance(raw_manifest_ids, dict)
        else {}
    )
    records: list[dict[str, Any]] = []
    for probe in _probe_endpoints(
        manifest_data.get("ids") if isinstance(manifest_data.get("ids"), dict) else {}
    ):
        session = session_for(probe.login_id)
        path = probe.path.format(**call_ids, **manifest_ids)
        timings: list[float] = []
        query_counts: list[int] = []
        status_code = 0
        response_summary: dict[str, Any] = {}
        response_bytes = 0
        error: str | None = None
        for _ in range(probe.repetitions):
            started = time.perf_counter()
            status_code, payload, headers = session.get(path, probe.params)
            elapsed_ms = (time.perf_counter() - started) * 1000
            timings.append(round(elapsed_ms, 3))
            raw_count = headers.get(QUERY_COUNT_HEADER.lower())
            if raw_count is not None:
                with contextlib.suppress(ValueError):
                    query_counts.append(int(raw_count))
            if status_code != 200:
                error = payload[:500]
                break
            response_summary = _summary(json.loads(payload))
            response_bytes = len(payload.encode("utf-8"))
        median_ms = round(statistics.median(timings), 3) if timings else None
        max_ms = round(max(timings), 3) if timings else None
        violations = _probe_budget_violations(
            probe,
            status_code=status_code,
            median_ms=median_ms,
            max_ms=max_ms,
            query_counts=query_counts,
        )
        records.append(
            {
                "name": probe.name,
                "login": probe.login_id,
                "path": path,
                "params": probe.params,
                "status": status_code,
                "error": error,
                "median_ms": median_ms,
                "min_ms": round(min(timings), 3) if timings else None,
                "max_ms": max_ms,
                "queries": sorted(set(query_counts)),
                "max_queries": probe.max_queries,
                "budget_violations": violations,
                "response_bytes": response_bytes,
                **response_summary,
            }
        )
    return {
        "profile": "volume",
        "diagnostic": True,
        "generated_at": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
        "base_url": base_url.rstrip("/"),
        "anchor": manifest_data.get("anchor"),
        "seed": manifest_data.get("seed"),
        "scale": manifest_data.get("scale"),
        "schema_head": manifest_data.get("schema_head"),
        "database_size_bytes": database_size_bytes,
        "endpoints": records,
    }


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--base-url",
        default="http://localhost:8082",
        help="Public base URL of the realistic-volume stack",
    )
    parser.add_argument("--manifest", help="Optional volume status JSON from the stack")
    parser.add_argument("--database-size", type=int, default=None)
    parser.add_argument("--output", help="Optional path to write the JSON baseline record")
    args = parser.parse_args(argv)
    manifest: dict[str, Any] | None = None
    if args.manifest:
        try:
            manifest = json.loads(Path(args.manifest).read_text(encoding="utf-8"))
        except (OSError, json.JSONDecodeError) as exc:
            print(f"Could not read manifest: {exc}", file=sys.stderr)
            return 2
    try:
        record = collect_baseline(
            args.base_url,
            manifest=manifest,
            database_size_bytes=args.database_size,
        )
    except Exception as exc:
        print(f"Volume baseline error: {exc}", file=sys.stderr)
        return 2
    payload = json.dumps(record, indent=2, ensure_ascii=False) + "\n"
    if args.output:
        output = Path(args.output)
        output.parent.mkdir(parents=True, exist_ok=True)
        output.write_text(payload, encoding="utf-8")
        print(f"Wrote volume baseline to {output}")
    else:
        print(payload, end="")
    failures = [row for row in record["endpoints"] if row["error"]]
    violations = [row for row in record["endpoints"] if row.get("budget_violations")]
    if failures:
        for row in failures:
            print(f"Probe failed: {row['name']}: {row['error']}", file=sys.stderr)
    if violations:
        for row in violations:
            print(
                f"Probe budget violation: {row['name']}: "
                + "; ".join(str(item) for item in row["budget_violations"]),
                file=sys.stderr,
            )
    return 1 if failures or violations else 0


if __name__ == "__main__":
    raise SystemExit(main())
