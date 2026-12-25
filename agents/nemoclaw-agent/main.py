"""nemoclaw-agent — autonomous code-health scanner for HyperCode V2.4.

Endpoints:
  GET  /health    — liveness + dependency status (unauthenticated)
  POST /scan      — run a code-health scan, return score + grade + top issues
  GET  /history   — last N scans (from Postgres if available, else empty)

Auth: every request except /health requires X-Agent-Key or X-API-Key matching
HYPERCODE_API_KEY env. No secret values are ever surfaced in responses.
"""
from __future__ import annotations

import asyncio
import logging
import os
import tempfile
import uuid
from secrets import compare_digest

import httpx
from fastapi import FastAPI, Request
from fastapi.responses import JSONResponse
from pydantic import BaseModel, Field

from analyzer import NemoClaw, ScanIncomplete
from db import close_pool, get_pool, insert_scan, recent_scans

# Skill loadout boot-check — shared module (agents/shared/loadout.py). The dir
# holding the `shared` package is /app in-container and agents/ on the host.
import sys
_here = os.path.dirname(os.path.abspath(__file__))
for _cand in (_here, os.path.dirname(_here)):
    if _cand not in sys.path:
        sys.path.insert(0, _cand)
try:
    from shared.loadout import boot_check
except Exception:  # fail-open: loadout module unavailable -> skip the boot check
    boot_check = None

# >>> vendored from agents/shared/secret_env.py - edit there, then run scripts/vendor_secret_env.py >>>
def read_secret(name, default=""):
    """`<name>_FILE` (a Compose/Docker secret file) wins; else the `<name>` env var; else `default`."""
    path = os.environ.get(name + "_FILE", "").strip()
    if path:
        try:
            # utf-8-sig drops a Windows-editor BOM instead of letting it become part of the compared/sent value
            with open(path, "r", encoding="utf-8-sig") as fh:
                value = fh.read().strip()
        except (OSError, UnicodeDecodeError):
            value = ""
        if value:
            return value
    return os.environ.get(name, default)
# <<< vendored from agents/shared/secret_env.py <<<


logging.basicConfig(level=logging.INFO, format="%(asctime)s [%(levelname)s] %(message)s")
logger = logging.getLogger("nemoclaw.main")

app = FastAPI(title="nemoclaw-agent", version="0.1.0")


@app.middleware("http")
async def _agent_auth(request: Request, call_next):
    if request.url.path.startswith("/health"):
        return await call_next(request)

    expected = _expected_api_key()
    if not expected:
        return JSONResponse(status_code=503, content={"detail": "Agent API key not configured"})

    provided = request.headers.get("x-agent-key") or request.headers.get("x-api-key")
    if not provided or not compare_digest(str(provided), expected):
        return JSONResponse(status_code=401, content={"detail": "Invalid or missing API key"})

    return await call_next(request)


def _read_secret_file(path: str) -> str:
    try:
        with open(path, "r", encoding="utf-8") as f:
            return f.read().strip()
    except OSError:
        return ""


def _expected_api_key() -> str:
    """Resolve API key — mounted secret file first (more secure), then env var."""
    file_path = os.getenv("HYPERCODE_API_KEY_FILE") or os.getenv("AGENT_API_KEY_FILE", "")
    if file_path:
        from_file = _read_secret_file(file_path)
        if from_file:
            return from_file
    return (read_secret("HYPERCODE_API_KEY") or read_secret("AGENT_API_KEY") or "").strip()


def _self_agent_key() -> str:
    """OWN identity for agent->core calls (Phase 10E) — env first, then the
    registered Docker secret. Empty = event mirroring silently off."""
    key = (os.getenv("HYPERCODE_AGENT_KEY") or "").strip()
    if key:
        return key
    return _read_secret_file(
        os.getenv("HYPERCODE_AGENT_KEY_FILE", "/run/secrets/agent_api_key_nemoclaw-agent")
    )


