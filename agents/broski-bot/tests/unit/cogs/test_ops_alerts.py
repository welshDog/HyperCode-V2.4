"""One slow health check must not raise a false alarm in #ops-alerts; a real outage still must."""
import asyncio
import logging

import httpx
import pytest

from cogs import ops_alerts

HEALTHY = {"status": "healthy", "checks": {}}
DEGRADED = {"status": "degraded", "checks": {"redis": {"status": "error"}}}


class Channel:
    name = "ops-alerts"

    def __init__(self, fail=False):
        self.titles, self.fail = [], fail

    async def send(self, embed):
        if self.fail:
            raise RuntimeError("discord said no")
        self.titles.append(embed.title)


class Bot:
    def __init__(self, channel):
        self.guilds = [type("Guild", (), {"text_channels": [channel]})()]


@pytest.fixture
def poll(monkeypatch):
    """poll(answers, channel) runs the cog's poll until every scripted answer is used."""
    monkeypatch.setattr(ops_alerts, "RETRY_SECONDS", 0, raising=False)
    monkeypatch.setattr(ops_alerts.OpsAlerts.health_poll, "start", lambda *a, **k: None)
    real_client = httpx.AsyncClient

    def run(answers, channel=None, polls=None):
        channel = channel or Channel()
        left = list(answers)

        def core(request):
            answer = left.pop(0)
            if isinstance(answer, Exception):
                raise answer
            return httpx.Response(200, json=answer)

        monkeypatch.setattr(
            ops_alerts.httpx, "AsyncClient", lambda **kw: real_client(transport=httpx.MockTransport(core), **kw)
        )

        async def go():
            cog = ops_alerts.OpsAlerts(Bot(channel))
            done = 0
            while left if polls is None else done < polls:
                await cog.health_poll.coro(cog)
                done += 1
            return cog

        return asyncio.run(go()), channel.titles

    return run


def slow():
    return httpx.ReadTimeout("")


def test_one_slow_answer_raises_no_alarm(poll):
    cog, titles = poll([slow(), HEALTHY, HEALTHY])
    assert titles == []
    assert cog.last_status == "healthy"


def test_a_real_outage_alerts_once_and_so_does_recovery(poll):
    _, titles = poll([slow(), slow(), slow(), slow(), HEALTHY])
    assert len(titles) == 2
    assert "UNREACHABLE" in titles[0] and "HEALTHY" in titles[1]


def test_degraded_alerts_straight_away(poll):
    _, titles = poll([DEGRADED])
    assert len(titles) == 1 and "DEGRADED" in titles[0]


def test_the_log_names_the_error(poll, caplog):
    with caplog.at_level(logging.WARNING):
        poll([slow(), HEALTHY])
    assert "ReadTimeout" in caplog.text


def test_a_failed_post_is_retried_next_poll_and_does_not_stop_the_loop(poll):
    cog, _ = poll([DEGRADED], Channel(fail=True), polls=1)
    assert cog.last_status == "healthy"
