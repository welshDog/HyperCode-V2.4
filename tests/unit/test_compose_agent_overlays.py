"""The agent overlays must match the base stack.

agents-lite once used ``profiles: []`` to switch agents off. Compose merges
profiles, so that changed nothing and every agent still started.
"""

from pathlib import Path

import pytest
import yaml

ROOT = Path(__file__).resolve().parents[2]
LITE_AGENTS = {"crew-orchestrator", "coder-agent", "safety-shepherd"}


class Override(list):
    """A list written with Compose's ``!override`` tag."""


class Loader(yaml.SafeLoader):
    pass


def _tagged(loader, _suffix, node):
    if isinstance(node, yaml.SequenceNode):
        return Override(loader.construct_sequence(node, deep=True))
    if isinstance(node, yaml.MappingNode):
        return loader.construct_mapping(node, deep=True)
    return loader.construct_scalar(node)


Loader.add_multi_constructor("!", _tagged)


def _load(name):
    return yaml.load((ROOT / name).read_text(encoding="utf-8"), Loader=Loader)


def _base_services():
    root = _load("docker-compose.yml")
    services = dict(root.get("services") or {})
    for item in root["include"]:
        services.update(_load(item if isinstance(item, str) else item["path"]).get("services") or {})
    return services


@pytest.mark.parametrize("name", ["docker-compose.agents-lite.yml", "docker-compose.memory-limits.yml"])
def test_overlay_only_names_services_the_base_defines(name):
    assert set(_load(name)["services"]) - set(_base_services()) == set()


def test_lite_switches_off_every_other_agent():
    lite = _load("docker-compose.agents-lite.yml")["services"]
    still_on = set()
    for name, service in _base_services().items():
        if "agents" not in (service.get("profiles") or []):
            continue
        profiles = (lite.get(name) or {}).get("profiles")
        # An empty override would make the agent always on.
        if not (isinstance(profiles, Override) and profiles and "agents" not in profiles):
            still_on.add(name)
    assert still_on == LITE_AGENTS