async def _publish_core_event(event_status: str, payload: dict) -> None:
    """Mirror a scan event to core POST /api/v1/events as nemoclaw-agent.
    Fail-open — core down or key missing never affects the scan response."""
    key = _self_agent_key()
    if not key:
        return
    core_url = os.getenv("CORE_URL", "http://hypercode-core:8000").rstrip("/")
    try:
        async with httpx.AsyncClient(timeout=5.0) as client:
            await client.post(
                f"{core_url}/api/v1/events",
                headers={"X-Agent-Key": key},
                json={
                    "channel": "health",
                    "agentId": "nemoclaw-agent",
                    "taskId": str(payload.get("scan_id", "")),
                    "status": event_status,
                    "payload": payload,
                },
            )
    except Exception as exc:
        logger.warning("core event publish failed: %s", exc)


def _workspace() -> str:
    return os.getenv("WORKSPACE_PATH", "/workspace")


def _default_targets() -> list[str]:
    raw = os.getenv("NEMOCLAW_SCAN_TARGETS", "backend,agents")
    return [t.strip() for t in raw.split(",") if t.strip()]


class ScanRequest(BaseModel):
    targets: list[str] | None = Field(default=None, description="Subdirs to scan; defaults to NEMOCLAW_SCAN_TARGETS env")


def _cache_path() -> str:
    return os.getenv("NEMOCLAW_CACHE") or os.path.join(tempfile.gettempdir(), "nemoclaw-cache.json")


_running: dict[tuple[str, ...], asyncio.Task] = {}
_one_at_a_time = asyncio.Lock()


@app.post("/scan")
async def scan(body: ScanRequest | None = None):
    """The first scan can outlast the caller's patience. It keeps going without them, and asking again joins it."""
    targets = (body.targets if body and body.targets else None) or _default_targets()
    key = tuple(targets)
    task = _running.get(key)
    if task is None:
        task = asyncio.create_task(_scan(targets))
        _running[key] = task
        task.add_done_callback(lambda _: _running.pop(key, None))
    try:
        return await asyncio.shield(task)
    except ScanIncomplete as exc:
        return JSONResponse(status_code=503, content={"detail": f"Scan incomplete: {exc}"})


async def _scan(targets: list[str]) -> dict[str, object]:
    nemo = NemoClaw(scan_root=_workspace(), scan_targets=targets, cache_path=_cache_path())

    # Scanner runs subprocesses (ruff, detect-secrets) — push to thread to keep loop responsive.
    try:
        async with _one_at_a_time:
            result = await asyncio.to_thread(nemo.scan)
    except ScanIncomplete as exc:
        # No score and nothing saved: an unfinished scan must not look like a clean one.
        logger.error("scan incomplete: %s", exc)
        raise

    scan_id = str(uuid.uuid4())
    persisted = await insert_scan(
        scan_id=scan_id,
        score=result.score,
        grade=result.grade,
        counts=result.counts,
        total_files=result.total_files,
        top_issues=result.top_issues,
    )

    # Phase 10E: mirror the scan into core's event stream, authed as US
    await _publish_core_event(
        "completed",
        {"scan_id": scan_id, "score": result.score, "grade": result.grade,
         "total_files": result.total_files},
    )

    return {
        "scan_id": scan_id,
        "persisted": persisted,
        "score": result.score,
        "grade": result.grade,
        "grade_label": result.grade_label,
        "grade_emoji": result.grade_emoji,
        "total_files": result.total_files,
        "counts": result.counts,
        "top_issues": result.top_issues,
        "scanned_at": result.scanned_at,
        "scan_targets": result.scan_targets,
    }


@app.get("/history")
async def history(limit: int = 10) -> dict[str, object]:
    limit = max(1, min(100, limit))
    rows = await recent_scans(limit=limit)
    return {"count": len(rows), "scans": rows}


@app.get("/health")
async def health() -> dict[str, object]:
    workspace = _workspace()
    workspace_ok = os.path.isdir(workspace)
    pool = await get_pool()
    db_ok = pool is not None
    api_key_configured = bool(_expected_api_key())
    return {
        "status": "ok",
        "service": "nemoclaw-agent",
        "workspace": workspace,
        "workspace_ok": workspace_ok,
        "db_connected": db_ok,
        "api_key_configured": api_key_configured,
    }


@app.on_event("startup")
async def _startup() -> None:
    # Confirm this agent's mandatory HYPER-SILLs skills are available (fail-open;
    # LOADOUT_STRICT=true refuses boot on a missing required skill).
    if boot_check:
        boot_check("nemoclaw-agent")


@app.on_event("shutdown")
async def _shutdown() -> None:
    await close_pool()
