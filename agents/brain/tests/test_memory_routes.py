"""/remember and /recall over a fake collection: auth, honest failures, relevance cut-off, no stored secrets."""
import asyncio
import sys
import types
from pathlib import Path

import pytest
from fastapi.testclient import TestClient

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from agent import AgentConfig, BrainAgent, TextModel, redact  # noqa: E402

KEY = {"X-API-Key": "k"}


class FakeCollection:
    def __init__(self):
        self.rows, self.distance, self.broken = {}, 0.1, False

    # No defaults: Chroma must be given vectors. From text alone it loads its own model again on every call.
    def upsert(self, documents, embeddings, metadatas, ids):
        if self.broken:
            raise RuntimeError("chroma gone")
        self.rows[ids[0]] = (documents[0], metadatas[0])

    def query(self, query_embeddings, n_results, include):
        if self.broken:
            raise RuntimeError("chroma gone")
        rows = list(self.rows.values())[:n_results]
        return {"documents": [[r[0] for r in rows]], "metadatas": [[r[1] for r in rows]],
                "distances": [[self.distance] * len(rows)]}


@pytest.fixture
def brain(monkeypatch):
    monkeypatch.setenv("HYPERCODE_API_KEY", "k")
    monkeypatch.delenv("HYPERCODE_API_KEY_FILE", raising=False)
    agent = BrainAgent(AgentConfig())
    agent._collection = FakeCollection()
    agent._text_model = lambda text: [1.0, 0.0]
    return agent


@pytest.fixture
def http(brain):
    return TestClient(brain.app)  # not used as a context manager: startup would connect to Redis


def test_store_then_find(http):
    body = {"task": "slow query", "response": "add an index", "source": "qa-engineer", "key": "t1:qa"}
    assert http.post("/remember", json=body, headers=KEY).json() == {"status": "stored"}
    found = http.post("/recall", json={"query": "query is slow"}, headers=KEY).json()["memories"]
    assert found == [{"text": "TASK: slow query\nRESPONSE: add an index", "source": "qa-engineer", "distance": 0.1}]


def test_same_key_replaces(http, brain):
    for response in ("first", "second"):
        http.post("/remember", json={"task": "t", "response": response, "key": "same"}, headers=KEY)
    assert [doc for doc, _ in brain._collection.rows.values()] == ["TASK: t\nRESPONSE: second"]


def test_unrelated_entries_are_left_out(http, brain):
    http.post("/remember", json={"task": "t", "response": "r"}, headers=KEY)
    brain._collection.distance = 0.9
    assert http.post("/recall", json={"query": "q"}, headers=KEY).json()["memories"] == []


@pytest.mark.parametrize("path,body", [("/remember", {"task": "t", "response": "r"}), ("/recall", {"query": "q"})])
def test_key_needed_and_failures_are_reported(http, brain, path, body):
    assert http.post(path, json=body).status_code == 401
    assert http.post(path, json=body, headers={"X-API-Key": "wrong"}).status_code == 401
    brain._collection.broken = True
    assert http.post(path, json=body, headers=KEY).status_code == 503


# Made-up value, joined at run time so secret scanners do not report this file.
FAKE = "Zq7" * 8


@pytest.mark.parametrize("template", [
    "OPENAI_API_KEY={}",
    '{{"password": "{}"}}',
    "use sk-" + "{} now",
    "ghp" + "_{}",
    "eyJ" + "{0}.{0}.{0}",
    "Authorization: Bearer" + " {}",
    "postgresql://hyper:" + "{}@postgres:5432/db",
    "-----BEGIN PRIVATE" + " KEY-----\n{}\n-----END PRIVATE KEY-----",
])
def test_credentials_are_masked_before_saving(http, brain, template):
    http.post("/remember", json={"task": "t", "response": template.format(FAKE)}, headers=KEY)
    (stored, _), = brain._collection.rows.values()
    assert FAKE not in stored and "[REDACTED]" in stored


def test_ordinary_text_is_untouched():
    text = "TASK: count tokens per request\nRESPONSE: 512 tokens; see https://example.com/a:b and rotate the key"
    assert redact(text) == text


def test_the_model_is_loaded_once_for_many_calls(brain, monkeypatch):
    from chromadb.utils import embedding_functions as ef
    loads = []
    batches, unpadded = [], []

    class Model:
        def __init__(self):
            loads.append(1)
            self.tokenizer = types.SimpleNamespace(no_padding=lambda: unpadded.append(len(batches)))

        def __call__(self, input):
            batches.append(len(input))
            return [[1.0, 0.0] for _ in input]

    monkeypatch.setattr(ef, "ONNXMiniLM_L6_V2", Model)
    brain._text_model = None
    for _ in range(3):
        assert brain._vector("a") == [1.0, 0.0]
    assert isinstance(brain._text_model, TextModel) and len(loads) == 1
    assert batches == [1, 1, 1] and unpadded == [1]  # padding off once, after the first call


def test_starts_warm_without_waiting(brain):
    async def go():
        never = asyncio.Event()

        async def search(query, limit, max_distance):
            await never.wait()

        brain._search = search
        await asyncio.wait_for(brain.initialize(), 1)  # returns while the warm-up is still running
        assert not brain._warm_up.done()
        brain._warm_up.cancel()

    asyncio.run(go())


def test_keeps_searching_even_after_a_failed_round(brain, monkeypatch):
    agent = sys.modules[type(brain).__module__]
    monkeypatch.setattr(agent, "keep_warm_seconds", lambda: 0.01)

    async def go():
        rounds, enough = [], asyncio.Event()

        async def search(query, limit, max_distance):
            rounds.append(query)
            if len(rounds) == 1:
                raise RuntimeError("chroma away")
            if len(rounds) == 3:
                enough.set()

        brain._search = search
        await brain.initialize()
        await asyncio.wait_for(enough.wait(), 5)
        brain._warm_up.cancel()

    asyncio.run(go())


def test_off_means_one_warm_up_only(brain, monkeypatch):
    monkeypatch.setenv("BRAIN_KEEP_WARM_SECONDS", "0")

    async def go():
        rounds = []

        async def search(query, limit, max_distance):
            rounds.append(query)

        brain._search = search
        await brain.initialize()
        await asyncio.wait_for(brain._warm_up, 5)
        assert len(rounds) == 1

    asyncio.run(go())


@pytest.mark.parametrize("value, seconds", [("", 240), ("600", 600), ("0", 0), ("-5", 0), ("1", 30), ("soon", 240), ("nan", 0)])
def test_keep_warm_setting(brain, monkeypatch, value, seconds):
    monkeypatch.setenv("BRAIN_KEEP_WARM_SECONDS", value)
    assert sys.modules[type(brain).__module__].keep_warm_seconds() == seconds
