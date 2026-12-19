import argparse
import contextlib
import io
import json
import unittest
from unittest.mock import patch

import health_monitor as hm


class HealthMonitorTests(unittest.TestCase):
    def test_cpu_uses_first_eight_counters_only(self):
        self.assertEqual(hm.cpu_counters("cpu 10 5 5 50 10 2 3 5 100 200\n"), (90, 60))

    def test_cpu_delta(self):
        self.assertEqual(hm.cpu_usage((100, 50), (200, 125)), 25)

    def test_invalid_cpu_delta(self):
        with self.assertRaises(ValueError):
            hm.cpu_usage((100, 50), (100, 50))

    def test_memory_available(self):
        self.assertEqual(hm.memory_usage("MemTotal: 1000 kB\nMemAvailable: 600 kB\n"), 40)

    def test_invalid_memory(self):
        with self.assertRaises(ValueError):
            hm.memory_usage("MemTotal: 1000 kB\n")

    def test_threshold_boundary(self):
        self.assertEqual(hm.warnings_for({"cpu": 80, "memory": 25}, {"cpu": 80, "memory": 85}), ["cpu"])

    def test_invalid_percentage(self):
        for value in ("0", "101", "nan", "inf"):
            with self.subTest(value=value), self.assertRaises(argparse.ArgumentTypeError):
                hm.bounded_percent(value)

    def test_human_uptime(self):
        self.assertEqual(hm.human_uptime(90060), "1d 1h 1m")

    def test_json_normal_exit(self):
        metrics = {"cpu_percent": 12.5, "memory_percent": 40.1,
                   "disk_percent": 30.0, "uptime_seconds": 3600}
        with patch.object(hm, "collect_metrics", return_value=metrics), contextlib.redirect_stdout(io.StringIO()) as out:
            self.assertEqual(hm.main(["--json"]), 0)
            result = json.loads(out.getvalue())
            self.assertEqual(result["status"], "OK")
            self.assertEqual(result["metrics"]["cpu_percent"], 12.5)

    def test_warning_exit(self):
        metrics = {"cpu_percent": 81.0, "memory_percent": 40.0,
                   "disk_percent": 30.0, "uptime_seconds": 1}
        with patch.object(hm, "collect_metrics", return_value=metrics), contextlib.redirect_stdout(io.StringIO()):
            self.assertEqual(hm.main([]), 1)

    def test_collection_error(self):
        with patch.object(hm, "collect_metrics", side_effect=OSError("bad path")), contextlib.redirect_stderr(io.StringIO()) as out:
            self.assertEqual(hm.main([]), 2)
            self.assertIn("bad path", out.getvalue())


if __name__ == "__main__":
    unittest.main()
