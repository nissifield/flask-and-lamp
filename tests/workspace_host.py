"""Collect aggregate Linux lab readings, then join a separate timed client trace."""
import argparse
import csv
from pathlib import Path
import shutil
import sys
import time

from workspace_capacity import FIELDS, TRIAL_SECONDS, summarize


def snapshot(storage, interface, proc=Path("/proc")):
    # Linux includes guest ticks in user/nice. Never add them twice.
    with (proc / "stat").open() as stream:
        label, *ticks = stream.readline().split()
    if label != "cpu" or len(ticks) < 8:
        raise ValueError("CPU counters unavailable")
    cpu = list(map(int, ticks[:8]))
    memory = {}
    for line in (proc / "meminfo").read_text().splitlines():
        key, _, value = line.partition(":")
        if key in ("MemTotal", "MemAvailable"):
            size, unit = value.split()
            if unit != "kB":
                raise ValueError("Expected memory counters in KiB")
            memory[key] = int(size)
    used = memory["MemTotal"] - memory["MemAvailable"]
    for line in (proc / "net/dev").read_text().splitlines()[2:]:
        name, _, counters = line.partition(":")
        if name.strip() == interface:
            fields = counters.split()
            return (sum(cpu), cpu[3] + cpu[4], used / 1024, shutil.disk_usage(storage).free / 2**20,
                    int(fields[8]), int(fields[0]))
    raise ValueError("No matching interface")


def interval(previous, current, elapsed):
    total, idle, used, free, sent, received = current
    ticks, waiting = total - previous[0], idle - previous[1]
    up, down = sent - previous[4], received - previous[5]
    if (not 0.8 <= elapsed <= 1.2 or ticks <= 0 or not 0 <= waiting <= ticks
            or min(used, free, up, down) < 0):
        raise ValueError("Counter reset or missing sample")
    return (used, 100 * (ticks - waiting) / ticks, free, 8e-6 * up / elapsed, 8e-6 * down / elapsed)


def collect(storage, interface, seconds):
    if not storage.is_dir() or not 1 <= seconds <= TRIAL_SECONDS:
        raise ValueError("Invalid storage directory or duration")
    previous = snapshot(storage, interface)
    start = last = time.monotonic()
    rows = []
    for i in range(seconds):
        time.sleep(max(0, start + i + 1 - time.monotonic()))
        current = snapshot(storage, interface)
        now = time.monotonic()
        rows.append((i, *[round(x, 4) for x in interval(previous, current, now - last)]))
        previous, last = current, now
    return rows


def join(host, client, workload):
    # Only emit numeric fields after validating every row. Never copy free text.
    if next(host, None) != list(FIELDS[:6]) or next(client, None) != ["second", *FIELDS[6:]]:
        raise ValueError("Unexpected header")
    rows = []
    for i in range(TRIAL_SECONDS):
        a, b = next(host, []), next(client, [])
        if len(a) != 6 or len(b) != 3 or a[0] != str(i) or b[0] != str(i):
            raise ValueError("Mismatched intervals")
        rows.append(dict(zip(FIELDS, a + b[1:])))
    if next(host, None) is not None or next(client, None) is not None:
        raise ValueError("Unexpected additional data")
    summarize(rows, workload, trial=True)
    return [[int(row["second"]), *[float(row[k]) if row[k] else "" for k in FIELDS[1:]]]
            for row in rows]


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    modes = parser.add_subparsers(dest="mode", required=True)
    read = modes.add_parser("collect")
    read.add_argument("storage", type=Path)
    read.add_argument("interface")
    read.add_argument("--seconds", type=int, default=TRIAL_SECONDS)
    pair = modes.add_parser("join")
    pair.add_argument("workload", choices=("core", "editing", "lesson"))
    pair.add_argument("host", type=Path)
    pair.add_argument("client", type=Path)
    args = parser.parse_args()
    try:
        if args.mode == "collect":
            rows = collect(args.storage, args.interface, args.seconds)
            header = FIELDS[:6]
        else:
            with args.host.open(newline="", encoding="utf-8") as a, args.client.open(newline="", encoding="utf-8") as b:
                rows = join(csv.reader(a, strict=True), csv.reader(b, strict=True), args.workload)
            header = FIELDS
    except (OSError, ValueError, KeyError, IndexError, csv.Error):
        sys.exit("No trace produced. Check the storage, interface, counters and matching times in docs/workspace-validation.md.")
    output = csv.writer(sys.stdout)
    output.writerow(header)
    output.writerows(rows)
