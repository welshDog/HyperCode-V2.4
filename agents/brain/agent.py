"""
Brain Agent for HyperCode V2.4
Swarm memory: semantic recall + storage over ChromaDB. Other agents' completed
tasks get stored here as they happen; future tasks can query this agent for
relevant prior context before acting. Responses respect ADHD_MODE/DYSLEXIA_MODE
(short, chunked, bulleted output) when either is set.

Not the same thing as hyper-brain (docker-compose.brain.yml) — that's the
Obsidian-vault knowledge system. This is the crew-orchestrator-integrated
short-term/working memory for the agent swarm itself, backed by the `chroma`
service already provisioned in docker-compose.observability.yml.
"""
import asyncio
import os
import re
import sys
from typing import Any, Dict, List, Optional

from fastapi import HTTPException
from pydantic import BaseModel, Field

sys.path.append("/app")
from base_agent import BaseAgent, AgentConfig

# Stored text is shown to other agents later, so anything that looks like a credential is masked before it is saved.
_SECRET_PATTERNS = [
    (re.compile(r"-----BEGIN [A-Z ]*PRIVATE KEY-----.*?(?:-----END [A-Z ]*PRIVATE KEY-----|\Z)", re.S), "[REDACTED]"),
    (re.compile(r"\b(?:sk|pk|rk|whsec|ghp|gho|ghs|ghu|github_pat|xox[abposr]|glpat|hf|nvapi)[-_][A-Za-z0-9_\-]{12,}"), "[REDACTED]"),
    (re.compile(r"\bAKIA[0-9A-Z]{16}\b"), "[REDACTED]"),
    (re.compile(r"\beyJ[A-Za-z0-9_\-]{8,}\.[A-Za-z0-9_\-]{8,}\.[A-Za-z0-9_\-]+"), "[REDACTED]"),
    (re.compile(r"(?i)\b(bearer\s+)[A-Za-z0-9._\-]{12,}"), r"\1[REDACTED]"),
    (re.compile(r"(://[^\s:/@]*:)[^\s@/]+@"), r"\1[REDACTED]@"),
    (re.compile(r"(?i)([A-Z0-9_\-]*(?:password|passwd|passphrase|secret|token|api[_\-]?key)[\"']?\s*[:=]\s*[\"']?)[^\s\"',;]{6,}"),
     r"\1[REDACTED]"),
]


def redact(text: str) -> str:
    for pattern, replacement in _SECRET_PATTERNS:
        text = pattern.sub(replacement, text)
    return text


def load_once_embedding():
    """chromadb's default embedding, but with the model kept in memory.

    DefaultEmbeddingFunction builds a new ONNX session on every call. That was almost the whole time of a lookup (Chroma
    itself answers in ~0.03 s), and after an idle spell the file came from disk again: 11 s, past the crew's 4 s limit.
    A subclass, so the name saved with the collection stays "default" and existing collections still open.
    """
    from chromadb.utils import embedding_functions

    class LoadOnce(embedding_functions.DefaultEmbeddingFunction):
        def __init__(self) -> None:
            super().__init__()
            self._model = embedding_functions.ONNXMiniLM_L6_V2()

        def __call__(self, input):
            return self._model(input)

    return LoadOnce()


class RememberRequest(BaseModel):
    task: str = Field(min_length=1, max_length=20_000)
    response: str = Field(min_length=1, max_length=20_000)
    source: str = Field(default="unknown", max_length=100)
    # Same key again = replace, so a retried call does not store the memory twice.
    key: Optional[str] = Field(default=None, min_length=1, max_length=300)


class RecallRequest(BaseModel):
    query: str = Field(min_length=1, max_length=20_000)
    limit: int = Field(default=3, ge=1, le=10)
    # Cosine distance: 0 = same meaning. Without a cut-off the search returns its nearest entries however unrelated.
    max_distance: float = Field(default=0.6, ge=0, le=2)


