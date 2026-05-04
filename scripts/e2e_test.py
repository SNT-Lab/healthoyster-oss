"""End-to-end integration test for the HealthOyster platform.

Runs 10 assertions against a live API endpoint.
Usage:
    python -m scripts.e2e_test --api-url https://healthoyster-prod-api-XXX.a.run.app
    python scripts/e2e_test.py  # defaults to localhost:8000

Exits 0 on success, 1 on any failure.
"""

from __future__ import annotations

import argparse
import sys
import time
import uuid

import httpx

PASS = "\033[92m[PASS]\033[0m"
FAIL = "\033[91m[FAIL]\033[0m"

results: list[tuple[str, bool, str]] = []


def check(name: str, passed: bool, detail: str = "") -> None:
    marker = PASS if passed else FAIL
    print(f"{marker} {name}" + (f"  ({detail})" if detail else ""))
    results.append((name, passed, detail))


def run_tests(api_url: str) -> None:
    base = api_url.rstrip("/")
    print(f"\nRunning E2E tests against: {base}\n")

    with httpx.Client(base_url=base, timeout=30.0) as client:
        # ── 1. Health check ──────────────────────────────────────────────────
        resp = client.get("/api/v1/health")
        check(
            "1. Health check returns 200",
            resp.status_code == 200,
            f"status={resp.status_code}",
        )

        # ── 2. Agent list — expect ≥ 20 agents ──────────────────────────────
        resp = client.get("/api/v1/agents")
        agents = resp.json() if resp.status_code == 200 else []
        check(
            "2. Agent list returns ≥ 20 agents",
            len(agents) >= 20,
            f"count={len(agents)}",
        )

        # ── 3. Known agents present ──────────────────────────────────────────
        names = {a["name"] for a in agents}
        expected = {"radiology_report", "triage", "scheduling", "billing_coding"}
        missing = expected - names
        check("3. Key agents present", not missing, f"missing={missing or 'none'}")

        # ── 4. Submit task to specific agent ─────────────────────────────────
        task_id_specific: str | None = None
        resp = client.post(
            "/api/v1/tasks",
            json={
                "task": "Generate a chest X-ray radiology report",
                "agent": "radiology_report",
                "input": {
                    "study_id": f"e2e-{uuid.uuid4().hex[:8]}",
                    "modality": "CXR",
                    "findings": "No acute cardiopulmonary process",
                },
            },
        )
        if resp.status_code == 200:
            task_data = resp.json()
            task_id_specific = task_data.get("task_id")
            check(
                "4. Task to radiology_report completes",
                task_data.get("status") in ("completed", "denied"),
                f"status={task_data.get('status')}",
            )
        else:
            check(
                "4. Task to radiology_report completes",
                False,
                f"HTTP {resp.status_code}: {resp.text[:120]}",
            )

        # ── 5. Submit task — orchestrator resolves agent ──────────────────────
        resp = client.post(
            "/api/v1/tasks",
            json={
                "task": "Triage an incoming patient with chest pain",
                "input": {
                    "patient_id": f"PT-{uuid.uuid4().hex[:6]}",
                    "complaint": "chest pain",
                },
            },
        )
        if resp.status_code == 200:
            task_data = resp.json()
            check(
                "5. Orchestrator auto-routes task",
                task_data.get("agent") is not None,
                f"resolved_agent={task_data.get('agent')}",
            )
        else:
            check(
                "5. Orchestrator auto-routes task",
                False,
                f"HTTP {resp.status_code}: {resp.text[:120]}",
            )

        # ── 6. Audit trail has entries ────────────────────────────────────────
        time.sleep(1)  # brief pause to let audit write settle
        resp = client.get("/api/v1/audit?limit=50")
        if resp.status_code == 200:
            audit_logs = resp.json()
            check(
                "6. Audit trail returns entries",
                len(audit_logs) > 0,
                f"count={len(audit_logs)}",
            )
        else:
            check("6. Audit trail returns entries", False, f"HTTP {resp.status_code}")
            audit_logs = []

        # ── 7. Audit entry for specific task exists ───────────────────────────
        if task_id_specific and audit_logs:
            found = any(log.get("task_id") == task_id_specific for log in audit_logs)
            check(
                "7. Audit entry exists for dispatched task",
                found,
                f"task_id={task_id_specific}",
            )
        else:
            check(
                "7. Audit entry exists for dispatched task",
                False,
                "skipped (no task_id or empty audit log)",
            )

        # ── 8. Pipeline listing ───────────────────────────────────────────────
        resp = client.get("/api/v1/pipelines")
        if resp.status_code == 200:
            pipelines = resp.json()
            check(
                "8. Pipeline list returns ≥ 1 pipeline",
                len(pipelines) >= 1,
                f"count={len(pipelines)}",
            )
        else:
            check(
                "8. Pipeline list returns ≥ 1 pipeline",
                False,
                f"HTTP {resp.status_code}",
            )
            pipelines = []

        # ── 9. Pipeline detail loads ──────────────────────────────────────────
        if pipelines:
            pid = pipelines[0]["id"]
            resp = client.get(f"/api/v1/pipelines/{pid}")
            check(
                "9. Pipeline detail endpoint works",
                resp.status_code == 200,
                f"id={pid[:8]}… status={resp.status_code}",
            )
        else:
            check("9. Pipeline detail endpoint works", False, "skipped (no pipelines)")

        # ── 10. Audit integrity verify ────────────────────────────────────────
        if audit_logs:
            sample = audit_logs[0]
            log_id = sample.get("id", "")
            resp = client.get(f"/api/v1/audit/verify/{log_id}")
            if resp.status_code == 200:
                verify_data = resp.json()
                valid = verify_data.get("valid", False)
                check(
                    "10. Audit integrity verify returns valid",
                    valid,
                    f"log_id={log_id[:8]}… valid={valid}",
                )
            else:
                check(
                    "10. Audit integrity verify returns valid",
                    False,
                    f"HTTP {resp.status_code}",
                )
        else:
            check(
                "10. Audit integrity verify returns valid",
                False,
                "skipped (no audit logs)",
            )

    # ── Summary ──────────────────────────────────────────────────────────────
    total = len(results)
    passed = sum(1 for _, ok, _ in results if ok)
    failed = total - passed

    print(f"\n{'─' * 50}")
    print(f"Results: {passed}/{total} passed, {failed} failed")

    if failed:
        print("\nFailed assertions:")
        for name, ok, detail in results:
            if not ok:
                print(f"  {FAIL} {name}  {detail}")
        sys.exit(1)
    else:
        print("All assertions passed.")
        sys.exit(0)


def main() -> None:
    parser = argparse.ArgumentParser(description="HealthOyster E2E test suite")
    parser.add_argument(
        "--api-url",
        default="http://localhost:8000",
        help="Base URL of the API gateway",
    )
    args = parser.parse_args()
    run_tests(args.api_url)


if __name__ == "__main__":
    main()
