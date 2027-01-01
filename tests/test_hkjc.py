"""Offline tests for bin/hkjc (stdlib unittest).

Live test is opt-in: HKJC_LIVE_TESTS=1 python3 -m unittest discover -s tests -v
"""
import json
import os
import subprocess
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
HKJC = ROOT / "bin" / "hkjc"


def run(*args, timeout=30):
    return subprocess.run(
        [sys.executable, str(HKJC), *args],
        capture_output=True, text=True, timeout=timeout,
    )


class TestOffline(unittest.TestCase):
    def test_help_exit_0(self):
        r = run("--help")
        self.assertEqual(r.returncode, 0)
        self.assertIn("read-only", r.stdout)
        for cmd in ("status", "meetings", "card", "odds", "results",
                    "football", "marksix"):
            self.assertIn(cmd, r.stdout)

    def test_unknown_command_bet_exit_2(self):
        # There is deliberately no betting command.
        r = run("bet")
        self.assertEqual(r.returncode, 2)
        err = json.loads(r.stderr)
        self.assertIn("unknown command", err["error"])
        self.assertNotIn("bet", err["commands"])

    def test_no_args_prints_help(self):
        r = run()
        self.assertEqual(r.returncode, 0)
        self.assertIn("Usage:", r.stdout)

    def test_bad_date_exit_2(self):
        r = run("meetings", "--date", "2027-13-01")
        self.assertEqual(r.returncode, 2)
        self.assertEqual(json.loads(r.stderr)["kind"], "bad_input")

    def test_bad_venue_exit_2(self):
        r = run("meetings", "--venue", "XX")
        self.assertEqual(r.returncode, 2)

    def test_bad_race_exit_2(self):
        r = run("card", "--date", "2027-01-01", "--venue", "ST",
                "--race", "99")
        self.assertEqual(r.returncode, 2)

    def test_bad_odds_type_exit_2(self):
        r = run("odds", "--date", "2027-01-01", "--venue", "ST",
                "--race", "1", "--types", "ZZZ")
        self.assertEqual(r.returncode, 2)


@unittest.skipUnless(os.environ.get("HKJC_LIVE_TESTS") == "1",
                     "live tests opt-in via HKJC_LIVE_TESTS=1")
class TestLive(unittest.TestCase):
    def test_status_jsonl(self):
        r = run("status", timeout=60)
        self.assertEqual(r.returncode, 0, r.stderr)
        lines = [ln for ln in r.stdout.splitlines() if ln.strip()]
        self.assertTrue(lines)
        rec = json.loads(lines[0])
        self.assertEqual(rec["type"], "status")
        self.assertTrue(rec["reachable"])
        self.assertTrue(rec["read_only"])
        self.assertFalse(rec["login"])
        self.assertFalse(rec["betting"])


if __name__ == "__main__":
    unittest.main()