class BrainAgent(BaseAgent):
    def __init__(self, config: AgentConfig):
        super().__init__(config)
        self.role = "Swarm Memory"
        self._chroma_host = os.getenv("CHROMA_HOST", "chroma")
        self._chroma_port = int(os.getenv("CHROMA_PORT", "8000"))
        self._adhd_mode = os.getenv("ADHD_MODE", "false").lower() == "true"
        self._dyslexia_mode = os.getenv("DYSLEXIA_MODE", "false").lower() == "true"
        self._collection_name = "hypercode_swarm_memory"
        self._chroma_client = None
        self._collection = None
        self._setup_memory_routes()

    async def initialize(self) -> None:
        # In the background, so /health answers at once. Failures are logged by _search and retried on first use.
        self._warm_up = asyncio.create_task(self._search("warm up", 1, 0))

    def _setup_memory_routes(self) -> None:
        """Plain store/search for other agents: no LLM call. The base class's key check covers both routes."""

        @self.app.post("/remember")
        async def remember(req: RememberRequest) -> Dict[str, Any]:
            if not await self._remember(req.task, req.response, source=req.source, key=req.key):
                raise HTTPException(status_code=503, detail="Memory store unavailable")
            return {"status": "stored"}

        @self.app.post("/recall")
        async def recall(req: RecallRequest) -> Dict[str, Any]:
            memories = await self._search(req.query, req.limit, req.max_distance)
            if memories is None:
                raise HTTPException(status_code=503, detail="Memory store unavailable")
            return {"status": "ok", "memories": memories}

    def build_system_prompt(self) -> str:
        style_rules = ""
        if self._adhd_mode or self._dyslexia_mode:
            style_rules = """
STYLE (ADHD_MODE/DYSLEXIA_MODE active):
- Short sentences, bullet points, no walls of text.
- Bold the key term in each bullet.
- Chunk output into small sections with clear headers.
"""
        return f"""You are {self.config.name} ({self.config.role}) in the HyperCode agent swarm.

RESPONSIBILITIES:
- Recall relevant prior swarm activity (from the MEMORY SNAPSHOT below) when answering
- Never invent memory that isn't in the snapshot — say "no relevant memory found" if empty
- Keep answers grounded and short
{style_rules}"""

    async def process_task(self, task: str, context: Dict[str, Any], requires_approval: bool = False) -> Any:
        memory_snapshot = await self._recall(task)

        system = self.build_system_prompt()
        user = f"""TASK:
{task}

CONTEXT:
{context or {}}

MEMORY SNAPSHOT (semantic recall, may be empty):
{memory_snapshot}
"""
        response = await self._llm_text(system=system, user=user)
        await self._remember(task, response)
        return response

    async def _get_collection(self):
        if self._collection is not None:
            return self._collection
        try:
            import chromadb

            def _connect():
                client = chromadb.HttpClient(host=self._chroma_host, port=self._chroma_port)
                collection = client.get_or_create_collection(
                    name=self._collection_name,
                    embedding_function=load_once_embedding(),
                    metadata={"hnsw:space": "cosine"},
                )
                return client, collection

            self._chroma_client, self._collection = await asyncio.to_thread(_connect)
        except Exception as exc:
            self.logger.warning("chroma_connect_failed", error=str(exc))
            self._collection = None
        return self._collection

    async def _recall(self, task: str, n_results: int = 5) -> str:
        """Read-only semantic search over prior swarm activity. Never raises."""
        collection = await self._get_collection()
        if collection is None:
            return "Chroma unavailable — no memory recall possible for this request."
        try:

            def _query():
                return collection.query(query_texts=[task], n_results=n_results)

            results = await asyncio.to_thread(_query)
            documents = results.get("documents", [[]])[0] if results.get("documents") else []
            if not documents:
                return "No relevant memory found."
            return "\n".join(f"- {doc}" for doc in documents)
        except Exception as exc:
            self.logger.warning("chroma_query_failed", error=str(exc))
            return "Memory recall failed — proceeding without it."

    async def _search(self, query: str, limit: int, max_distance: float) -> Optional[List[Dict[str, Any]]]:
        """Entries close enough to `query`, nearest first. None = the store could not be searched."""
        collection = await self._get_collection()
        if collection is None:
            return None
        try:

            def _query():
                return collection.query(
                    query_texts=[query], n_results=limit, include=["documents", "metadatas", "distances"]
                )

            found = await asyncio.to_thread(_query)
            rows = zip(found["documents"][0], found["metadatas"][0], found["distances"][0])
            return [
                {"text": doc, "source": (meta or {}).get("source", "unknown"), "distance": round(float(dist), 4)}
                for doc, meta, dist in rows
                if dist <= max_distance
            ]
        except Exception as exc:
            self.logger.warning("chroma_query_failed", error=str(exc))
            self._collection = None  # reconnect next time: the collection may have been recreated
            return None

    async def _remember(
        self, task: str, response: str, source: Optional[str] = None, key: Optional[str] = None
    ) -> bool:
        """Store this task+response pair as new memory. Never raises; False = not stored."""
        collection = await self._get_collection()
        if collection is None:
            return False
        try:
            import uuid
            from datetime import datetime, timezone

            entry = redact(f"TASK: {task}\nRESPONSE: {response}")
            doc_id = key or f"{self.config.name}_{uuid.uuid4().hex[:12]}"
            meta = {"source": source or self.config.name, "stored_at": datetime.now(timezone.utc).isoformat()}

            def _store():
                collection.upsert(documents=[entry], metadatas=[meta], ids=[doc_id])

            await asyncio.to_thread(_store)
            return True
        except Exception as exc:
            self.logger.warning("chroma_ingest_failed", error=str(exc))
            self._collection = None
            return False


if __name__ == "__main__":
    config = AgentConfig()
    # Override defaults for this specific agent — port comes from AGENT_PORT,
    # baked into the Dockerfile as 8080 to match agents-full.yml's healthcheck.
    config.name = os.getenv("AGENT_NAME", "brain-agent")
    config.role = os.getenv("AGENT_ROLE", "Swarm Memory")

    agent = BrainAgent(config)
    agent.run()
