"""BROski NemoClaw Analyzer — autonomous code-health scanner.

Runs ruff + detect-secrets + AST checks and returns a normalised score + grade.
No secret values are ever surfaced — only counts, file paths, and line numbers.
"""
from __future__ import annotations

import ast
import hashlib
import json
import logging
import os
import re
import subprocess
from dataclasses import asdict, dataclass
from datetime import datetime, timezone
from importlib.metadata import PackageNotFoundError, version
from pathlib import Path
from stat import S_ISREG

logger = logging.getLogger("nemoclaw.analyzer")

_JsonObj = dict[str, object]

_SKIP: frozenset[str] = frozenset({
    ".git", ".venv", "venv", "__pycache__",
    "node_modules", "backups", "reports", "htmlcov",
    ".mypy_cache", ".pytest_cache", ".next", "dist", "build",
})

# Files checked per go. Progress is saved after each one, so a scan that gets cut off carries on where it stopped.
_BATCH = 100
_RUFF_FILES = (".py", ".pyi", ".ipynb")
_RUFF_CONFIGS = frozenset({"ruff.toml", ".ruff.toml", "pyproject.toml"})

# ruff codes that mean a likely bug or security risk. "S" needs its digit: SIM is only "could be simpler".
_HIGH = re.compile(r"S\d|E9|F8")
# About the file's "runnable" switch, which a Windows mount turns on for every file.
_IGNORED = "EXE001,EXE002"
_REVIEWED = "agents/nemoclaw-agent/reviewed_secrets.txt"
_BYTES_PER_1000_LINES = 40_000

GRADE_TABLE: list[tuple[int, str, str, str]] = [
    (95, "S", "LEGENDARY", "🏆"),
    (80, "A", "CLEAN", "✅"),
    (65, "B", "GOOD", "👍"),
    (50, "C", "NEEDS WORK", "⚠️"),
    (0,  "D", "SOS MODE", "🆘"),
]


class ScanIncomplete(RuntimeError):
    """A check did not run, so there is no honest score to give."""


@dataclass
class Issue:
    file: str
    line: int | None
    severity: str
    category: str
    message: str
    auto_fixable: bool = False


@dataclass
class ScanResult:
    score: int
    grade: str
    grade_label: str
    grade_emoji: str
    total_files: int
    counts: dict[str, int]
    top_issues: list[dict[str, object]]
    scanned_at: str
    scan_targets: list[str]


def _grade(score: int) -> tuple[str, str, str]:
    for threshold, letter, label, emoji in GRADE_TABLE:
        if score >= threshold:
            return letter, label, emoji
    return "D", "SOS MODE", "🆘"


def _score_from_counts(counts: dict[str, int], python_bytes: int = 0) -> int:
    """Critical always costs 10. The rest is per 1,000 lines or so, or any big project would sit at 0 for ever."""
    size = max(1.0, python_bytes / _BYTES_PER_1000_LINES)
    raw = 100.0
    raw -= 10 * counts.get("critical", 0)
    raw -= 3 * counts.get("high", 0) / size
    raw -= 1 * counts.get("medium", 0) / size
    raw -= 0.3 * counts.get("low", 0) / size
    return max(0, min(100, int(round(raw))))


