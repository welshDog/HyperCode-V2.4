"""A skill ID must not be able to steer the server to another page of the skills API."""
import asyncio
from unittest.mock import AsyncMock, patch

import httpx
import pytest

import hyper_mcp_server as srv


def _run(call):
    get = AsyncMock(return_value=httpx.Response(200, json={"content": "body"}))
    with patch.object(httpx.AsyncClient, "get", get):
        return asyncio.run(call()), get


@pytest.mark.parametrize("odd", ["../admin", "a?b=c", "a#b", "..", "a/b", "%2e%2e", "", None, 5])
def test_odd_id_is_never_fetched(odd):
    text, get = _run(lambda: srv._run_tool("hyper_skill_agent", {"skill_id": odd}))
    assert text == "Skill not found"
    get.assert_not_awaited()
    _, get = _run(lambda: srv._read_skill(odd))
    get.assert_not_awaited()


def test_real_id_is_fetched():
    text, get = _run(lambda: srv._run_tool("hyper_skill_agent", {"skill_id": "HS-081"}))
    assert text == "body"
    assert get.await_args.args[0].endswith("/skill/HS-081")
    result, _ = _run(lambda: srv._read_skill("HS-081"))
    assert result["text"] == "body"
