"""crew_answer: real answers, honest failures, identical copies. No network."""

import asyncio
import importlib.util
import io
import json
import time
import types
import urllib.error
from pathlib import Path

import pytest

AGENTS = Path(__file__).resolve().parents[2]
SOURCE = AGENTS / "shared" / "crew_answer.py"
_spec = importlib.util.spec_from_file_location("crew_answer_source", SOURCE)
ca = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(ca)


@pytest.fixture
def web(monkeypatch):
    """Fake proxy on a fake clock: `replies` are used in order, `sent` holds each request."""
    state = types.SimpleNamespace(replies=[], sent=[], now=0.0, each=0.0)

    def urlopen(req, timeout):
        state.sent.append((req, timeout))
        state.now += state.each
        reply = state.replies.pop(0)
        if isinstance(reply, int):
            raise urllib.error.HTTPError(req.full_url, reply, "x", {}, io.BytesIO())
        if isinstance(reply, Exception):
            raise reply
        return io.BytesIO(json.dumps(reply).encode())

    def sleep(seconds):
        state.now += seconds

    monkeypatch.setattr(ca.urllib.request, "urlopen", urlopen)
    monkeypatch.setattr(ca, "_sleep", sleep)
    monkeypatch.setattr(ca, "_clock", lambda: state.now)
    monkeypatch.setenv("CREW_LLM_BASE_URL", "http://proxy.test/")
    monkeypatch.setenv("CREW_LLM_AUTH_TOKEN", "crew-token")
    monkeypatch.setenv("CREW_LLM_MODEL", "some-model")
    monkeypatch.setenv("ANTHROPIC_API_KEY", "must-not-be-used")
    monkeypatch.delenv("CREW_ANSWER_MAX_TOKENS", raising=False)
    return state


def said(text, stop="end_turn"):
    return {"content": [{"type": "thinking", "thinking": "hmm"}, {"type": "text", "text": text}], "stop_reason": stop}


def ask(task="Why is the build slow?", context=None):
    return asyncio.run(ca.answer("You are the DevOps engineer.", task, context))


def test_answers_with_role_task_and_context(web):
    web.replies = [said("Cache the pip layer.")]
    assert ask(context={"image": "core"}) == {"status": "completed", "result": "Cache the pip layer.", "model": "some-model"}
    req, _ = web.sent[0]
    prompt = json.loads(req.data)["messages"][0]["content"]
    for part in ("You are the DevOps engineer.", "You can only write text", "Why is the build slow?", '"image": "core"'):
        assert part in prompt
    assert req.full_url == "http://proxy.test/v1/messages" and req.headers["X-api-key"] == "crew-token"
    assert "must-not-be-used" not in str(req.headers) + req.data.decode()


def test_busy_proxy_is_retried_inside_one_time_budget(web):
    web.replies, web.each = [529, 503, said("ok")], 5
    assert ask()["result"] == "ok"
    assert [t for _, t in web.sent] == [100, 92, 79]  # each attempt only gets what is left


def test_gives_up_when_retries_or_time_run_out(web):
    web.replies = [529, 529, 529, said("too late")]
    with pytest.raises(ca.CrewAnswerError, match="529"):
        ask()
    web.replies, web.each, web.sent = [529, said("too late")], 90, []
    with pytest.raises(ca.CrewAnswerError):
        ask()
    assert len(web.sent) == 1


@pytest.mark.parametrize("reply", [401, TimeoutError(), urllib.error.URLError("down"), {"content": []}, said(" "), []])
def test_no_usable_answer_is_an_error_and_is_not_retried(web, reply):
    web.replies = [reply]
    with pytest.raises(ca.CrewAnswerError):
        ask()


def test_a_cut_off_answer_says_so(web):
    web.replies = [said("Step 1", stop="max_tokens")]
    assert "cut short" in ask()["result"]


def test_no_connection_or_too_long_makes_no_call(web, monkeypatch):
    with pytest.raises(ca.CrewAnswerError, match="too long"):
        ask("x" * ca.MAX_PROMPT_CHARS)
    monkeypatch.setenv("CREW_LLM_BASE_URL", "")
    with pytest.raises(ca.CrewAnswerError, match="CREW_LLM_BASE_URL"):
        ask()
    assert web.sent == []


def test_every_copy_matches_and_is_in_its_image():
    copies = [p for p in AGENTS.glob("*/crew_answer.py") if p != SOURCE]
    assert copies
    for copy in copies:
        assert copy.read_text(encoding="utf-8") == SOURCE.read_text(encoding="utf-8"), f"{copy} differs from {SOURCE}"
        assert "crew_answer.py" in (copy.parent / "Dockerfile").read_text(encoding="utf-8")


# Made-up value, joined at run time so secret scanners do not report this file.
FAKE = "Zq7" * 9


@pytest.mark.parametrize("template", [
    'password = "{}"', "API_KEY: str = '{}'", '{{"client_secret": "{}"}}', "export DB_PASSWORD={}", "  - AUTH_TOKEN={}", "+DB_PASSWORD={}", "+    api_key: {}",
    "    jwt_secret: {}", "sk-" + "{}", "Authorization: Bearer" + " {}", "postgresql://hyper:" + "{}@postgres:5432/db",
    "{0}.abc123.{0}", "-----BEGIN PRIVATE" + " KEY-----\n{}\n-----END PRIVATE KEY-----",
])
@pytest.mark.parametrize("where", ["task", "context"])
def test_secrets_never_leave_in_the_task_or_its_context(web, template, where):
    web.replies = [said("Finding 1")]
    text = "# config\n" + template.format(FAKE) + "\nprint('x')"
    out = ask(text) if where == "task" else ask(context={"files": [{"text": text}]})
    sent = web.sent[0][0].data.decode()
    assert FAKE not in sent and "HIDDEN-SECRET" in sent
    assert "Hidden before sending" in out["result"]


@pytest.mark.parametrize("code", [
    'password = os.getenv("DB_PASSWORD")', "API_KEY=${API_KEY:-}", "token = request.headers.get('x-api-key')",
    "def check(password: str, token: str) -> bool:", "if token == expected_token:", "max_tokens = 3000", "secrets: inherit", "+tokenizers==0.22.1", "      API_KEY_FILE: /run/secrets/api_key_v2", 'SECRET_PATH = "/run/secrets/jwt_secret1"',
    "+  password: string", "    password=password", "token = settings.API_TOKEN", "+    api_key = config.api_key", "  secret: boolean",
    "postgresql://hyper:${PG_PASSWORD}@postgres/db", 'password = "${DB_PASSWORD}"', "password_hash = bcrypt.hashpw(password, salt)",
])
def test_code_that_only_uses_a_secret_is_left_readable(code):
    assert ca.hide_secrets(code) == (code, 0)


def test_a_secret_named_by_its_context_key_is_hidden(web):
    web.replies = [said("ok")]
    ask(context={"db": {"password": FAKE, "port": 5432}})
    sent = web.sent[0][0].data.decode()
    assert FAKE not in sent and "5432" in sent


@pytest.mark.parametrize("text", ["x" * 24_000, "token" * 4_800, "a-" * 12_000, "password = " * 2_000], ids=["long word", "token run", "dashes", "assignments"])
def test_hiding_is_quick_on_awkward_text(text):
    start = time.perf_counter()
    ca.hide_secrets(text)
    assert time.perf_counter() - start < 2


def test_no_note_when_nothing_was_hidden(web):
    web.replies = [said("fine")]
    assert ask()["result"] == "fine"
