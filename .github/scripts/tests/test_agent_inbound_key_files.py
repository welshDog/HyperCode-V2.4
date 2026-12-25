"""Every agent that checks callers against HYPERCODE_API_KEY gets it from the right secret file.

Why: docker-compose.agents.yml passes `HYPERCODE_API_KEY=${API_KEY:-}`. API_KEY is blank in .env since the 2026-10
rotation, so an agent without a `HYPERCODE_API_KEY_FILE` line in docker-compose.secrets.yml starts with no key and
answers 503 to every job. Nothing shows that until someone starts it.
"""
from pathlib import Path

import pytest
import yaml

ROOT = Path(__file__).resolve().parents[3]
AGENTS = yaml.safe_load((ROOT / "docker-compose.agents.yml").read_text(encoding="utf-8"))["services"]
OVERLAY = yaml.safe_load((ROOT / "docker-compose.secrets.yml").read_text(encoding="utf-8"))

CREW_KEY = "inter_agent_key"  # sent by crew-orchestrator and by project-strategist to the specialists
MAIN_KEY = "api_key"  # sent by core and by the Discord bot

# Called by core and the bot, not by the crew.
USES_MAIN_KEY = {"nemoclaw-agent", "broski-pets-bridge"}


def _env(service):
    env = service.get("environment") or {}
    return env if isinstance(env, dict) else dict(e.partition("=")[::2] for e in env)


def _takes_blank_key(service):
    return str(_env(service).get("HYPERCODE_API_KEY", "")).startswith("${API_KEY")


NEEDS_FILE = sorted(name for name, service in AGENTS.items() if _takes_blank_key(service))


def test_the_list_is_not_empty():
    assert "qa-engineer" in NEEDS_FILE and "nemoclaw-agent" in NEEDS_FILE


@pytest.mark.parametrize("name", NEEDS_FILE)
def test_agent_reads_its_key_from_the_right_file(name):
    service = OVERLAY["services"].get(name) or {}
    secret = MAIN_KEY if name in USES_MAIN_KEY else CREW_KEY
    assert _env(service).get("HYPERCODE_API_KEY_FILE") == f"/run/secrets/{secret}"
    assert secret in (service.get("secrets") or []), "the file is named but never mounted"
    assert secret in OVERLAY["secrets"]
