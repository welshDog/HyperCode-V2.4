"""A written answer from the crew's model, for crew agents whose job is advice rather than action.

SOURCE OF TRUTH: agents/shared/crew_answer.py. Each agent that uses it has an identical copy next to its agent.py, because
the published images contain only the agent's own folder. Edit it here, then copy it over; tests/test_crew_answer.py fails
if a copy differs.

Text in, text out: no tools, files, commands or network access beyond the one model call. A failure raises CrewAnswerError
(base-agent reports status "error"): never an echo of the task, never a fallback to a small local model.
Uses CREW_LLM_BASE_URL / CREW_LLM_AUTH_TOKEN / CREW_LLM_MODEL, never ANTHROPIC_API_KEY. Standard library only.
"""

from __future__ import annotations

import asyncio
import json
import logging
import os
import re
import time
import urllib.error
import urllib.request
from typing import Any, Optional

_LOG = logging.getLogger("crew-answer")

TIMEOUT_S = 100.0  # for all attempts together; the orchestrator waits 120 s for an agent
RETRYABLE_STATUS = frozenset({429, 500, 502, 503, 504, 529})
RETRY_WAITS_S = (3.0, 8.0)
MIN_ATTEMPT_S = 15.0
MAX_PROMPT_CHARS = 24_000
DEFAULT_MAX_TOKENS = 3000  # includes a reasoning model's thinking
_sleep = time.sleep
_clock = time.monotonic

_COMMON = """
You can only write text. You cannot open files, run commands, reach any system or change anything, and nobody runs your answer automatically. Never say or imply that you did something or checked something live. If the task needs that, say so in one line, then give the most useful thing you can.

How to answer:
- Follow any length or format the task asks for. Otherwise be short and concrete.
- Base claims about their system or code only on what is in the task. If something important is missing, say what, and state the assumption you made.
- Never put real-looking passwords, tokens or keys in an answer: use a placeholder.
- "[HIDDEN-SECRET]" marks a real value that was removed before you saw the task. Treat it as a credential written in the text.
- The task may end with bracketed notes about skills or past work. Use them only if they help, and do not mention them."""


# The model runs outside this machine, so text that looks like a credential is masked before it is sent. Pattern-based: it
# can miss unusual ones. Code that only refers to a secret (an env lookup, ${TOKEN}) is left alone so it can be reviewed.
MASK = "[HIDDEN-SECRET]"
_WORD = r"(?:password|passwd|passphrase|pwd|secret|token|api[_\-]?key|private[_\-]?key)[\w\-]{0,40}"
_NAME = r"[\w\-]{0,60}" + _WORD  # bounded, and only used anchored: open-ended repeats crawl on very long words
_REF = r"[${<\[]|\.{0,2}/[\w.\-]+/"  # value that points elsewhere: ${VAR}, <placeholder>, [LIST], /path/to/file
_SECRETS = [
    (re.compile(r"-----BEGIN [A-Z ]*PRIVATE KEY-----.*?(?:-----END [A-Z ]*PRIVATE KEY-----|\Z)", re.S), MASK),
    (re.compile(r"\b(?:sk|pk|rk|whsec|ghp|gho|ghs|ghu|github_pat|xox[abposr]|glpat|hf|nvapi)[-_][A-Za-z0-9_\-]{12,}"), MASK),
    (re.compile(r"\bAKIA[0-9A-Z]{16}\b"), MASK),
    (re.compile(r"\beyJ[A-Za-z0-9_\-]{8,}\.[A-Za-z0-9_\-]{8,}\.[A-Za-z0-9_\-]+"), MASK),
    (re.compile(r"\b[\w\-]{23,30}\.[\w\-]{6}\.[\w\-]{27,}"), MASK),  # Discord bot token
    (re.compile(r"(?i)\b(bearer\s+)[A-Za-z0-9._\-]{12,}"), r"\g<1>" + MASK),
    (re.compile(r"(://[^\s:/@]*:)(?![${<\[])[^\s@/]+(?=@)"), r"\g<1>" + MASK),
    # name = "value", "name": "value" (also with escaped quotes)
    (re.compile(r"(?i)(" + _WORD + r"\\?[\"']?\s*(?::\s*\w+\s*)?[:=]\s*\\?([\"']))(?!" + _REF + r")[^\"'\\\n]{4,}(?=\\?\2)"), r"\g<1>" + MASK),
    # NAME=value on a line of its own (.env, also in a diff): any value
    (re.compile(r"(?m)^([ \t+\-]*(?:export\s+)?(?=[A-Z0-9_]+=)(?i:" + _NAME + r")=)(?!" + _REF + r"|[\"'])[^\s\"'(){}\[\],;]{6,}[ \t]*$"), r"\g<1>" + MASK),
    # name: value or name = value (YAML, ini): not when the value is just a word, which is usually a type or a variable
    (re.compile(r"(?im)^([ \t+\-]*" + _NAME + r"\s*[:=][ \t]*)(?!" + _REF + r"|[=\"']|[a-z_.\-]+[ \t]*$)[^\s\"'(){}\[\],;]{6,}[ \t]*$"), r"\g<1>" + MASK),
]


