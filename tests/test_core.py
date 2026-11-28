import json
import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from insomnia_core import (  # noqa: E402
    MAX_SESSION_SECONDS,
    Config,
    Session,
    battery_verdict,
    format_countdown,
    format_human,
    parse_duration,
)


class FakeClock:
    def __init__(self):
        self.now = 1000.0

    def __call__(self):
        return self.now


class ParseDurationTests(unittest.TestCase):
    def test_bare_number_is_minutes(self):
        self.assertEqual(parse_duration("90"), 5400)

    def test_units(self):
        self.assertEqual(parse_duration("2h"), 7200)
        self.assertEqual(parse_duration("1h30m"), 5400)
        self.assertEqual(parse_duration("1d 4h"), 100800)
        self.assertEqual(parse_duration("45s"), 45)
        self.assertEqual(parse_duration(" 2H 5M "), 7500)

    def test_clock_form(self):
        self.assertEqual(parse_duration("1:30"), 5400)
        with self.assertRaises(ValueError):
            parse_duration("1:75")

    def test_rejects_bad_input(self):
        for text in ["", "abc", "0", "0m", "2x", "1h1h", "-5", "31d"]:
            with self.subTest(text=text), self.assertRaises(ValueError):
                parse_duration(text)

    def test_thirty_days_is_allowed(self):
        self.assertEqual(parse_duration("30d"), MAX_SESSION_SECONDS)


class FormatTests(unittest.TestCase):
    def test_countdown(self):
        self.assertEqual(format_countdown(299.2), "05:00")
        self.assertEqual(format_countdown(3899), "1:04:59")
        self.assertEqual(format_countdown(2 * 86400 + 3 * 3600 + 5), "2d 3h")
        self.assertEqual(format_countdown(0), "00:00")
        self.assertEqual(format_countdown(-4), "00:00")

    def test_human(self):
        self.assertEqual(format_human(3900), "1 h 5 min")
        self.assertEqual(format_human(3600), "1 h")
        self.assertEqual(format_human(2700), "45 min")
        self.assertEqual(format_human(30), "30 s")
        self.assertEqual(format_human(86400), "1 d")


class SessionTests(unittest.TestCase):
    def setUp(self):
        self.clock = FakeClock()
        self.session = Session(self.clock)

    def test_countdown_and_expiry(self):
        self.session.start(60)
        self.assertTrue(self.session.active)
        self.clock.now += 59
        self.assertFalse(self.session.expired())
        self.assertAlmostEqual(self.session.remaining(), 1)
        self.clock.now += 1
        self.assertTrue(self.session.expired())
        self.assertEqual(self.session.remaining(), 0)

    def test_extend(self):
        self.session.start(60)
        self.session.extend(60)
        self.assertAlmostEqual(self.session.remaining(), 120)

    def test_extend_cap(self):
        self.session.start(MAX_SESSION_SECONDS - 10)
        with self.assertRaises(ValueError):
            self.session.extend(11)

    def test_cannot_start_twice_or_extend_idle(self):
        with self.assertRaises(RuntimeError):
            self.session.extend(10)
        self.session.start(10)
        with self.assertRaises(RuntimeError):
            self.session.start(10)

    def test_end(self):
        self.session.start(10)
        self.session.end()
        self.assertFalse(self.session.active)
        self.assertFalse(self.session.expired())
        self.assertIsNone(self.session.wall_end_time())


class BatteryTests(unittest.TestCase):
    def verdict(self, percent, on_battery=True, engaged=False, end_below=10):
        return battery_verdict(percent, on_battery, 40, end_below, engaged)

    def test_on_ac_does_nothing(self):
        v = self.verdict(5, on_battery=False)
        self.assertFalse(v.end_session)
        self.assertFalse(v.want_power_saver)

    def test_no_battery(self):
        self.assertFalse(self.verdict(None).want_power_saver)

    def test_power_saver_with_hysteresis(self):
        self.assertFalse(self.verdict(40).want_power_saver)
        self.assertTrue(self.verdict(39).want_power_saver)
        self.assertTrue(self.verdict(44, engaged=True).want_power_saver)
        self.assertFalse(self.verdict(45, engaged=True).want_power_saver)

    def test_end_floor(self):
        self.assertTrue(self.verdict(9).end_session)
        self.assertFalse(self.verdict(10).end_session)
        self.assertFalse(self.verdict(1, end_below=0).end_session)


class ConfigTests(unittest.TestCase):
    def test_round_trip_and_bad_values(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "sub" / "config.json"
            self.assertEqual(Config.load(path), Config())
            cfg = Config(default_minutes=90, keep_screen_on=True)
            cfg.save(path)
            self.assertEqual(Config.load(path), cfg)
            self.assertEqual(path.stat().st_mode & 0o777, 0o600)
            path.write_text(json.dumps({"default_minutes": "lots", "end_below": 500, "keep_screen_on": 1}))
            loaded = Config.load(path)
            self.assertEqual(loaded.default_minutes, 60)
            self.assertEqual(loaded.end_below, 100)
            self.assertFalse(loaded.keep_screen_on)
            path.write_text("not json")
            self.assertEqual(Config.load(path), Config())


if __name__ == "__main__":
    unittest.main()
