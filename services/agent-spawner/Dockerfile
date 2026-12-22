# Compose is built here, not installed: Docker's published 5.6.0 plugin carries HIGH CVEs in the Go standard library
# and in the modules bumped below. The binary embeds the toolchain's stdlib, so Trivy flags an old Go image too:
# Go 1.26.12 fixes CVE-2026-97044/97048/97049/97053 (and 1.26.10 had fixed CVE-2026-111943).
# Compose stays on 5.6.0 on purpose: 5.7.0 reworked `up -d`, the command spawner.py runs. Test a spawn before moving on.
FROM golang:1.26.12-bookworm AS compose
ARG COMPOSE_VERSION=v5.6.0
RUN git clone --depth 1 --branch "${COMPOSE_VERSION}" https://github.com/docker/compose.git /src
WORKDIR /src
# x/net 0.64.0 (CVE-2026-97044), klauspost/compress 1.20.2 (CVE-2026-116591) and containerd v2.4.2 (CVE-2026-95839):
# compose v5.6.0 pins older, flagged versions.
RUN go get golang.org/x/net@v0.64.0 github.com/klauspost/compress@v1.20.2 github.com/containerd/containerd/v2@v2.4.2 && \
    CGO_ENABLED=0 go build -trimpath \
        -ldflags "-w -X github.com/docker/compose/v5/internal.Version=${COMPOSE_VERSION}" \
        -o /out/docker-compose ./cmd

FROM python:3.12-slim

WORKDIR /app

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1

# Install docker CLI + compose plugin + redis + docker SDK
# apt-get upgrade picks up patched Debian packages (openssl CVE-2026-107494/124709, libzstd CVE-2026-124851).
RUN apt-get update && \
    apt-get upgrade -y && \
    apt-get install -y --no-install-recommends \
        ca-certificates \
        curl \
        gnupg \
        git && \
    curl -fsSL https://download.docker.com/linux/debian/gpg | gpg --dearmor -o /etc/apt/keyrings/docker.gpg && \
    echo "deb [arch=$(dpkg --print-architecture) signed-by=/etc/apt/keyrings/docker.gpg] https://download.docker.com/linux/debian $(. /etc/os-release && echo "$VERSION_CODENAME") stable" \
        | tee /etc/apt/sources.list.d/docker.list > /dev/null && \
    apt-get update && \
    apt-get install -y --no-install-recommends docker-ce-cli && \
    apt-get clean && \
    rm -rf /var/lib/apt/lists/*

COPY --from=compose /out/docker-compose /usr/libexec/docker/cli-plugins/docker-compose

# Install Python dependencies
RUN pip install --no-cache-dir \
    redis==5.0.1 \
    aioredis==2.0.1 \
    docker==7.1.0

# Run as root (has docker socket access)
COPY spawner.py .

HEALTHCHECK --interval=30s --timeout=10s --retries=3 \
    CMD python -c "import redis.asyncio; import asyncio; asyncio.run(redis.asyncio.from_url('${REDIS_URL:-redis://redis:6379/0}').ping())" || exit 1

CMD ["python", "-u", "spawner.py"]
