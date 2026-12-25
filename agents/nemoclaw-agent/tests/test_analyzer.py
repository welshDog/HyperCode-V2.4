"""NemoClaw must find real problems, and must never call a scan that didn't run "clean".

Its only saved scan (12 June 2026) was a perfect 100 with no issues, because a tool that fails and a tool that finds
nothing both came back as an empty list. Plain unittest, so the image check can run it inside the built image:
    python -m unittest discover -s agents/nemoclaw-agent/tests
"""
import hashlib
import json
import os
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path
from unittest import mock

for _path in (Path(__file__).resolve().parents[1], Path("/app")):
    if (_path / "analyzer.py").exists():
        sys.path.insert(0, str(_path))
        break

from analyzer import _REVIEWED, NemoClaw, ScanIncomplete, _score_from_counts  # noqa: E402

FAKE_KEY = "AKIA" + "Z7Q2M4X9W1T8R5K3"  # made up; split so scanners don't flag this file


def _git(root, *args):
    subprocess.run(["git", "-C", str(root), *args], check=True, capture_output=True)


class ScanTest(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory(ignore_cleanup_errors=True)
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name)
        _git(self.root, "init", "-q")
        self._write("app/ok.py", "x = 1\n")

    def _write(self, name, text, track=True):
        path = self.root / name
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(text, encoding="utf-8")
        if track:
            _git(self.root, "add", name)

    def _scan(self, *targets):
        return NemoClaw(self.root, list(targets or ["app"])).scan()

    def _remembering(self):
        """A scan that remembers, and the files it really checked."""
        nemo = NemoClaw(self.root, ["app"], cache_path=self.root / "cache.json")
        checked = []
        real = nemo._check

        def check(names):
            checked.extend(names)
            return real(names)

        nemo._check = check
        result = nemo.scan()
        return result, sorted(checked)

    def test_clean_code_scores_100(self):
        result = self._scan()
        self.assertEqual((result.score, result.total_files), (100, 1))

    def test_finds_each_kind_of_problem(self):
        self._write("app/lint.py", "import os\n")
        self._write("app/key.py", f'aws = "{FAKE_KEY}"\n')
        self._write("app/broken.py", "def (:\n")
        found = {issue["category"].split(":")[0] for issue in self._scan().top_issues}
        self.assertLessEqual({"lint", "secret", "syntax"}, found)

    def test_never_shows_the_secret(self):
        self._write("app/key.py", f'aws = "{FAKE_KEY}"\n')
        self.assertNotIn(FAKE_KEY, repr(self._scan()))

    def test_only_looks_at_tracked_files_in_the_targets(self):
        self._write("app/untracked.py", f'aws = "{FAKE_KEY}"\n', track=False)
        self._write("other/key.py", f'aws = "{FAKE_KEY}"\n')
        result = self._scan()
        self.assertEqual((result.total_files, result.counts["critical"]), (1, 0))

    def test_secret_check_never_goes_online(self):
        nemo = NemoClaw(self.root, ["app"])
        with mock.patch.object(nemo, "_run", return_value=(0, "{}", "")) as run:
            nemo.secrets(["app/ok.py"])
        self.assertIn("--no-verify", run.call_args.args[0])

    def test_reads_a_folder_owned_by_someone_else(self):
        """In the container the code belongs to the laptop's user. Only the image is set up for that."""
        if not Path("/app/analyzer.py").exists():
            self.skipTest("image only")
        with mock.patch.dict(os.environ, {"GIT_TEST_ASSUME_DIFFERENT_OWNER": "1"}):
            self.assertEqual(self._scan().total_files, 1)

    def test_a_tool_that_does_not_run_is_not_a_clean_scan(self):
        for tool in ("git", "ruff", "detect-secrets"):
            for outcome in ((-1, "", "timeout"), (2, "", "boom")):
                with self.subTest(tool=tool, outcome=outcome):
                    nemo = NemoClaw(self.root, ["app"])
                    real = nemo._run

                    def run(args, *a, _tool=tool, _outcome=outcome, _real=real, **k):
                        return _outcome if args[0] == _tool else _real(args, *a, **k)

                    with mock.patch.object(nemo, "_run", side_effect=run):
                        with self.assertRaisesRegex(ScanIncomplete, tool):
                            nemo.scan()

    def test_only_checks_changed_files_again(self):
        self._write("app/key.py", f'aws = "{FAKE_KEY}"\n')
        first, checked = self._remembering()
        self.assertEqual(checked, ["app/key.py", "app/ok.py"])
        again, checked = self._remembering()
        self.assertEqual((again.counts, again.top_issues, checked), (first.counts, first.top_issues, []))

        self._write("app/ok.py", "import os\n")
        self._write("app/new.py", "y = 2\n")
        changed, checked = self._remembering()
        self.assertEqual(checked, ["app/new.py", "app/ok.py"])
        self.assertEqual(changed.counts, self._scan().counts)

    def test_fixed_and_deleted_files_stop_counting(self):
        self._write("app/key.py", f'aws = "{FAKE_KEY}"\n')
        self._write("app/gone.py", f'aws = "{FAKE_KEY}"\n')
        self.assertGreater(self._remembering()[0].counts["critical"], 0)
        self._write("app/key.py", "x = 1\n")
        (self.root / "app/gone.py").unlink()
        self.assertEqual(self._remembering()[0].score, 100)

    def test_new_settings_or_a_damaged_memory_check_everything(self):
        self._write("app/lint.py", "import os\n")
        self.assertEqual(self._remembering()[0].counts["medium"], 1)
        (self.root / "ruff.toml").write_text('lint.ignore = ["F401"]\n', encoding="utf-8")
        result, checked = self._remembering()
        self.assertEqual((result.counts["medium"], len(checked)), (0, 2))
        for damage in ("not json", "[]", '{"rules": 1}'):
            (self.root / "cache.json").write_text(damage, encoding="utf-8")
            self.assertEqual(len(self._remembering()[1]), 2)

    def test_the_memory_never_holds_the_secret(self):
        self._write("app/key.py", f'aws = "{FAKE_KEY}"\n')
        self._remembering()
        saved = (self.root / "cache.json").read_text(encoding="utf-8")
        self.assertIn("app/key.py", json.loads(saved)["files"])
        self.assertNotIn(FAKE_KEY, saved)

    def test_a_scan_that_was_cut_off_carries_on(self):
        self._write("app/two.py", "y = 2\n")
        nemo = NemoClaw(self.root, ["app"], cache_path=self.root / "cache.json")
        real = nemo.secrets
        with mock.patch("analyzer._BATCH", 1):
            with mock.patch.object(nemo, "secrets", side_effect=[real(["app/ok.py"]), ScanIncomplete("timeout")]):
                with self.assertRaises(ScanIncomplete):
                    nemo.scan()
        self.assertEqual(self._remembering()[1], ["app/two.py"])

    def test_a_reviewed_finding_is_left_out_but_only_that_one(self):
        self._write("app/key.py", f'aws = "{FAKE_KEY}"\n')
        self.assertEqual(self._remembering()[0].counts["critical"], 1)
        self._write(_REVIEWED, f"# checked\n{hashlib.sha1(FAKE_KEY.encode()).hexdigest()} app/key.py\n")
        self.assertEqual(self._remembering()[0].counts["critical"], 0)

        self._write("app/copy.py", f'aws = "{FAKE_KEY}"\n')  # same value, another file
        self.assertEqual(self._scan().counts["critical"], 1)
        self._write("app/key.py", f'aws = "{FAKE_KEY[:-1]}9"\n')  # new value, same file
        self.assertEqual(self._scan().counts["critical"], 2)

    def test_could_be_simpler_is_not_a_security_problem(self):
        (self.root / "ruff.toml").write_text('lint.select = ["S110", "SIM105"]\n', encoding="utf-8")
        self._write("app/both.py", "try:\n    x = 1\nexcept Exception:\n    pass\n")
        counts = self._scan().counts
        self.assertEqual((counts["high"], counts["medium"]), (1, 1))

    def test_windows_runnable_switch_is_ignored(self):
        (self.root / "ruff.toml").write_text('lint.select = ["EXE"]\n', encoding="utf-8")
        (self.root / "app/ok.py").chmod(0o755)
        self.assertEqual(self._scan().score, 100)

    def test_score_is_per_size_but_a_possible_key_always_costs_ten(self):
        counts = {"critical": 0, "high": 10, "medium": 70}
        self.assertEqual(_score_from_counts(counts, 40_000), 0)
        self.assertEqual(_score_from_counts(counts, 400_000), 90)
        self.assertEqual(_score_from_counts({"critical": 1}, 4_000_000), 90)

    def test_nothing_to_scan_is_not_a_clean_scan(self):
        with self.assertRaises(ScanIncomplete):
            self._scan("no-such-folder")


if __name__ == "__main__":
    unittest.main()
