"""NemoClaw must find real problems, and must never call a scan that didn't run "clean".

Its only saved scan (12 June 2026) was a perfect 100 with no issues, because a tool that fails and a tool that finds
nothing both came back as an empty list. Plain unittest, so the image check can run it inside the built image:
    python -m unittest discover -s agents/nemoclaw-agent/tests
"""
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

from analyzer import NemoClaw, ScanIncomplete  # noqa: E402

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

    def test_nothing_to_scan_is_not_a_clean_scan(self):
        with self.assertRaises(ScanIncomplete):
            self._scan("no-such-folder")


if __name__ == "__main__":
    unittest.main()
