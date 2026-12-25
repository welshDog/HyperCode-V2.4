"""A scan must outlive a caller that gives up, and a second caller must join it instead of starting another."""
import asyncio
import sys
import unittest
from pathlib import Path
from unittest import mock

for _path in (Path(__file__).resolve().parents[1], Path("/app")):
    if (_path / "main.py").exists():
        sys.path.insert(0, str(_path))
        break

try:
    import main
except ModuleNotFoundError as exc:  # no web tools outside the image
    raise unittest.SkipTest(str(exc)) from exc

from analyzer import ScanIncomplete, ScanResult  # noqa: E402

RESULT = ScanResult(100, "S", "LEGENDARY", "", 1, {}, [], "now", ["app"])


class SharedScanTest(unittest.IsolatedAsyncioTestCase):
    def setUp(self):
        self.scans = 0
        self.outcome = RESULT
        self.saved = mock.AsyncMock(return_value=True)
        for name, new in (("insert_scan", self.saved), ("_publish_core_event", mock.AsyncMock())):
            patcher = mock.patch.object(main, name, new)
            patcher.start()
            self.addCleanup(patcher.stop)
        patcher = mock.patch.object(main.NemoClaw, "scan", self._slow_scan)
        patcher.start()
        self.addCleanup(patcher.stop)

    def _slow_scan(self):
        import time
        self.scans += 1
        time.sleep(0.3)
        if isinstance(self.outcome, Exception):
            raise self.outcome
        return self.outcome

    async def test_second_caller_joins_after_the_first_gives_up(self):
        with self.assertRaises(asyncio.TimeoutError):
            await asyncio.wait_for(main.scan(), 0.05)
        answer = await main.scan()
        self.assertEqual((answer["score"], self.scans, self.saved.await_count), (100, 1, 1))

    async def test_next_scan_after_that_is_a_new_one(self):
        await main.scan()
        await main.scan()
        self.assertEqual(self.scans, 2)

    async def test_everyone_waiting_hears_it_did_not_finish(self):
        self.outcome = ScanIncomplete("timeout")
        answers = await asyncio.gather(main.scan(), main.scan())
        self.assertEqual([a.status_code for a in answers], [503, 503])
        self.assertEqual((self.scans, self.saved.await_count), (1, 0))


if __name__ == "__main__":
    unittest.main()
