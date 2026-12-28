"""The crew orchestrator must run under Docker's small init process.

As the container's main program (PID 1) it ignores the stop signal uvicorn sends
itself at the end, then waits for every queued address lookup of a sleeping
agent. That outlasts `docker stop`, so it is killed (137), and the Agent Registry
takes the kill for a crash and restarts it.
"""

from pathlib import Path

import yaml

ROOT = Path(__file__).resolve().parents[3]


def test_orchestrator_runs_under_init():
    services = yaml.safe_load((ROOT / "docker-compose.agents.yml").read_text(encoding="utf-8"))["services"]
    assert services["crew-orchestrator"].get("init") is True
