"""The registry restarts crashed agents, but must leave alone one that was switched off on purpose."""

from __future__ import annotations

import importlib.util
import sys
from pathlib import Path
from unittest.mock import AsyncMock

import pytest

NAME = "qa-engineer"


@pytest.fixture
def registry_mod(monkeypatch):
    path = Path(__file__).resolve().parents[2] / "agents" / "agent-registry" / "agent_registry.py"
    spec = importlib.util.spec_from_file_location("hc_agent_registry_stop_mod", str(path))
    module = importlib.util.module_from_spec(spec)
    monkeypatch.setitem(sys.modules, spec.name, module)  # pydantic looks the module up by name
    spec.loader.exec_module(module)
    monkeypatch.setattr(module, "ROSTER", {NAME: {"expected": True}})
    monkeypatch.setattr(module, "redis", AsyncMock())
    monkeypatch.setattr(module, "AUTO_RESTART_ENABLED", True)
    monkeypatch.setattr(module, "RESTART_COOLDOWN_SECONDS", 0)
    monkeypatch.setattr(module, "_circuit_open", AsyncMock(return_value=False))
    monkeypatch.setattr(module, "_record_crash", AsyncMock(return_value=1))
    monkeypatch.setattr(module, "_docker_memory_mb", AsyncMock(return_value=None))
    monkeypatch.setattr(module, "_docker_restart", AsyncMock(return_value=True))
    return module


async def _run_then_exit(mod, monkeypatch, state: str, status_text: str) -> None:
    """One poll with the agent running, then two with it down (the second covers the 'still down' retry)."""
    for s, text in (("running", "Up 2 days (healthy)"), (state, status_text), (state, status_text)):
        listing = [{"Names": [f"/{NAME}"], "State": s, "Status": text}]
        monkeypatch.setattr(mod, "_docker_list_all", AsyncMock(return_value=listing))
        await mod._poll_once()


@pytest.mark.asyncio
@pytest.mark.parametrize("code", [0, 143])
async def test_agent_switched_off_on_purpose_stays_off(registry_mod, monkeypatch, code):
    await _run_then_exit(registry_mod, monkeypatch, "exited", f"Exited ({code}) 5 seconds ago")

    registry_mod._docker_restart.assert_not_awaited()
    registry_mod._record_crash.assert_not_awaited()
    registry_mod.redis.hset.assert_awaited_with(registry_mod._rkey(NAME), mapping={"status": "stopped"})


@pytest.mark.asyncio
@pytest.mark.parametrize(
    ("state", "status_text"),
    [
        ("exited", "Exited (1) 5 seconds ago"),
        ("exited", "Exited (137) 5 seconds ago"),  # out of memory
        ("exited", "Exited (139) 5 seconds ago"),  # segfault
        ("exited", "Exited"),  # no code to read: treat as a crash
        ("dead", "Dead"),
    ],
)
async def test_crashed_agent_is_still_restarted(registry_mod, monkeypatch, state, status_text):
    await _run_then_exit(registry_mod, monkeypatch, state, status_text)

    registry_mod._docker_restart.assert_awaited_with(NAME)
