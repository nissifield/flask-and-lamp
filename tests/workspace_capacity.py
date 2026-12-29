"""Summarise a lab trace. Does not probe a host or declare supported hardware."""
import argparse
import csv
import json
import math
from pathlib import Path
from statistics import median
from tempfile import TemporaryDirectory
import unittest

TRIAL_SECONDS = 15 * 60
WORKLOADS = ("core", "editing", "lesson")
FIELDS = ("second", "used_mib", "cpu_percent", "free_mib", "upload_mbps",
          "download_mbps", "kolibri_ms", "edit_ms")


def summarize(rows, workload, *, trial=False):
    """Use a matched one-second series, excluding the first minute from steady state."""
    if workload not in WORKLOADS:
        raise ValueError("Unknown workload")
    metrics = FIELDS[1:-1] if workload == "core" else FIELDS[1:]
    series = {key: [] for key in metrics}
    for index, row in enumerate(rows):
        if trial and index >= TRIAL_SECONDS:
            raise ValueError("Trial exceeds 15 minutes")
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
    if trial and seconds != TRIAL_SECONDS:
        raise ValueError("Incomplete trial")
    if seconds < 120:
        raise ValueError("Need a minute each of startup and steady-state samples")
    return {
        "schema": 1, "status": "observation-only", "workload": workload, "seconds": seconds,
        "metrics": {key: {"min": min(values), "peak": max(values),
                          "steady_median": median(values[60:]),
                          "steady_p95": sorted(values[60:])[math.ceil(.95 * (seconds - 60)) - 1]}
                    for key, values in series.items()},
    }


def read_trace(path, workload, *, trial=False):
    with path.open(newline="", encoding="utf-8") as stream:
        rows = csv.DictReader(stream, strict=True)
        if tuple(rows.fieldnames or ()) != FIELDS:
            raise ValueError("Invalid or duplicate columns")
        return summarize(rows, workload, trial=trial)


def compare(core, editing, lesson):
    """Compare one matched trio against provisional latency targets only."""
    if editing.samefile(lesson):
        raise ValueError("Supply separate editing and call traces")
    runs = {name: read_trace(path, name, trial=True)
            for name, path in zip(WORKLOADS, (core, editing, lesson))}
    baseline = runs["core"]["metrics"]["kolibri_ms"]["steady_p95"]
    if baseline == 0:
        raise ValueError("Cannot compare against a zero lesson latency")
    comparisons = {}
    for name in ("editing", "lesson"):
        metrics = runs[name]["metrics"]
        ratio = metrics["kolibri_ms"]["steady_p95"] / baseline
        impact = (ratio - 1) * 100
        if not math.isfinite(impact):
            raise ValueError("Invalid latency comparison")
        comparisons[name] = {
            "kolibri_p95_change_percent": round(impact, 3),
            "kolibri_p95_within_25_percent_increase": ratio <= 1.25,
            "edit_p95_under_1000_ms": metrics["edit_ms"]["steady_p95"] < 1000,
        }
    return {"schema": 1, "status": "observation-only", "runs": runs,
            "provisional_latency_checks": comparisons}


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


class TestComparison(unittest.TestCase):
    def setUp(self):
        folder = TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.paths = [Path(folder.name) / f"{name}.csv" for name in WORKLOADS]
        self.write(0, 100, "")
        self.write(1, 125, 999)
        self.write(2, 126, 1000)

    def write(self, index, latency, edit, seconds=900, header=FIELDS):
        with self.paths[index].open("w", newline="", encoding="utf-8") as stream:
            writer = csv.writer(stream)
            writer.writerow(header)
            for i in range(seconds):
                writer.writerow((i, 500, 50, 200, 6, 9, 5000 if i < 60 else latency, edit))

    def test_steady_state_limits(self):
        result = compare(*self.paths)
        self.assertEqual(result["status"], "observation-only")
        checks = result["provisional_latency_checks"]
        self.assertEqual(checks["editing"], {
            "kolibri_p95_change_percent": 25,
            "kolibri_p95_within_25_percent_increase": True,
            "edit_p95_under_1000_ms": True,
        })
        self.assertEqual(checks["lesson"]["kolibri_p95_change_percent"], 26)
        self.assertFalse(checks["lesson"]["kolibri_p95_within_25_percent_increase"])
        self.assertFalse(checks["lesson"]["edit_p95_under_1000_ms"])

    def test_reject_short_long_and_reused_runs(self):
        with self.assertRaises(ValueError):
            compare(self.paths[0], self.paths[1], self.paths[1])
        for seconds in (120, 899, 901):
            self.write(1, 125, 999, seconds=seconds)
            with self.assertRaises(ValueError):
                compare(*self.paths)

    def test_reject_invalid_baselines(self):
        for latency, edit in ((0, ""), (100, 999)):
            self.write(0, latency, edit)
            with self.assertRaises(ValueError):
                compare(*self.paths)
        self.write(0, 100, "", header=FIELDS + ("edit_ms",))
        with self.assertRaises(ValueError):
            read_trace(self.paths[0], "core")


class HostTraceTest(unittest.TestCase):
    def test_interval(self):
        from workspace_host import interval
        first = (400, 200, 20, 30, 500, 100)
        last = (500, 240, 640, 700, 250500, 125100)
        self.assertEqual(interval(first, last, 1), (640, 60, 700, 2, 1))
        for elapsed in (0, 1.5):
            with self.assertRaises(ValueError):
                interval(first, last, elapsed)
        with self.assertRaises(ValueError):
            interval(first, (*last[:-1], 0), 1)

    def test_join(self):
        from workspace_host import join
        host = [list(FIELDS[:6])] + [[str(i), "300", "75", "100", "2", "1"] for i in range(900)]
        client = [["second", "kolibri_ms", "edit_ms"]] + [[str(i), "80", "99"] for i in range(900)]
        self.assertEqual(join(iter(host), iter(client), "editing")[-1], [899, 300, 75, 100, 2, 1, 80, 99])
        for invalid in (client[1:], client[:-1], client + [[]],
                        client[:-1] + [["899", "nan", "99"]], client[:-1] + [["898", "300", "1"]]):
            with self.assertRaises(ValueError):
                join(iter(host), iter(invalid), "lesson")
        with self.assertRaises(ValueError):
            join(iter(host), iter(client), "core")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("workload", nargs="?", choices=WORKLOADS)
    parser.add_argument("trace", nargs="?", type=Path)
    parser.add_argument("--compare", nargs=3, type=Path, metavar=("CORE", "EDITING", "LESSON"),
                        help="Compare three matched 15-minute CSV traces")
    args = parser.parse_args()
    if args.compare and args.workload:
        parser.error("Choose a single workload or --compare")
    if not args.compare and not args.workload:
        unittest.main()
    if not args.compare and not args.trace:
        parser.error("Supply a lab CSV")
    try:
        result = compare(*args.compare) if args.compare else read_trace(args.trace, args.workload)
        print(json.dumps(result, indent=2, allow_nan=False))
    except (OSError, TypeError, ValueError, csv.Error):
        parser.error("Incomplete or invalid lab trace. Check docs/workspace-validation.md.")
