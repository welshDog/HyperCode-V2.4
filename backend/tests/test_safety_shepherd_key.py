"""Core must show Safety Shepherd the key it accepts, and say so plainly when that key is refused."""

from __future__ import annotations

import asyncio
from pathlib import Path

import httpx
import pytest
import yaml

import app.agents.hyperflow_runner as runner_mod
from app.agents.hyperflow.schema import FlowDefinition

SHARED = "shared-test-key"
OWN = "core-own-test-key"


@pytest.fixture(autouse=True)
def own_key(monkeypatch):
    monkeypatch.setattr(runner_mod.settings, "API_KEY", OWN)
    monkeypatch.delenv("SAFETY_SHEPHERD_API_KEY_FILE", raising=False)


@pytest.fixture
def shared_key_file(monkeypatch, tmp_path):
    path = tmp_path / "inter_agent_key"
    path.write_text(SHARED + "\n", encoding="utf-8")
    monkeypatch.setenv("SAFETY_SHEPHERD_API_KEY_FILE", str(path))
    return path


def _runner(**params):
    flow = FlowDefinition.model_validate({
        "name": "t", "entry": "step",
        "nodes": [{"id": "step", "type": "agent_role", "agent": "coder-agent", "params": params}],
    })
    runner = runner_mod.HyperFlowRunner(flow, "run-1")
    runner.events = []

    async def _emit(node, status, payload, *_a, **_k):
        runner.events.append((status, payload))

    runner._emit = _emit
    return runner, flow.nodes[0]


def _shepherd(monkeypatch, handler):
    real = httpx.AsyncClient
    monkeypatch.setattr(
        runner_mod.httpx, "AsyncClient", lambda **kw: real(transport=httpx.MockTransport(handler), **kw)
    )


def _only_accepts_shared(request):
    if request.headers.get("x-agent-key") != SHARED:
        return httpx.Response(401, json={"detail": "Invalid or missing API key"})
    return httpx.Response(200, json={"decision": "ALLOW"})


def test_shared_key_file_wins_over_cores_own_key(shared_key_file):
    assert runner_mod._safety_key() == SHARED


def test_without_the_file_setting_core_uses_its_own_key():
    assert runner_mod._safety_key() == OWN


@pytest.mark.parametrize("content", [None, "  \n"])
def test_missing_or_empty_file_falls_back(shared_key_file, content):
    shared_key_file.unlink()
    if content is not None:
        shared_key_file.write_text(content, encoding="utf-8")
    assert runner_mod._safety_key() == OWN


def test_shepherd_accepts_the_shared_key(monkeypatch, shared_key_file):
    monkeypatch.setenv("SAFETY_SHEPHERD_MODE", "monitor")
    _shepherd(monkeypatch, _only_accepts_shared)
    runner, node = _runner(safety_unreachable="block")
    asyncio.run(runner._safety_gate(node))
    assert [status for status, _ in runner.events] == ["safety_allow"]


def test_a_refused_key_blocks_and_is_not_called_unreachable(monkeypatch):
    monkeypatch.setenv("SAFETY_SHEPHERD_MODE", "monitor")
    _shepherd(monkeypatch, _only_accepts_shared)
    runner, node = _runner(safety_unreachable="block")
    with pytest.raises(RuntimeError) as err:
        asyncio.run(runner._safety_gate(node))
    assert "refused core's key (HTTP 401)" in str(err.value) and "fail closed" in str(err.value)
    assert "unreachable" not in str(err.value)
    assert "refused" in runner.events[-1][1]["reason"]


def test_a_shepherd_that_is_down_is_still_called_unreachable(monkeypatch):
    monkeypatch.setenv("SAFETY_SHEPHERD_MODE", "monitor")

    def _down(request):
        raise httpx.ConnectError("down", request=request)

    _shepherd(monkeypatch, _down)
    runner, node = _runner(safety_unreachable="block")
    with pytest.raises(RuntimeError, match="unreachable: blocked"):
        asyncio.run(runner._safety_gate(node))


def test_compose_gives_core_the_same_key_shepherd_checks():
    text = (Path(__file__).resolve().parents[2] / "docker-compose.secrets.yml").read_text(encoding="utf-8")
    services = yaml.safe_load(text)["services"]
    core, shepherd = services["hypercode-core"], services["safety-shepherd"]
    assert core["environment"]["SAFETY_SHEPHERD_API_KEY_FILE"] == shepherd["environment"]["HYPERCODE_API_KEY_FILE"]
    assert "inter_agent_key" in core["secrets"]