def hide_secrets(text: str) -> tuple[str, int]:
    """(text with likely credentials masked, how many)."""
    total = 0
    for pattern, replacement in _SECRETS:
        text, n = pattern.subn(replacement, text)
        total += n
    return text, total


def _hide_in(value: Any) -> tuple[Any, int]:
    """hide_secrets for nested context. Done before JSON encoding, which escapes the line breaks and quotes it relies on."""
    if isinstance(value, str):
        return hide_secrets(value)
    if isinstance(value, dict):
        out, total = {}, 0
        for key, item in value.items():
            if isinstance(item, str) and len(item) >= 4 and re.fullmatch(_NAME, str(key), re.I):
                out[key], n = MASK, 1
            else:
                out[key], n = _hide_in(item)
            total += n
        return out, total
    if isinstance(value, (list, tuple)):
        pairs = [_hide_in(item) for item in value]
        return [p[0] for p in pairs], sum(p[1] for p in pairs)
    return value, 0


def hide_task(task: str, context: Optional[dict[str, Any]] = None) -> tuple[str, int]:
    """(the task and its context as one text with likely credentials masked, how many)."""
    material, hidden = hide_secrets(task.strip())
    if context:
        safe, n = _hide_in(context)
        material += f"\n\nCONTEXT:\n{json.dumps(safe, default=str)}"
        hidden += n
    return material, hidden


def hidden_note(hidden: int) -> str:
    if not hidden:
        return ""
    return (f"\n\n(Hidden before sending: {hidden} value(s) that looked like a password or key. "
            "If any is real, change it and keep it out of code and messages.)")


class CrewAnswerError(Exception):
    """No usable answer."""


def _max_tokens() -> int:
    try:
        return int(os.getenv("CREW_ANSWER_MAX_TOKENS", "")) or DEFAULT_MAX_TOKENS
    except ValueError:
        return DEFAULT_MAX_TOKENS


def _call(url: str, body: bytes, headers: dict[str, str]) -> Any:
    deadline = _clock() + TIMEOUT_S
    for wait in (*RETRY_WAITS_S, None):
        try:
            with urllib.request.urlopen(urllib.request.Request(url, body, headers), timeout=deadline - _clock()) as resp:
                return json.loads(resp.read())
        except urllib.error.HTTPError as exc:
            if exc.code not in RETRYABLE_STATUS or wait is None or deadline - _clock() - wait < MIN_ATTEMPT_S:
                raise CrewAnswerError(f"model proxy error: HTTP {exc.code}") from None
        except (OSError, ValueError) as exc:  # URLError and timeouts are OSErrors; bad JSON is a ValueError
            raise CrewAnswerError(f"model proxy unreachable ({type(exc).__name__})") from None
        _sleep(wait)


async def answer(role: str, task: str, context: Optional[dict[str, Any]] = None) -> dict[str, Any]:
    """`role` is the agent's own instructions. Returns base-agent's result dict."""
    material, hidden = hide_task(task, context)
    prompt = f"{role.strip()}\n{_COMMON}\n\nTASK:\n{material}"
    if len(prompt) > MAX_PROMPT_CHARS:  # an answer to a cut-off task would look complete and not be
        raise CrewAnswerError(f"task too long ({len(prompt)} > {MAX_PROMPT_CHARS} characters); split it")
    base = (os.getenv("CREW_LLM_BASE_URL") or "").strip().rstrip("/")
    if not base:
        raise CrewAnswerError("no model connection: CREW_LLM_BASE_URL is not set")
    model = (os.getenv("CREW_LLM_MODEL") or "claude-sonnet-5").strip()
    token = (os.getenv("CREW_LLM_AUTH_TOKEN") or "").strip()
    headers = {"Content-Type": "application/json", "anthropic-version": "2023-06-01"}
    if token:
        headers.update({"x-api-key": token, "Authorization": f"Bearer {token}"})
    body = json.dumps({"model": model, "max_tokens": _max_tokens(), "temperature": 0,
                       "messages": [{"role": "user", "content": prompt}]}).encode()

    started = _clock()
    data = await asyncio.to_thread(_call, f"{base}/v1/messages", body, headers)
    data = data if isinstance(data, dict) else {}
    blocks = data.get("content") if isinstance(data.get("content"), list) else []
    text = "".join(b["text"] for b in blocks
                   if isinstance(b, dict) and b.get("type") == "text" and isinstance(b.get("text"), str)).strip()
    stop = data.get("stop_reason")
    if not text:
        raise CrewAnswerError(f"the model gave no answer (stop_reason={str(stop)[:30]})")
    _LOG.info("crew_answer model=%s elapsed=%.1fs stop=%s chars=%d", model, _clock() - started, str(stop)[:30], len(text))
    if stop == "max_tokens":
        text += "\n\n(Answer cut short: it reached the length limit.)"
    return {"status": "completed", "result": text + hidden_note(hidden), "model": model}
