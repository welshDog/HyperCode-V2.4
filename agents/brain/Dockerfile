# Brain Agent — multi-stage build, hardened (pattern matches agents/07-system-architect)

# ========================================
# Stage 1: Builder
# ========================================
FROM python:3.11-slim AS builder

WORKDIR /build

RUN apt-get update --allow-releaseinfo-change && \
    apt-get upgrade -y && \
    apt-get install -y --no-install-recommends \
        gcc \
        g++ \
        ca-certificates && \
    apt-get clean && \
    rm -rf /var/lib/apt/lists/* /tmp/* /var/tmp/*

COPY requirements.txt .
RUN --mount=type=cache,target=/root/.cache/pip \
    pip wheel --no-cache-dir --no-deps --wheel-dir /wheels -r requirements.txt

# ========================================
# Stage 2: Runtime
# ========================================
FROM python:3.11-slim

WORKDIR /app

RUN apt-get update --allow-releaseinfo-change && \
    apt-get upgrade -y && \
    apt-get install -y --no-install-recommends \
        ca-certificates \
        curl \
        libexpat1 \
        openssl && \
    apt-get clean && \
    rm -rf /var/lib/apt/lists/* /tmp/* /var/tmp/*

RUN pip install --upgrade --no-cache-dir \
    "pip==26.0.1" \
    "setuptools>=80.0.0" \
    "wheel==0.46.2" \
    "jaraco.context>=6.0.0" \
    "jaraco.functools>=4.1.0" \
    "jaraco.text>=4.0.0"

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    AGENT_NAME=brain-agent \
    AGENT_ROLE="Swarm Memory" \
    AGENT_MODEL=claude-sonnet-4-6 \
    AGENT_PORT=8080

COPY --from=builder /wheels /wheels
RUN pip install --no-cache-dir /wheels/* && rm -rf /wheels

# Non-root user — security hardening
# `useradd -r` creates no home folder, but chromadb caches its embedding model under $HOME/.cache. With no writable
# HOME every recall and store failed, and agent.py only logs a warning, so the agent ran without memory.
RUN groupadd -r appuser && useradd -r -g appuser appuser \
    && mkdir -p /app/cache \
    && chown appuser:appuser /app /app/cache
ENV HOME=/app/cache
USER appuser

# Bake the embedding model (as backend/Dockerfile does) so memory needs no download at runtime. Before the COPY of the
# agent code, so a code change does not download it again. The build FAILS if the model cannot be fetched or loaded.
RUN python -c "from chromadb.utils.embedding_functions import DefaultEmbeddingFunction as E; v = E()(['bake the model']); assert len(v) == 1 and len(v[0]) == 384, 'unexpected embedding shape'" \
    && rm -f "$HOME/.cache/chroma/onnx_models/all-MiniLM-L6-v2/onnx.tar.gz"

COPY --chown=appuser:appuser agent.py base_agent.py config.json ./

# Same user, same HOME, no network: what the running agent needs for memory to work.
RUN --network=none python -c "from chromadb.utils.embedding_functions import DefaultEmbeddingFunction as E; assert len(E()(['offline check'])[0]) == 384"

EXPOSE 8080

HEALTHCHECK --interval=30s --timeout=10s --retries=3 --start-period=15s \
    CMD curl -f http://localhost:${AGENT_PORT}/health || exit 1

CMD ["python", "agent.py"]
