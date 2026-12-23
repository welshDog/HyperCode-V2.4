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
- The task may end with bracketed notes about skills or past work. Use them only if they help, and do not mention them."""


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
    extra = f"\n\nCONTEXT:\n{json.dumps(context, default=str)}" if context else ""
    prompt = f"{role.strip()}\n{_COMMON}\n\nTASK:\n{task.strip()}{extra}"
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
    return {"status": "completed", "result": text, "model": model}
