#!/usr/bin/env python3
"""Validate the backend dependency authority chain.

The core runtime is defined by requirements.core.in, compiled to
requirements.core.txt, and consumed by the backend Dockerfile's core stage.

Pin drift gate: requirements.core.txt is compiled with `-c requirements.txt`, so
every package pinned exactly (==) in BOTH files must carry the same version.
Dependabot bumps requirements.txt only, which is how the slim image silently kept
old (CVE-carrying) pins until PR #787. Packages pinned only in the core file are
not compared.

    python .github/scripts/check_dependency_authority.py         # check
    python .github/scripts/check_dependency_authority.py --fix   # copy pins into core.txt
"""
from __future__ import annotations

import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
CORE_IN = ROOT / "backend" / "requirements.core.in"
CORE_TXT = ROOT / "backend" / "requirements.core.txt"
FULL_TXT = ROOT / "backend" / "requirements.txt"
DOCKERFILE = ROOT / "backend" / "Dockerfile"

PACKAGE_LINE = re.compile(r"^\s*([A-Za-z0-9][A-Za-z0-9_.-]*)(?:\[[^]]+\])?(?:\s*[<>=!~].*)?(?:\s+#.*)?$")
# name[extras]==version, optional trailing comment. Ranges (>=, <) and markers are skipped.
EXACT_PIN = re.compile(r"^([A-Za-z0-9][A-Za-z0-9_.-]*)(?:\[[^]]+\])?==([^\s;#]+)\s*(?:#.*)?$")
RECOMPILE = (
    "cd backend && uv pip compile requirements.core.in -c requirements.txt "
    "--python-version 3.12 --python-platform linux -o requirements.core.txt"
)


def normalize(name: str) -> str:
    return re.sub(r"[-_.]+", "-", name).lower()


def direct_packages(path: Path) -> set[str]:
    packages: set[str] = set()
    for raw in path.read_text(encoding="utf-8").splitlines():
        line = raw.strip()
        if not line or line.startswith("#") or line.startswith("-"):
            continue
        match = PACKAGE_LINE.match(line)
        if match:
            packages.add(match.group(1).lower().replace("_", "-").replace(".", "-"))
    return packages


def exact_pins(path: Path) -> dict[str, str]:
    pins: dict[str, str] = {}
    for raw in path.read_text(encoding="utf-8").splitlines():
        match = EXACT_PIN.match(raw.strip())
        if match:
            pins[normalize(match.group(1))] = match.group(2)
    return pins


def pin_drift(core_txt: Path, full_txt: Path) -> list[tuple[str, str, str]]:
    """(package, core version, full version) for every package pinned differently."""
    core, full = exact_pins(core_txt), exact_pins(full_txt)
    return sorted((name, core[name], full[name]) for name in core.keys() & full.keys() if core[name] != full[name])


def fix_drift(core_txt: Path, full_txt: Path) -> list[tuple[str, str, str]]:
    """Rewrite drifted pins in core_txt to the full_txt versions; keeps line endings."""
    drift = pin_drift(core_txt, full_txt)
    if not drift:
        return drift
    wanted = {name: new for name, _, new in drift}
    raw = core_txt.read_bytes().decode("utf-8")
    eol = "\r\n" if "\r\n" in raw else "\n"
    lines = raw.split(eol)
    for i, line in enumerate(lines):
        match = EXACT_PIN.match(line.strip())
        if match and normalize(match.group(1)) in wanted:
            lines[i] = line.replace(f"=={match.group(2)}", f"=={wanted[normalize(match.group(1))]}", 1)
    core_txt.write_bytes(eol.join(lines).encode("utf-8"))
    return drift


def main(argv: list[str] | None = None) -> int:
    argv = sys.argv[1:] if argv is None else argv
    if "--fix" in argv:
        fixed = fix_drift(CORE_TXT, FULL_TXT)
        for name, old, new in fixed:
            print(f"fixed {name}: {old} -> {new}")
        print(f"{len(fixed)} pin(s) updated in backend/requirements.core.txt")
        if fixed:
            print("If a bumped package changed its own dependencies, recompile instead:")
            print(f"  {RECOMPILE}")
        return 0

    errors: list[str] = []
    for path in (CORE_IN, CORE_TXT, FULL_TXT, DOCKERFILE):
        if not path.is_file():
            errors.append(f"missing required file: {path.relative_to(ROOT)}")

    if errors:
        print("DEPENDENCY AUTHORITY: FAIL")
        print("\n".join(f"- {error}" for error in errors))
        return 1

    source = direct_packages(CORE_IN)
    compiled = direct_packages(CORE_TXT)
    missing = sorted(source - compiled)
    if missing:
        errors.append("packages missing from requirements.core.txt: " + ", ".join(missing))

    drift = pin_drift(CORE_TXT, FULL_TXT)
    if drift:
        errors.append(
            "requirements.core.txt pins differ from requirements.txt:\n"
            + "\n".join(f"    {name}: core {old} != full {new}" for name, old, new in drift)
            + "\n  Fix: python .github/scripts/check_dependency_authority.py --fix"
            + f"\n  (or, if dependencies changed: {RECOMPILE})"
        )

    docker = DOCKERFILE.read_text(encoding="utf-8")
    if "FROM python:3.12-slim" not in docker:
        errors.append("backend/Dockerfile must use python:3.12-slim")
    if "COPY requirements.core.txt ./" not in docker:
        errors.append("backend/Dockerfile core stage must copy requirements.core.txt")
    if "pip install -r requirements.core.txt" not in docker:
        errors.append("backend/Dockerfile core stage must install requirements.core.txt")

    if errors:
        print("DEPENDENCY AUTHORITY: FAIL")
        print("\n".join(f"- {error}" for error in errors))
        return 1

    print(f"DEPENDENCY AUTHORITY: PASS ({len(source)} core packages)")
    print("- source: backend/requirements.core.in")
    print("- compiled: backend/requirements.core.txt")
    print(f"- pins: match backend/requirements.txt ({len(exact_pins(CORE_TXT).keys() & exact_pins(FULL_TXT).keys())} shared)")
    print("- consumer: backend/Dockerfile core stage")
    print("- runtime: Python 3.12")
    return 0


if __name__ == "__main__":
    sys.exit(main())