class NemoClaw:
    """Code-health scanner. Read-only — never modifies files."""

    def __init__(
        self,
        scan_root: str | Path,
        scan_targets: list[str] | None = None,
        cache_path: str | Path | None = None,
    ) -> None:
        self.root: Path = Path(scan_root).resolve()
        # If targets are passed, only scan those subdirs (relative to root)
        self.targets: list[Path] = (
            [self.root / t for t in scan_targets]
            if scan_targets
            else [self.root]
        )
        # Remembers each file's findings (never secret values) so only changed files are checked again.
        self.cache_path: Path | None = Path(cache_path) if cache_path else None

    def _tracked_files(self) -> dict[str, list[int]]:
        """Files git knows about in the targets, with size and modified time. Leaves out local-only files such as .env."""
        targets = [t.relative_to(self.root).as_posix() for t in self.targets if t.exists()]
        if not targets:
            raise ScanIncomplete("none of the scan targets exist")
        rc, out, err = self._run(["git", "ls-files", "-z", "--", *targets])
        if rc != 0:
            raise ScanIncomplete(f"git did not run: {err.strip()[:200]}")
        files: dict[str, list[int]] = {}
        for name in out.split("\0"):
            if name and not _SKIP.intersection(name.split("/")) and (stamp := self._stamp(name)):
                files[name] = stamp
        if not files:
            raise ScanIncomplete("no tracked files in the scan targets")
        return files

    def _stamp(self, name: str) -> list[int]:
        """Size and modified time, or empty if it is not a file. One look each: they are slow on the laptop's mount."""
        try:
            st = (self.root / name).stat()
        except OSError:
            return []
        return [st.st_size, st.st_mtime_ns] if S_ISREG(st.st_mode) else []

    def _rules(self, tracked: dict[str, list[int]]) -> str:
        """Changes whenever the same file could get a different answer: new tools, new settings or new scanner code."""
        tools = []
        for tool in ("ruff", "detect-secrets"):
            try:
                tools.append(version(tool))
            except PackageNotFoundError:
                tools.append("")
        configs = {f: s for f, s in tracked.items() if f.rsplit("/", 1)[-1] in _RUFF_CONFIGS}
        configs.update({f: self._stamp(f) for f in (*_RUFF_CONFIGS, _REVIEWED)})
        code = hashlib.sha256(Path(__file__).read_bytes()).hexdigest()
        return json.dumps([str(self.root), tools, sorted(configs.items()), code])

    def _load_cache(self, rules: str) -> dict[str, tuple[list[int], list[Issue]]]:
        if self.cache_path is None:
            return {}
        try:
            saved = json.loads(self.cache_path.read_text(encoding="utf-8"))
            if saved["rules"] != rules:
                return {}
            return {f: (stamp, [Issue(**i) for i in issues]) for f, (stamp, issues) in saved["files"].items()}
        except FileNotFoundError:
            return {}
        except (OSError, ValueError, KeyError, TypeError, AttributeError):
            logger.warning("Saved results are unreadable; checking every file again")
            return {}

    def _save_cache(self, rules: str, done: dict[str, tuple[list[int], list[Issue]]]) -> None:
        if self.cache_path is None:
            return
        files = {f: [stamp, [asdict(i) for i in issues]] for f, (stamp, issues) in done.items()}
        tmp = self.cache_path.with_name(self.cache_path.name + ".tmp")
        try:
            tmp.write_text(json.dumps({"rules": rules, "files": files}), encoding="utf-8")
            os.replace(tmp, self.cache_path)
        except OSError as exc:
            logger.warning("Could not save results, the next scan will be slow: %s", exc)

    def _run(self, args: list[str], timeout: int = 300) -> tuple[int, str, str]:
        try:
            r = subprocess.run(
                args, capture_output=True, text=True, encoding="utf-8", errors="replace",
                cwd=str(self.root), timeout=timeout, check=False,
            )
            return r.returncode, r.stdout, r.stderr
        except FileNotFoundError:
            logger.warning("Command not installed: %s", args[0])
            return -1, "", "not_installed"
        except subprocess.TimeoutExpired:
            logger.warning("Command timed out: %s", args[0])
            return -1, "", "timeout"

    def ruff(self, files: list[str]) -> list[Issue]:
        if not files:
            return []
        # --no-cache: the workspace is mounted read-only. Exit code 1 just means "found issues".
        # --force-exclude: keep ruff.toml's excludes even though the files are named one by one.
        rc, out, err = self._run([
            "ruff", "check", "--no-cache", "--force-exclude", "--extend-ignore", _IGNORED, "--output-format", "json", *files,
        ])
        if rc not in (0, 1):
            raise ScanIncomplete(f"ruff did not run: {err.strip()[:200]}")
        try:
            raw: list[_JsonObj] = json.loads(out)
        except json.JSONDecodeError:
            raise ScanIncomplete("ruff gave an unreadable answer") from None
        issues: list[Issue] = []
        for item in raw:
            code = str(item.get("code") or "")
            loc = item.get("location")
            loc_dict: _JsonObj = loc if isinstance(loc, dict) else {}
            row = loc_dict.get("row")
            severity = "high" if _HIGH.match(code) else "medium"
            issues.append(Issue(
                file=self._relative(str(item.get("filename") or "")),
                line=int(str(row)) if row is not None else None,
                severity=severity,
                category=f"lint:{code}",
                message=str(item.get("message") or "")[:200],
                auto_fixable=item.get("fix") is not None,
            ))
        return issues

    def _relative(self, name: str) -> str:
        path = Path(name)
        return path.relative_to(self.root).as_posix() if path.is_relative_to(self.root) else path.as_posix()

    def _reviewed(self) -> set[tuple[str, str]]:
        """(file, SHA-1) of the findings a person checked and found harmless."""
        try:
            lines = (self.root / _REVIEWED).read_text(encoding="utf-8").splitlines()
        except OSError:
            return set()
        pairs = (line.split(" ", 1) for line in lines if line and not line.startswith("#"))
        return {(p[1], p[0]) for p in pairs if len(p) == 2}

    def secrets(self, files: list[str]) -> list[Issue]:
        """Run detect-secrets on these files. Never surfaces the secret value itself."""
        # --no-verify: by default it sends what it finds to AWS, Slack etc. to see if it is live.
        # One core: each worker is a whole Python process and the container has 512 MB.
        rc, out, err = self._run(["detect-secrets", "-c", "1", "scan", "--no-verify", *files])
        if rc != 0:
            raise ScanIncomplete(f"detect-secrets did not run: {err.strip()[:200]}")
        try:
            results = json.loads(out).get("results", {})
        except (json.JSONDecodeError, AttributeError):
            raise ScanIncomplete("detect-secrets gave an unreadable answer") from None
        issues: list[Issue] = []
        reviewed = self._reviewed()
        for fname, hits in results.items():
            if not isinstance(hits, list):
                continue
            for h in hits:
                if not isinstance(h, dict) or (self._relative(str(fname)), str(h.get("hashed_secret"))) in reviewed:
                    continue
                ln = h.get("line_number")
                stype = str(h.get("type", "unknown"))
                issues.append(Issue(
                    file=self._relative(str(fname)),
                    line=int(str(ln)) if ln is not None else None,
                    severity="critical",
                    category="secret:detected",
                    message=f"Possible secret ({stype}) — verify and rotate if real",
                ))
        return issues

    def ast_scan(self, files: list[Path]) -> list[Issue]:
        issues: list[Issue] = []
        for fp in files:
            try:
                tree = ast.parse(fp.read_text(errors="ignore"))
            except SyntaxError as e:
                issues.append(Issue(
                    file=self._relative(str(fp)),
                    line=e.lineno,
                    severity="critical",
                    category="syntax:error",
                    message=str(e)[:200],
                ))
                continue
            for node in ast.walk(tree):
                if isinstance(node, ast.ExceptHandler) and node.type is None:
                    issues.append(Issue(
                        file=self._relative(str(fp)),
                        line=node.lineno,
                        severity="medium",
                        category="bare_except",
                        message="Bare except — catches everything including KeyboardInterrupt",
                        auto_fixable=True,
                    ))
        return issues

    def _check(self, names: list[str]) -> dict[str, list[Issue]]:
        found: dict[str, list[Issue]] = {name: [] for name in names}
        issues = self.ruff([n for n in names if n.endswith(_RUFF_FILES)])
        issues += self.secrets(names)
        issues += self.ast_scan([self.root / n for n in names if n.endswith(".py")])
        for issue in issues:
            if issue.file not in found:
                raise ScanIncomplete("a finding came back for a file that was not asked about")
            found[issue.file].append(issue)
        return found

    def scan(self) -> ScanResult:
        tracked = self._tracked_files()
        rules = self._rules(tracked)
        done = self._load_cache(rules)
        todo = [f for f, stamp in tracked.items() if f not in done or done[f][0] != stamp]
        logger.info("%d files, %d to check", len(tracked), len(todo))
        for start in range(0, len(todo), _BATCH):
            batch = todo[start:start + _BATCH]
            for name, issues in self._check(batch).items():
                done[name] = (tracked[name], issues)
            self._save_cache(rules, done)
            logger.info("checked %d of %d", start + len(batch), len(todo))
        files = [f for f in tracked if f.endswith(".py")]
        all_issues = [issue for f in tracked for issue in done[f][1]]

        counts: dict[str, int] = {"critical": 0, "high": 0, "medium": 0, "low": 0}
        for issue in all_issues:
            counts[issue.severity] = counts.get(issue.severity, 0) + 1

        score = _score_from_counts(counts, sum(tracked[f][0] for f in files))
        letter, label, emoji = _grade(score)

        # Top issues by severity (critical first), max 5
        severity_order = {"critical": 0, "high": 1, "medium": 2, "low": 3}
        sorted_issues = sorted(all_issues, key=lambda i: severity_order.get(i.severity, 9))
        top = [asdict(i) for i in sorted_issues[:5]]

        return ScanResult(
            score=score,
            grade=letter,
            grade_label=label,
            grade_emoji=emoji,
            total_files=len(files),
            counts=counts,
            top_issues=top,
            scanned_at=datetime.now(timezone.utc).isoformat(),
            scan_targets=[str(t.relative_to(self.root)) if t.is_absolute() and t != self.root else "." for t in self.targets],
        )
