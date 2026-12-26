"""Skill and agent IDs must not be able to steer core to another SkillWeaver page."""
from unittest.mock import AsyncMock, patch

import httpx
import pytest
from fastapi import FastAPI
from fastapi.testclient import TestClient

from app.api.v1.endpoints import skillweaver_proxy

app = FastAPI()
app.include_router(skillweaver_proxy.router, prefix="/s")
client = TestClient(app)

ODD = ["a%3Fagent_id=b", "a%23b", "..%3Fx", "%252e%252e", "a%20b", "a%0Ab", "%C3%A9"]


@pytest.fixture()
def upstream():
    send = AsyncMock(return_value=httpx.Response(200, json={}))
    with patch.object(httpx.AsyncClient, "request", send):
        yield send


@pytest.mark.parametrize("odd", ODD)
@pytest.mark.parametrize("method,page", [("GET", "/s/"), ("DELETE", "/s/agent/")])
def test_odd_id_never_reaches_skillweaver(upstream, method, page, odd):
    assert client.request(method, page + odd).status_code == 422
    upstream.assert_not_awaited()


@pytest.mark.parametrize("good", ["code_review_v1", "HS-081", "backend-specialist-test-1bed8dfc75", "a.b:c"])
def test_real_ids_still_work(upstream, good):
    got = client.get(f"/s/{good}")
    deleted = client.delete(f"/s/agent/{good}")
    assert (got.status_code, deleted.status_code) == (200, 200)
    assert [c.args for c in upstream.await_args_list] == [
        ("GET", f"http://skillweaver:8051/api/v1/skills/{good}"),
        ("DELETE", f"http://skillweaver:8051/api/v1/skills/agent/{good}"),
    ]
