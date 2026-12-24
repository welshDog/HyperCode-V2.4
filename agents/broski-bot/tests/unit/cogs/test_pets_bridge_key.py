"""The pets cog must find the bridge key in the mounted secret file when the env var is blank.

API_KEY moved from the env to a secret file, so compose now passes PETS_BRIDGE_API_KEY as "". The cog
only read the env var, sent no key, and the bridge answered 401 to the daily feed and every /pet command.
"""
import asyncio

import httpx
import pytest

from cogs import pets


@pytest.fixture
def key_file(tmp_path, monkeypatch):
    path = tmp_path / "api_key"
    path.write_text("from-file\n", encoding="utf-8")
    monkeypatch.setenv("BOT_API_KEY_FILE", str(path))
    return path


@pytest.mark.parametrize("blank", [None, "", "  "])
def test_blank_env_falls_back_to_the_secret_file(key_file, monkeypatch, blank):
    if blank is None:
        monkeypatch.delenv("PETS_BRIDGE_API_KEY", raising=False)
    else:
        monkeypatch.setenv("PETS_BRIDGE_API_KEY", blank)
    assert pets._bridge_key() == "from-file"


def test_env_value_wins_when_set(key_file, monkeypatch):
    monkeypatch.setenv("PETS_BRIDGE_API_KEY", "from-env")
    assert pets._bridge_key() == "from-env"


def test_missing_file_gives_an_empty_key(tmp_path, monkeypatch):
    monkeypatch.delenv("PETS_BRIDGE_API_KEY", raising=False)
    monkeypatch.setenv("BOT_API_KEY_FILE", str(tmp_path / "nope"))
    assert pets._bridge_key() == ""


def test_the_request_carries_the_key(key_file, monkeypatch):
    monkeypatch.setenv("PETS_BRIDGE_API_KEY", "")
    seen = {}

    def bridge(request):
        seen["key"] = request.headers.get("X-API-Key")
        return httpx.Response(200, json=[])

    real_client = httpx.AsyncClient
    monkeypatch.setattr(
        pets.httpx, "AsyncClient", lambda **kw: real_client(transport=httpx.MockTransport(bridge), **kw)
    )
    assert asyncio.run(pets._bridge("GET", "/leaderboard")) == (200, [])
    assert seen["key"] == "from-file"
