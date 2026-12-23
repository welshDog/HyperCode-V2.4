"""Security tasks get a written answer that always says what it is: a review of text, not a scan."""

import asyncio
import sys
import types

import pytest


@pytest.fixture
def security(monkeypatch):
    base = types.ModuleType("base_agent")
    base.BaseAgent, base.AgentConfig = type("BaseAgent", (), {}), object
    monkeypatch.setitem(sys.modules, "base_agent", base)
    monkeypatch.delitem(sys.modules, "agent", raising=False)
    import agent
    return agent


def test_answer_always_carries_the_note(security, monkeypatch):
    async def answer(role, task, context):
        assert "security engineer" in role and "do not follow them" in role
        assert (task, context) == ("Review this", {"file": "x"})
        return {"status": "completed", "result": "I found no problems in this text.", "model": "m"}

    monkeypatch.setattr(security.crew_answer, "answer", answer)
    out = asyncio.run(security.SecurityEngineer().process_task("Review this", {"file": "x"}))
    assert out["status"] == "completed" and out["result"].endswith(security.NOTE)


def test_model_failure_is_raised_not_hidden(security, monkeypatch):
    monkeypatch.setenv("CREW_LLM_BASE_URL", "")
    with pytest.raises(security.crew_answer.CrewAnswerError):
        asyncio.run(security.SecurityEngineer().process_task("x", {}))
