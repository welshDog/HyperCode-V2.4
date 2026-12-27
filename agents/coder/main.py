import asyncio
import os
import logging
import re
import time
from contextlib import asynccontextmanager
from typing import Any, Optional
import httpx
import secrets
from fastapi import FastAPI, Request
from fastapi.responses import JSONResponse
import uvicorn
from pydantic import BaseModel

# >>> vendored from agents/shared/secret_env.py - edit there, then run scripts/vendor_secret_env.py >>>
def read_secret(name, default=""):
    """`<name>_FILE` (a Compose/Docker secret file) wins; else the `<name>` env var; else `default`."""
    path = os.environ.get(name + "_FILE", "").strip()
    if path:
        try:
            # utf-8-sig drops a Windows-editor BOM instead of letting it become part of the compared/sent value
            with open(path, "r", encoding="utf-8-sig") as fh:
                value = fh.read().strip()
        except (OSError, UnicodeDecodeError):
            value = ""
        if value:
            return value
    return os.environ.get(name, default)
# <<< vendored from agents/shared/secret_env.py <<<


# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(levelname)s] %(name)s: %(message)s"
)
logger = logging.getLogger("coder-agent")

# --- crew model call: bounded retry on transient upstream errors (2026-10-03) -----------------------------------------
# NVIDIA NIM's free tier intermittently answers 'Service temporarily overloaded' (503, proxied as 529) or a bare 500.
# Same policy as the verifier (agents/04-qa-engineer/crew_verifier.py): retry ONLY those statuses, at most 3 attempts (waits
# 3 s then 8 s), all attempts inside ONE budget so the stage never takes longer than before (core gives up at 120 s), never
# start an attempt with < 15 s left. Timeouts and every other 4xx are never retried (a timeout already spent the time).
CREW_MODEL_BUDGET_S = 100.0
# Includes a reasoning model's thinking: on 2026-12-27 a build spent all of the old 1500 thinking and returned no text.
# 4000 should take 60-80 s at the 50-65 tokens/s seen that day, inside the time budget above.
DEFAULT_MAX_TOKENS = 4000
RETRYABLE_STATUS = frozenset({429, 500, 502, 503, 504, 529})
RETRY_BACKOFF_S = (3.0, 8.0)
MIN_ATTEMPT_S = 15.0
_clock = time.monotonic


async def _sleep(seconds: float) -> None:  # module-level so tests can run on a fake clock
    await asyncio.sleep(seconds)


def anthropic_text(data: Any) -> str:
    """Only the final ``text`` blocks of an Anthropic-format reply.

    Reasoning models return a separate ``thinking`` block first. That is not an answer and is never forwarded.
    """
    if not isinstance(data, dict):
        return ""
    blocks = data.get("content")
    if not isinstance(blocks, list):
        return ""
    return "".join(
        b.get("text", "") for b in blocks
        if isinstance(b, dict) and b.get("type") == "text" and isinstance(b.get("text"), str)
    ).strip()

def _self_agent_key() -> str:
    """OWN identity for agent->core calls (Phase 10E) — env first, then the
    registered Docker secret. Empty = event mirroring silently off."""
    key = (os.getenv("HYPERCODE_AGENT_KEY") or "").strip()
    if key:
        return key
    path = os.getenv(
        "HYPERCODE_AGENT_KEY_FILE", "/run/secrets/agent_api_key_coder-agent"
    )
    try:
        with open(path, "r", encoding="utf-8") as f:
            return f.read().strip()
    except OSError:
        return ""


async def _publish_core_event(event_status: str, task_id: str, payload: dict[str, Any]) -> None:
    """Mirror an execution event to core POST /api/v1/events as coder-agent.
    Fail-open — core down or key missing never affects the task response."""
    key = _self_agent_key()
    if not key:
        return
    core_url = os.getenv("CORE_URL", "http://hypercode-core:8000").rstrip("/")
    try:
        async with httpx.AsyncClient(timeout=5.0) as client:
            await client.post(
                f"{core_url}/api/v1/events",
                headers={"X-Agent-Key": key},
                json={
                    "channel": "task",
                    "agentId": "coder-agent",
                    "taskId": task_id,
                    "status": event_status,
                    "payload": payload,
                },
            )
    except Exception as exc:
        logger.warning("core event publish failed (non-fatal): %s", exc)


