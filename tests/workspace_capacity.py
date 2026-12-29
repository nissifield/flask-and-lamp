"""Summarise a lab trace. Does not probe a host or declare supported hardware."""
import argparse
import csv
import json
import math
from pathlib import Path
from statistics import median
import unittest

WORKLOADS = ("core", "editing", "lesson")
FIELDS = ("second", "used_mib", "cpu_percent", "free_mib", "upload_mbps",
          "download_mbps", "kolibri_ms", "edit_ms")


def summarize(rows, workload):
    """Use a matched one-second series, excluding the first minute from steady state."""
    if workload not in WORKLOADS:
        raise ValueError("Unknown workload")
    metrics = FIELDS[1:-1] if workload == "core" else FIELDS[1:]
    series = {key: [] for key in metrics}
    for index, row in enumerate(rows):
        if tuple(row) != FIELDS or row["second"] != str(index):
            raise ValueError("Invalid columns or sampling gap")
        if workload == "core" and row["edit_ms"] != "":
            raise ValueError("Expected an empty edit_ms for the baseline")
        for key in metrics:
            value = float(row[key])
            if not math.isfinite(value) or value < 0 or (key == "cpu_percent" and value > 100):
                raise ValueError("Invalid measurement")
            series[key].append(value)
    seconds = len(series["used_mib"])
    if seconds < 120:
        raise ValueError("Need a minute each of startup and steady-state samples")
    return {
        "schema": 1, "status": "observation-only", "workload": workload, "seconds": seconds,
        "metrics": {key: {"min": min(values), "peak": max(values),
                          "steady_median": median(values[60:]),
                          "steady_p95": sorted(values[60:])[math.ceil(.95 * (seconds - 60)) - 1]}
                    for key, values in series.items()},
    }


class TestTrace(unittest.TestCase):
    def setUp(self):
        self.samples = [dict(zip(FIELDS, map(str, (i, 5000 - i, 50, 200, 6, 9, 20, i))))
                        for i in range(120)]

    def test_summary(self):
        result = summarize(self.samples, "lesson")
        self.assertEqual(result["status"], "observation-only")
        self.assertEqual(result["metrics"]["edit_ms"]["steady_p95"], 116)
        self.assertEqual(result["metrics"]["used_mib"]["peak"], 5000)
        self.assertEqual(result["metrics"]["used_mib"]["steady_median"], 4910.5)
        for row in self.samples:
            row["edit_ms"] = ""
        self.assertNotIn("edit_ms", summarize(self.samples, "core")["metrics"])

    def test_invalid(self):
        for rows in (self.samples[1:], self.samples[:-1]):
            with self.assertRaises(ValueError):
                summarize(rows, "editing")
        for bad in ("nan", "inf", "-1", "101", ""):
            self.samples[0]["cpu_percent"] = bad
            with self.assertRaises(ValueError):
                summarize(self.samples, "lesson")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("workload", nargs="?", choices=WORKLOADS)
    parser.add_argument("trace", nargs="?", type=Path)
    args = parser.parse_args()
    if not args.workload and not args.trace:
        unittest.main()
    if not args.trace:
        parser.error("Supply a lab CSV")
    try:
        with args.trace.open(newline="") as stream:
            print(json.dumps(summarize(csv.DictReader(stream), args.workload), indent=2))
    except (OSError, TypeError, ValueError, csv.Error):
        parser.error("Incomplete or invalid lab trace. Check the format in docs/workspace.md.")
