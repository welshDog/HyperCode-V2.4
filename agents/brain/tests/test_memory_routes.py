"""/remember and /recall over a fake collection: auth, honest failures, relevance cut-off, no stored secrets."""
import asyncio
import sys
from pathlib import Path

import pytest
from fastapi.testclient import TestClient

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from agent import AgentConfig, BrainAgent, load_once_embedding, redact  # noqa: E402

KEY = {"X-API-Key": "k"}


class FakeCollection:
    def __init__(self):
        self.rows, self.distance, self.broken = {}, 0.1, False

    def upsert(self, documents, metadatas, ids):
        if self.broken:
            raise RuntimeError("chroma gone")
        self.rows[ids[0]] = (documents[0], metadatas[0])

    def query(self, query_texts, n_results, include):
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


def test_the_model_is_loaded_once_and_the_collection_name_is_kept(monkeypatch):
    from chromadb.utils import embedding_functions as ef
    loads = []

    class Model:
        def __init__(self):
            loads.append(1)

        def __call__(self, input):
            return [[1.0, 0.0] for _ in input]

    monkeypatch.setattr(ef, "ONNXMiniLM_L6_V2", Model)
    embed = load_once_embedding()
    for _ in range(3):
        assert len(embed(["a", "b"])) == 2
    assert len(loads) == 1
    assert embed.name() == ef.DefaultEmbeddingFunction.name()  # a different name would lock us out of saved collections


def test_starts_warm_without_waiting(brain):
    async def go():
        searched = asyncio.Event()

        async def search(query, limit, max_distance):
            await searched.wait()

        brain._search = search
        await asyncio.wait_for(brain.initialize(), 1)  # returns while the warm-up is still running
        assert not brain._warm_up.done()
        searched.set()
        await brain._warm_up

    asyncio.run(go())