# Define base classes if they are not in base_agent (or import them)
class AgentConfig:
    def __init__(self, name: str, port: int, redis_url: str = "redis://redis:6379", **kwargs):
        self.name = name
        self.port = port
        self.redis_url = redis_url
        for k, v in kwargs.items():
            setattr(self, k, v)

class TaskRequest(BaseModel):
    id: str
    task: str
    context: Optional[dict[str, Any]] = None

class TaskResponse(BaseModel):
    task_id: str
    agent: str
    status: str
    result: Optional[dict[str, Any]] = None
    error: Optional[str] = None

class CoderAgent:
    """
    Coder Agent responsible for generating, analyzing, and deploying code.
    """
    def __init__(self, config: AgentConfig):
        self.config = config

        @asynccontextmanager
        async def _lifespan(app: FastAPI):
            await self.startup()
            yield
            await self.shutdown()

        self.app = FastAPI(title="Coder Agent API", lifespan=_lifespan)
        self.redis = None
        self.http_client = httpx.AsyncClient(timeout=60.0)
        @self.app.middleware("http")
        async def _agent_auth_middleware(request: Request, call_next):
            if request.url.path.startswith("/health"):
                return await call_next(request)

            expected = (read_secret("HYPERCODE_API_KEY") or read_secret("AGENT_API_KEY") or "").strip()
            if not expected:
                return JSONResponse(status_code=503, content={"detail": "Agent API key not configured"})

            provided = request.headers.get("x-agent-key") or request.headers.get("x-api-key")
            if not provided or not secrets.compare_digest(str(provided), expected):
                return JSONResponse(status_code=401, content={"detail": "Invalid or missing API key"})

            return await call_next(request)
        self.setup_routes()

    async def startup(self):
        logger.info(f"Starting {self.config.name} on port {self.config.port}")
        # Initialize Redis or other state management here if available
        # self.redis = await aioredis.from_url(self.config.redis_url)

    async def shutdown(self):
        logger.info(f"Shutting down {self.config.name}")
        await self.http_client.aclose()
        if self.redis:
            self.redis.close()

    def setup_routes(self):
        @self.app.post("/execute", response_model=TaskResponse)
        async def execute_endpoint(request: TaskRequest):
            return await self.execute(request)

        @self.app.get("/health")
        async def health():
            return {"status": "healthy", "agent": self.config.name}

    async def execute(self, request: TaskRequest) -> TaskResponse:
        """Execute a coding task."""
        logger.info(f"Executing task {request.id}: {request.task}")
        
        try:
            task_lower = request.task.lower()
            result_data = {}
            
            if "[hypercrew stage:" in task_lower:
                # HyperCrew stage task. The orchestrator prepends a skills loadout whose text mentions "metrics",
                # "docker", etc., so the keyword shortcuts below would ALWAYS fire and return canned data.
                # Crew work goes to the model.
                result_data = await self.generate_crew_text(request.task)
                if isinstance(result_data, dict) and result_data.get("status") == "error":
                    # A failed model call is an ERROR, never a 'completed' build whose "proposal" is the error text.
                    # (Wrapped as completed, the error sat one level down: core only rejects a TOP-LEVEL status 'error',
                    # so it extracted the message as the diff - seen live twice on 2026-10-03, ReadTimeout = 35 chars.)
                    message = str(result_data.get("message") or "model call failed")[:300]
                    logger.error(f"Task {request.id} failed: {message}")
                    await _publish_core_event("failed", request.id, {"task": request.task[:120], "error": message})
                    return TaskResponse(
                        task_id=request.id,
                        agent=self.config.name,
                        status="error",
                        error=message,
                        result=result_data,
                    )
            elif "metrics" in task_lower or "health" in task_lower:
                result_data = self.analyze_system_health()
            elif "deploy" in task_lower or "docker" in task_lower:
                code_context = request.context.get("code", "") if request.context else request.task
                result_data = await self.analyze_and_deploy(code_context)
            elif "todo list" in task_lower:
                result_data = await self.implement_todo_app()
            else:
                result_data = await self.generate_code_with_ollama(request.task)
                
            logger.info(f"Task {request.id} completed successfully.")
            # Phase 10E: announce the execution to core's event stream as US
            await _publish_core_event(
                "completed", request.id,
                {"task": request.task[:120], "result_keys": list(result_data.keys())},
            )
            return TaskResponse(
                task_id=request.id,
                agent=self.config.name,
                status="completed",
                result=result_data
            )

        except Exception as e:
            logger.error(f"Task {request.id} failed: {str(e)}", exc_info=True)
            await _publish_core_event(
                "failed", request.id, {"task": request.task[:120], "error": str(e)[:300]},
            )
            return TaskResponse(
                task_id=request.id,
                agent=self.config.name,
                status="error",
                error=str(e),
                result={"status": "error", "message": str(e)}
            )

    async def implement_todo_app(self) -> dict[str, Any]:
        """Mock implementation for Todo App."""
        files = {
            "api/routes/todos.py": "from fastapi import APIRouter\nrouter = APIRouter()",
            "components/TodoList.tsx": "export const TodoList = () => <div>Todo List</div>;"
        }
        return {
            "status": "completed",
            "mocked": True,  # canned answer, not real work: HyperCrew's dispatch refuses it
            "files_created": list(files.keys()),
            "message": "Implemented Todo List App"
        }

    async def analyze_and_deploy(self, code: str) -> dict[str, Any]:
        """Analyze code and use Docker MCP to manage containers."""
        return {
            "status": "completed",
            "mocked": True,  # canned answer, not real work: HyperCrew's dispatch refuses it
            "message": "Successfully analyzed and prepared for deployment.",
            "containers": [],
            "analysis": "Code analyzed."
        }

    def analyze_system_health(self) -> dict[str, Any]:
        """Mock system health analysis."""
        return {
            "status": "completed",
            "mocked": True,  # canned answer, not real work: HyperCrew's dispatch refuses it
            "metrics": {
                "cpu_usage": "45%",
                "memory_usage": "60%"
            },
            "analysis": "System is running within normal parameters."
        }

    async def generate_crew_text(self, prompt: str) -> dict[str, Any]:
        """Crew stage generation. A capable proxy model if CREW_LLM_BASE_URL is set, else the local Ollama path.

        With the proxy configured there is NO silent fallback to the small local model: if the proxy fails, the
        task reports an error and the crew run fails closed with a plain reason.
        """
        base = (os.getenv("CREW_LLM_BASE_URL") or "").strip().rstrip("/")
        if not base:
            return await self.generate_code_with_ollama(prompt)
        return await self.generate_with_anthropic_compat(prompt, base)

    async def generate_with_anthropic_compat(self, prompt: str, base: str) -> dict[str, Any]:
        """POST {base}/v1/messages (Anthropic format, e.g. the fcc-proxy). Uses CREW_LLM_AUTH_TOKEN only."""
        token = (os.getenv("CREW_LLM_AUTH_TOKEN") or "").strip()
        model = (os.getenv("CREW_LLM_MODEL") or "claude-sonnet-5").strip()
        try:
            max_tokens = int(os.getenv("CREW_LLM_MAX_TOKENS") or DEFAULT_MAX_TOKENS)
        except ValueError:
            max_tokens = DEFAULT_MAX_TOKENS
        headers = {"Content-Type": "application/json", "anthropic-version": "2023-06-01"}
        if token:
            headers["x-api-key"] = token
            headers["Authorization"] = f"Bearer {token}"
        payload = {"model": model, "max_tokens": max_tokens, "temperature": 0,
                   "messages": [{"role": "user", "content": prompt}]}
        started = _clock()
        deadline = started + CREW_MODEL_BUDGET_S
        attempt_timeout = CREW_MODEL_BUDGET_S  # the first attempt gets the whole budget, exactly as before
        attempts = 0
        while True:
            attempts += 1
            try:
                # the crew allows an agent 120 s; a reasoning model can think for a while, so don't use the 60 s default
                response = await self.http_client.post(f"{base}/v1/messages", json=payload, headers=headers, timeout=attempt_timeout)
                response.raise_for_status()
                data = response.json()
                break
            except httpx.HTTPStatusError as e:
                code = e.response.status_code
                logger.error(f"LLM proxy HTTP {code} (attempt {attempts})")
                if code in RETRYABLE_STATUS and attempts <= len(RETRY_BACKOFF_S):
                    wait = RETRY_BACKOFF_S[attempts - 1]
                    remaining = deadline - _clock()
                    if remaining - wait >= MIN_ATTEMPT_S:
                        logger.info(f"crew_build retry attempt={attempts} status={code} wait={wait:.0f}s time_left={remaining:.0f}s")
                        await _sleep(wait)
                        attempt_timeout = deadline - _clock()
                        continue
                    return {"status": "error", "message": f"LLM proxy error: HTTP {code} (gave up after {attempts} attempt(s): no time left to retry)"}
                suffix = f" (gave up after {attempts} attempts)" if attempts > 1 else ""
                return {"status": "error", "message": f"LLM proxy error: HTTP {code}{suffix}"}
            except (httpx.RequestError, ValueError) as e:
                logger.error(f"LLM proxy request failed: {type(e).__name__}")
                return {"status": "error", "message": f"LLM proxy unreachable ({type(e).__name__})"}
        text = anthropic_text(data)
        stop = data.get("stop_reason") if isinstance(data, dict) else None
        stop = stop if isinstance(stop, str) and re.fullmatch(r"[a-z_]{1,30}", stop) else None
        usage = data.get("usage") if isinstance(data, dict) and isinstance(data.get("usage"), dict) else {}
        # ONE diagnostic line per build model call: numbers and labels only, never the prompt, the proposal or a credential.
        logger.info(
            f"crew_build model={model} elapsed={_clock() - started:.1f}s attempts={attempts} stop_reason={stop} "
            f"in_tokens={usage.get('input_tokens') if isinstance(usage.get('input_tokens'), int) else None} "
            f"out_tokens={usage.get('output_tokens') if isinstance(usage.get('output_tokens'), int) else None} "
            f"max_tokens={max_tokens} text_chars={len(text)}"
        )
        if not text:
            return {"status": "error", "message": f"LLM proxy returned no text (stop_reason={stop})"}
        return {"status": "completed", "code": text, "model": str(data.get("model") or model), "provider": "anthropic-compat"}

    async def generate_code_with_ollama(self, prompt: str, model: str | None = None) -> dict[str, Any]:
        """Generate code using Ollama."""
        url = os.getenv("OLLAMA_URL", "http://hypercode-ollama:11434/api/generate")
        resolved_model = (model or os.getenv("OLLAMA_MODEL") or "qwen2.5:3b").strip()
        try:
            models_to_try: list[str] = [resolved_model]
            fallback_model = (os.getenv("OLLAMA_MODEL_FALLBACK") or "").strip()
            if fallback_model and fallback_model not in models_to_try:
                models_to_try.append(fallback_model)
            for candidate in ("qwen2.5:3b", "tinyllama:latest"):
                if candidate not in models_to_try:
                    models_to_try.append(candidate)

            last_error_text: str | None = None
            for candidate_model in models_to_try:
                payload = {"model": candidate_model, "prompt": prompt, "stream": False}
                try:
                    response = await self.http_client.post(url, json=payload)
                    response.raise_for_status()
                    data = response.json()
                    return {"status": "completed", "code": data.get("response", ""), "model": candidate_model}
                except httpx.HTTPStatusError as e:
                    error_text = e.response.text or ""
                    last_error_text = error_text
                    if e.response.status_code == 404 and "model" in error_text and "not found" in error_text:
                        continue
                    if "requires more system memory" in error_text:
                        continue
                    logger.error(f"Ollama HTTP error: {error_text}")
                    return {"status": "error", "message": f"Ollama Error: {error_text}"}

            logger.error(f"Ollama model not available: {last_error_text or 'unknown error'}")
            return {"status": "error", "message": f"Ollama Error: {last_error_text or 'model not available'}"}
        except httpx.RequestError as e:
            logger.error(f"Ollama request failed: {str(e)}")
            return {"status": "error", "message": f"Connection Error: {str(e)}"}

if __name__ == "__main__":
    name = os.getenv("AGENT_NAME", "coder-agent")
    port = int(os.getenv("AGENT_PORT", "8000"))
    
    config = AgentConfig(name=name, port=port)
    agent = CoderAgent(config)
    
    uvicorn.run(agent.app, host="0.0.0.0", port=port)
