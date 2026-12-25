"""The daily feed must catch up when the bot starts late, retry when it fails, and tell someone if it keeps failing."""
import asyncio
from datetime import datetime, timezone

import pytest

from cogs import pets

ROSTER = [{"discord_id": "1", "name": "Nimble Wolf"}]
FED = (200, {"fed": True})
ALREADY_FED = (200, {"fed": False, "duplicate": True, "graph_updated": "2026-12-24"})
OLD_GRAPH = (200, {"fed": False, "duplicate": True, "graph_updated": "2026-12-23"})


class Channel:
    name = "ops-alerts"

    def __init__(self):
        self.sent = []

    async def send(self, text):
        self.sent.append(text)


@pytest.fixture
def day(monkeypatch):
    """day({hour: (roster_reply, feed_reply)}) ticks the loop at those hours; returns (feed hours, alerts)."""
    monkeypatch.setattr(pets, "_AUTOFEED_HOUR", 7)
    monkeypatch.setattr(pets, "_owner_id", lambda: 0)

    def run(hours, date=24, cog=None):
        channel = Channel()
        bot = type("Bot", (), {"guilds": [type("G", (), {"text_channels": [channel]})()]})()
        cog = cog or pets.Pets(bot)
        cog.bot = bot
        fed_at = []

        async def go():
            for hour, (roster, feed) in hours.items():

                class Clock(datetime):
                    @classmethod
                    def now(cls, tz=None):
                        return datetime(2026, 12, date, hour, 5, tzinfo=timezone.utc)

                async def bridge(method, path, json_body=None):
                    if path == "/leaderboard":
                        return roster
                    fed_at.append(hour)
                    return feed

                monkeypatch.setattr(pets, "datetime", Clock)
                monkeypatch.setattr(pets, "_bridge", bridge)
                await pets.Pets.autofeed_loop.coro(cog)

        asyncio.run(go())
        run.cog = cog
        return fed_at, channel.sent

    return run


OK = ((200, ROSTER), FED)
REFUSED = ((401, {}), FED)
NO_GRAPH = ((200, ROSTER), (503, {"detail": "Brain graph unavailable"}))


def test_feeds_once_a_day_and_not_before_seven(day):
    assert day({6: OK, 7: OK, 8: OK, 9: OK}) == ([7], [])


def test_catches_up_when_the_laptop_was_off_at_seven(day):
    assert day({11: OK, 12: OK}) == ([11], [])


def test_already_fed_counts_as_done(day):
    assert day({11: ((200, ROSTER), ALREADY_FED), 12: OK}) == ([11], [])


def test_waits_for_todays_brain_graph_instead_of_skipping_the_day(day):
    """Laptop asleep overnight: the bot can wake before the graph refreshes, so the bridge still has yesterday's."""
    too_early = ((200, ROSTER), OLD_GRAPH)
    assert day({7: too_early, 8: too_early, 9: OK, 10: OK}) == ([7, 8, 9], [])


def test_one_pet_waiting_keeps_the_day_open_for_all(day):
    two = [*ROSTER, {"discord_id": "2", "name": "Second Pet"}]
    fed_at, alerts = day({7: ((200, two), OLD_GRAPH), 8: ((200, two), ALREADY_FED), 9: OK})
    assert fed_at == [7, 7, 8, 8] and alerts == []


def test_a_bridge_that_sends_no_graph_date_counts_as_done(day):
    no_date = (200, {"fed": False, "duplicate": True})
    assert day({7: ((200, ROSTER), no_date), 8: OK}) == ([7], [])


def test_one_failure_retries_quietly(day):
    assert day({7: REFUSED, 8: OK, 9: OK}) == ([8], [])


def test_a_failed_feed_is_retried_too(day):
    assert day({7: NO_GRAPH, 8: OK, 9: OK}) == ([7, 8], [])


def test_two_failures_alert_once_a_day_and_say_why(day):
    fed_at, alerts = day({7: REFUSED, 8: REFUSED, 9: REFUSED, 10: REFUSED})
    assert fed_at == [] and len(alerts) == 1
    assert "401" in alerts[0]


def test_the_next_day_starts_fresh(day):
    day({7: REFUSED, 8: REFUSED})
    fed_at, alerts = day({7: REFUSED, 8: OK}, date=25, cog=day.cog)
    assert fed_at == [8] and alerts == []


def test_a_broken_discord_does_not_stop_the_loop(day, monkeypatch):
    async def boom(self, text):
        raise RuntimeError("discord said no")

    monkeypatch.setattr(Channel, "send", boom)
    fed_at, _ = day({7: REFUSED, 8: REFUSED, 9: OK})
    assert fed_at == [9]
