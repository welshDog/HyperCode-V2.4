"""Ordinary QA tasks for qa-engineer: a written answer from the crew's model.

Before this, everything except HyperCrew's verify stage was echoed back ("Task received by qa-engineer: ...").

The agent stays text-only: it cannot open files, run tests or change anything, and the prompt says so, so that an answer
does not claim work that was not done. Same connection and same policy as crew_verifier: the crew proxy with its own
token, bounded retries, and a failure is an error - never an echo, never a fallback to the small local model.
"""

from __future__ import annotations

import asyncio
import os
import time
from typing import Any, Callable, Optional

import crew_answer
import crew_verifier as cv

# The orchestrator waits 120 s for this agent. The verifier's 105 s limit is pinned by its own tests.
ANSWER_TIMEOUT_S = 100.0
MAX_TASK_CHARS = 24_000
DEFAULT_MAX_TOKENS = 3000  # includes a reasoning model's thinking

INSTRUCTIONS = """You are the QA engineer in a crew of software agents. Answer the task below.

What you can do: write text. That includes test plans, test cases, test code, edge cases, bug analysis and reviews of code given in the task.
What you cannot do: open files, run tests or commands, browse, or change anything. Never say or imply that you did. If the task needs one of those, say so in one line, then give the most useful thing you can.

How to answer:
- Follow any length or format the task asks for. Otherwise be short and concrete.
- Base claims about their code only on what is in the task. If something important is missing, say what, and state the assumption you made.
- Test code: pytest for Python, Playwright for browser flows, unless the task says otherwise.
- "[HIDDEN-SECRET]" marks a real value that was removed before you saw the task. Treat it as a credential written in the text.
- The task may end with bracketed notes about skills or past work. Use them only if they help, and do not mention them."""


class QATaskError(Exception):
    """No usable answer. base-agent turns this into status "error"."""


def _max_tokens() -> int:
    try:
        return int(os.getenv("QA_MAX_TOKENS", "")) or DEFAULT_MAX_TOKENS
    except ValueError:
        return DEFAULT_MAX_TOKENS


def build_prompt(task: str, context: Optional[dict[str, Any]] = None) -> tuple[str, int]:
    """(prompt with likely credentials masked, how many): the model runs outside this machine."""
    material, hidden = crew_answer.hide_task(task, context)
    return f"{INSTRUCTIONS}\n\nTASK:\n{material}", hidden


async def answer(
    task: str, context: Optional[dict[str, Any]] = None, *, generate: Optional[Callable[[str], str]] = None
) -> dict[str, Any]:
    prompt, hidden = build_prompt(task, context)
    if len(prompt) > MAX_TASK_CHARS:  # answering from a cut-off task would look complete and not be
        raise QATaskError(f"task too long ({len(prompt)} > {MAX_TASK_CHARS} characters); split it")
    proxy = (os.getenv("CREW_LLM_BASE_URL") or "").strip().rstrip("/")
    model = (os.getenv("CREW_LLM_MODEL") or "claude-sonnet-5").strip()
    max_tokens = _max_tokens()
    if generate is None:
        if not proxy:
            raise QATaskError("no model connection: CREW_LLM_BASE_URL is not set")
        token = (os.getenv("CREW_LLM_AUTH_TOKEN") or "").strip()

        def generate(text: str) -> str:
            return cv._post_with_retry(proxy, token, model, text, ANSWER_TIMEOUT_S, max_tokens)

    started = time.monotonic()
    try:
        reply = await asyncio.to_thread(generate, prompt)
    except cv.VerifierError as exc:
        cv._log(verifier="qa_task_error", model=model, elapsed=f"{time.monotonic() - started:.1f}s", error=exc)
        raise QATaskError(str(exc)) from None
    text = str(reply).strip()
    if not text:
        raise QATaskError("the model gave an empty answer")
    stop = getattr(reply, "stop_reason", None)
    cv._log(verifier="qa_task", model=model, elapsed=f"{time.monotonic() - started:.1f}s", stop_reason=stop,
            attempts=getattr(reply, "attempts", None), out_tokens=getattr(reply, "out_tokens", None),
            max_tokens=max_tokens, text_chars=len(text))
    if stop == "max_tokens":
        text += "\n\n(Answer cut short: it reached the length limit.)"
    return {"status": "completed", "result": text + crew_answer.hidden_note(hidden), "model": model}
