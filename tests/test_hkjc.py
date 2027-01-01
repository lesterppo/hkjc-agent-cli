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



class TestFixtures(unittest.TestCase):
    """fixtures/*.jsonl are trimmed real outputs (2027-01-01); every line
    must stay valid JSON with a type field. See fixtures/README.md."""

    def test_fixtures_valid_jsonl(self):
        fx = sorted((ROOT / "fixtures").glob("*.jsonl"))
        self.assertGreaterEqual(len(fx), 7)
        for path in fx:
            lines = [ln for ln in path.read_text(encoding="utf-8").splitlines() if ln.strip()]
            self.assertTrue(lines, path.name)
            for ln in lines:
                rec = json.loads(ln)
                self.assertIn("type", rec, path.name)


class TestParsers(unittest.TestCase):
    """bin/hkjc has no .py suffix; load it as a module to unit-test the
    pure helpers without network. Command functions emit to stdout and
    call gql()/_fetch(); monkeypatch those in tests, never hit network."""

    @classmethod
    def setUpClass(cls):
        import importlib.machinery
        import importlib.util
        loader = importlib.machinery.SourceFileLoader("hkjc_cli", str(HKJC))
        spec = importlib.util.spec_from_loader("hkjc_cli", loader)
        cls.m = importlib.util.module_from_spec(spec)
        loader.exec_module(cls.m)

    def test_num(self):
        self.assertEqual(self.m.num("75.50"), 75.5)
        self.assertEqual(self.m.num("11"), 11)
        self.assertIsNone(self.m.num(None))

    def test_validators(self):
        self.assertEqual(self.m.v_venue("st"), "ST")
        with self.assertRaises(self.m.BadInput):
            self.m.v_venue("XX")
        with self.assertRaises(self.m.BadInput):
            self.m.v_date("2027-13-01")
        with self.assertRaises(self.m.BadInput):
            self.m.v_race(99)

    def test_next_marksix_is_tue_thu_sat(self):
        rec = self.m.next_marksix({"draw_date": "2026-12-27"})  # a Sunday
        self.assertTrue(rec["derived"])
        self.assertIn(rec["weekday"], ("Tue", "Thu", "Sat"))

    def test_fixture_month_parses_calendar_html(self):
        html = ('<td class="calendar"><span class="f_fs14">6</span>'
                '<img alt="HV"><img alt="N"> (9)</td>')
        orig = self.m._fetch
        self.m._fetch = lambda url, body=None: html
        try:
            out = self.m.fixture_month(2027, 1)
        finally:
            self.m._fetch = orig
        self.assertEqual(out[0]["date"], "2027-01-06")
        self.assertEqual(out[0]["venue"], "HV")
        self.assertEqual(out[0]["session"], "night")
        self.assertEqual(out[0]["races"], 9)


if __name__ == "__main__":
    unittest.main()
