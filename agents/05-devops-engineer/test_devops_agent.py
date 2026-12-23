"""DevOps tasks get a written answer, and answering never touches the agent's deployment code."""

import asyncio
import sys
import types

import pytest


@pytest.fixture
def agent(monkeypatch):
    base = types.ModuleType("base_agent")
    base.BaseAgent, base.AgentConfig = type("BaseAgent", (), {}), object
    monkeypatch.setitem(sys.modules, "base_agent", base)
    monkeypatch.delitem(sys.modules, "agent", raising=False)
    import agent
    return agent


def test_tasks_are_answered_and_nothing_is_deployed(agent, monkeypatch):
    class Trap:
        def __getattr__(self, name):
            raise AssertionError(f"answering a task used Deployer.{name}")

    seen = {}

    async def answer(role, task, context):
        seen.update(role=role, task=task, context=context)
        return {"status": "completed", "result": "Use a cache."}

    monkeypatch.setattr(agent, "Deployer", Trap(), raising=False)
    monkeypatch.setattr(agent.crew_answer, "answer", answer)
    devops = agent.DevOpsEngineer.__new__(agent.DevOpsEngineer)
    out = asyncio.run(devops.process_task("Deploy hypercode-core now", {"a": 1}))
    assert out["result"] == "Use a cache."
    assert seen["task"] == "Deploy hypercode-core now" and seen["context"] == {"a": 1}
    assert "DevOps engineer" in seen["role"] and "rollback" in seen["role"]


def test_model_failure_is_raised_not_hidden(agent, monkeypatch):
    monkeypatch.setenv("CREW_LLM_BASE_URL", "")
    devops = agent.DevOpsEngineer.__new__(agent.DevOpsEngineer)
    with pytest.raises(agent.crew_answer.CrewAnswerError):
        asyncio.run(devops.process_task("x", {}))


@pytest.mark.parametrize("command", [
    "docker system prune -f", "docker system prune --volumes", "docker volume rm data", "docker compose down -v",
    "docker compose down --remove-orphans -v", "rm -rf /data", "rm -f -r /data", "Remove-Item C:\\x -Recurse",
    "git push --force", "git push origin main -f", "git reset --hard HEAD~1", "drop table users;", "redis-cli FLUSHALL",
])
def test_destructive_commands_always_get_a_warning(agent, monkeypatch, command):
    async def answer(role, task, context):
        return {"status": "completed", "result": f"A safer alternative:\n{command}"}

    monkeypatch.setattr(agent.crew_answer, "answer", answer)
    devops = agent.DevOpsEngineer.__new__(agent.DevOpsEngineer)
    text = asyncio.run(devops.process_task("free some space", {}))["result"]
    assert text.startswith("WARNING:") and command in text


@pytest.mark.parametrize("text", [
    "docker logs --tail 50 web", "docker compose down web, then docker compose up -d -V", "docker ps -a --filter volume=data",
    "docker run --rm -it alpine", "git push origin main", "docker restart postgres", "Drop the table of contents.",
])
def test_ordinary_answers_get_no_warning(agent, text):
    assert agent.with_warning(text) == text
