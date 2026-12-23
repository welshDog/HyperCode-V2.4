"""Design tasks get a written answer that always says what it is: advice from text, not a check of the real system."""

import asyncio
import sys
import types

import pytest


@pytest.fixture
def architect(monkeypatch):
    base = types.ModuleType("base_agent")
    base.BaseAgent, base.AgentConfig = type("BaseAgent", (), {}), object
    monkeypatch.setitem(sys.modules, "base_agent", base)
    monkeypatch.delitem(sys.modules, "agent", raising=False)
    import agent
    return agent


def test_answer_always_carries_the_note(architect, monkeypatch):
    async def answer(role, task, context):
        assert "system architect" in role and "change nothing" in role
        assert (task, context) == ("Review this", {"file": "x"})
        return {"status": "completed", "result": "Keep one service.", "model": "m"}

    monkeypatch.setattr(architect.crew_answer, "answer", answer)
    out = asyncio.run(architect.SystemArchitect().process_task("Review this", {"file": "x"}))
    assert out["status"] == "completed" and out["result"].endswith(architect.NOTE)


def test_model_failure_is_raised_not_hidden(architect, monkeypatch):
    monkeypatch.setenv("CREW_LLM_BASE_URL", "")
    with pytest.raises(architect.crew_answer.CrewAnswerError):
        asyncio.run(architect.SystemArchitect().process_task("x", {}))
