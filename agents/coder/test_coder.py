import pytest
import sys
import os
from fastapi.testclient import TestClient
from unittest.mock import AsyncMock, patch

# Mock agents module for testing
sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), '..', '..')))

from agents.coder.main import CoderAgent, AgentConfig, TaskRequest

@pytest.fixture
def agent():
    config = AgentConfig(name="test-coder", port=8002)
    return CoderAgent(config)

TEST_AGENT_KEY = "test-agent-key"


@pytest.fixture
def agent_key_env(monkeypatch):
    # main.py's auth middleware reads HYPERCODE_API_KEY (or AGENT_API_KEY, or a *_FILE secret) on
    # every request, and answers 503 when none is set. Pin one known key and clear the rest so a
    # developer's shell or .env can't change the outcome.
    for name in ("HYPERCODE_API_KEY_FILE", "AGENT_API_KEY", "AGENT_API_KEY_FILE"):
        monkeypatch.delenv(name, raising=False)
    monkeypatch.setenv("HYPERCODE_API_KEY", TEST_AGENT_KEY)


@pytest.fixture
def client(agent, agent_key_env):
    with TestClient(agent.app, headers={"x-agent-key": TEST_AGENT_KEY}) as c:
        yield c


@pytest.fixture
def bare_client(agent):
    # no default key header, for the auth tests
    with TestClient(agent.app) as c:
        yield c


def test_execute_rejects_missing_key(bare_client, agent_key_env):
    response = bare_client.post("/execute", json={"id": "t-auth", "task": "x"})
    assert response.status_code == 401


def test_execute_rejects_wrong_key(bare_client, agent_key_env):
    response = bare_client.post("/execute", json={"id": "t-auth", "task": "x"}, headers={"x-agent-key": "wrong"})
    assert response.status_code == 401


def test_execute_503_when_no_key_configured(bare_client, monkeypatch):
    for name in ("HYPERCODE_API_KEY", "HYPERCODE_API_KEY_FILE", "AGENT_API_KEY", "AGENT_API_KEY_FILE"):
        monkeypatch.delenv(name, raising=False)
    response = bare_client.post("/execute", json={"id": "t-auth", "task": "x"}, headers={"x-agent-key": "anything"})
    assert response.status_code == 503


def test_health_needs_no_key(bare_client, monkeypatch):
    monkeypatch.delenv("HYPERCODE_API_KEY", raising=False)
    assert bare_client.get("/health").status_code == 200

@pytest.mark.asyncio
async def test_agent_health(client):
    response = client.get("/health")
    assert response.status_code == 200
    assert response.json() == {"status": "healthy", "agent": "test-coder"}

@pytest.mark.asyncio
async def test_execute_todo_app(client):
    payload = {
        "id": "task-123",
        "task": "Build a todo list app",
        "context": {}
    }
    response = client.post("/execute", json=payload)
    assert response.status_code == 200
    data = response.json()
    assert data["status"] == "completed"
    assert data["task_id"] == "task-123"
    assert "result" in data
    assert data["result"]["status"] == "completed"
    assert "api/routes/todos.py" in data["result"]["files_created"]
    assert data["result"]["mocked"] is True

@pytest.mark.asyncio
async def test_execute_health_metrics(client):
    payload = {
        "id": "task-456",
        "task": "Check system metrics",
    }
    response = client.post("/execute", json=payload)
    assert response.status_code == 200
    data = response.json()
    assert data["status"] == "completed"
    assert "cpu_usage" in data["result"]["metrics"]
    assert data["result"]["mocked"] is True

@pytest.mark.asyncio
async def test_execute_deploy(client):
    payload = {
        "id": "task-789",
        "task": "Deploy this docker container",
    }
    response = client.post("/execute", json=payload)
    assert response.status_code == 200
    data = response.json()
    assert data["status"] == "completed"
    assert "analysis" in data["result"]
    assert data["result"]["mocked"] is True

@pytest.mark.asyncio
async def test_execute_ollama_success(client):
    with patch("httpx.AsyncClient.post", new_callable=AsyncMock) as mock_post:
        from unittest.mock import MagicMock
        mock_response = MagicMock()
        mock_response.status_code = 200
        mock_response.json.return_value = {"response": "def test(): pass"}
        mock_post.return_value = mock_response

        payload = {
            "id": "task-999",
            "task": "Write a python function",
        }
        response = client.post("/execute", json=payload)
        assert response.status_code == 200
        data = response.json()
        assert data["status"] == "completed"
        assert data["result"]["code"] == "def test(): pass"

@pytest.mark.asyncio
async def test_execute_ollama_failure(client):
    with patch("httpx.AsyncClient.post", new_callable=AsyncMock) as mock_post:
        mock_post.side_effect = Exception("Connection refused")

        payload = {
            "id": "task-999",
            "task": "Write a python function",
        }
        response = client.post("/execute", json=payload)
        assert response.status_code == 200
        data = response.json()
        assert data["status"] == "error"
        assert "Connection refused" in data["error"]
