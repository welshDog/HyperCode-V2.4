"""Ordinary QA tasks. Pure: no network."""

import asyncio
import io
import json
import sys
import types
import urllib.error

import pytest

import crew_verifier as cv
import qa_tasks


@pytest.fixture(autouse=True)
def settings(monkeypatch):
    monkeypatch.setenv("CREW_LLM_BASE_URL", "http://proxy.test")
    monkeypatch.setenv("CREW_LLM_AUTH_TOKEN", "crew-token")
    monkeypatch.setenv("CREW_LLM_MODEL", "some-model")
    monkeypatch.setenv("ANTHROPIC_API_KEY", "must-not-be-used")
    monkeypatch.delenv("QA_MAX_TOKENS", raising=False)
    monkeypatch.setattr(cv, "_sleep", lambda s: None)


@pytest.fixture
def web(monkeypatch):
    """Fake proxy: `replies` are used in order; `sent` holds each request."""
    state = types.SimpleNamespace(replies=[], sent=[])

    def urlopen(req, timeout):
        state.sent.append((req, timeout))
        reply = state.replies.pop(0)
        if isinstance(reply, int):
            raise urllib.error.HTTPError(req.full_url, reply, "x", {}, io.BytesIO())
        if isinstance(reply, Exception):
            raise reply
        return io.BytesIO(json.dumps(reply).encode())

    monkeypatch.setattr(cv.urllib.request, "urlopen", urlopen)
    return state


def said(text, stop="end_turn"):
    return {"content": [{"type": "thinking", "thinking": "hmm"}, {"type": "text", "text": text}], "stop_reason": stop}


def ask(task="List 3 login tests", context=None):
    return asyncio.run(qa_tasks.answer(task, context))


def test_gives_the_models_answer_not_an_echo(web):
    web.replies = [said("1. Wrong password")]
    assert ask(context={"page": "/login"}) == {"status": "completed", "result": "1. Wrong password", "model": "some-model"}
    req, timeout = web.sent[0]
    prompt = json.loads(req.data)["messages"][0]["content"]
    assert "List 3 login tests" in prompt and "/login" in prompt and "cannot do" in prompt
    assert req.full_url == "http://proxy.test/v1/messages" and req.headers["X-api-key"] == "crew-token"
    assert "must-not-be-used" not in str(req.headers) + req.data.decode()
    assert timeout <= qa_tasks.ANSWER_TIMEOUT_S < 120  # the orchestrator gives up at 120 s


def test_a_busy_proxy_is_retried(web):
    web.replies = [529, said("ok")]
    assert ask()["result"] == "ok"


@pytest.mark.parametrize("reply", [401, TimeoutError(), {"content": []}, said("   ")])
def test_no_usable_answer_is_an_error(web, reply):
    web.replies = [reply]
    with pytest.raises(qa_tasks.QATaskError):
        ask()


def test_a_cut_off_answer_says_so(web):
    web.replies = [said("1. Wrong pass", stop="max_tokens")]
    assert "cut short" in ask()["result"]


def test_no_connection_or_too_long_is_an_error_without_a_call(web, monkeypatch):
    with pytest.raises(qa_tasks.QATaskError, match="too long"):
        ask("x" * (qa_tasks.MAX_TASK_CHARS + 1))
    monkeypatch.setenv("CREW_LLM_BASE_URL", "")
    with pytest.raises(qa_tasks.QATaskError, match="CREW_LLM_BASE_URL"):
        ask()
    assert web.sent == []


@pytest.mark.parametrize("value", ["", "abc", "0"])
def test_bad_token_limit_uses_the_default(monkeypatch, value):
    monkeypatch.setenv("QA_MAX_TOKENS", value)
    assert qa_tasks._max_tokens() == qa_tasks.DEFAULT_MAX_TOKENS


def test_agent_sends_verify_to_the_verifier_and_the_rest_here(monkeypatch):
    base = types.ModuleType("base_agent")
    base.BaseAgent, base.AgentConfig = type("BaseAgent", (), {}), object
    monkeypatch.setitem(sys.modules, "base_agent", base)
    monkeypatch.delitem(sys.modules, "agent", raising=False)
    import agent

    async def verify(task):
        return "verified"

    async def answer(task, context):
        return "answered"

    monkeypatch.setattr(agent.crew_verifier, "verify", verify)
    monkeypatch.setattr(agent.qa_tasks, "answer", answer)
    qa = agent.QAEngineer()
    assert asyncio.run(qa.process_task("[HyperCrew stage: verify] Goal: x", {})) == "verified"
    assert asyncio.run(qa.process_task("write me a test plan", {})) == "answered"


# Made-up value, joined at run time so secret scanners do not report this file.
FAKE = "Zq7" * 9


@pytest.mark.parametrize("task, context", [
    (f'Write tests for:\nDB_PASSWORD = "{FAKE}"', None),
    ("Write tests", {"env": {"DB_PASSWORD": FAKE}}),
    ("Write tests", {"files": [f"x: 1\nAPI_KEY={FAKE}\n"]}),
])
def test_secrets_are_hidden_before_sending(web, task, context):
    web.replies = [said("1. Test it")]
    out = ask(task, context)
    sent = web.sent[0][0].data.decode()
    assert FAKE not in sent and "HIDDEN-SECRET" in sent
    assert out["result"].startswith("1. Test it") and "Hidden before sending: 1" in out["result"]
