"""A line break in request text must not be able to fake a log entry."""
import io
import logging

import pytest

from app.core import logging as app_logging


@pytest.fixture()
def log(monkeypatch):
    """The app's real logging setup in plain-text mode, writing to a string."""
    root = logging.getLogger()
    saved = root.handlers[:], root.level
    out = io.StringIO()
    monkeypatch.setattr(app_logging, "_HAS_JSON_LOGGER", False)
    monkeypatch.setattr(app_logging.sys, "stdout", out)
    app_logging.setup_logging("INFO")
    yield logging.getLogger("one-line-test"), out
    root.handlers[:], root.level = saved[0], saved[1]


FAKE = "2026-12-26T12:00:00 app INFO admin signed in"


@pytest.mark.parametrize("brk", ["\n", "\r", "\r\n", "\x0b", "\x0c", "\x85", "\u2028", "\u2029"])
def test_line_break_in_a_value_stays_on_one_line(log, brk):
    logger, out = log
    logger.info("Agent key revoked for %s", f"bob{brk}{FAKE}")
    lines = out.getvalue().splitlines()
    assert len(lines) == 1
    assert "Agent key revoked for bob\\" in lines[0]


def test_terminal_colour_codes_are_shown_not_run(log):
    logger, out = log
    logger.info("task %s", "\x1b[2Kgone")
    assert "\x1b" not in out.getvalue()


def test_line_break_in_an_error_cannot_fake_an_entry(log):
    logger, out = log
    try:
        raise ValueError(f"bad\n{FAKE}")
    except ValueError:
        logger.exception("Spawn error")
    first, *rest = out.getvalue().splitlines()
    assert first.endswith("one-line-test ERROR Spawn error")
    assert any("Traceback" in line for line in rest)
    assert all(line.startswith("  | ") for line in rest)


def test_ordinary_text_is_unchanged(log):
    logger, out = log
    logger.info("🔥 BROski$ awarded: +%d coins\tto café", 5)
    assert out.getvalue().endswith("one-line-test INFO 🔥 BROski$ awarded: +5 coins\tto café\n")
