#!/usr/bin/env python3
"""Read-only health check for a Linux machine. Uses only Python's standard library."""

import argparse
import json
import math
from pathlib import Path
import shutil
import sys
import time


def cpu_counters(proc_stat):
    """Return total and idle CPU ticks from the aggregate /proc/stat line."""
    fields = proc_stat.splitlines()[0].split()
    if len(fields) < 5 or fields[0] != "cpu":
        raise ValueError("Missing aggregate CPU counters")
    # The first eight counters exclude guest time, which is already in user/nice.
    ticks = [int(value) for value in fields[1:9]]
    idle = ticks[3] + (ticks[4] if len(ticks) > 4 else 0)
    return sum(ticks), idle


def cpu_usage(before, after):
    """Calculate percentage of CPU time spent doing work between two samples."""
    total_delta = after[0] - before[0]
    idle_delta = after[1] - before[1]
    if total_delta <= 0 or not 0 <= idle_delta <= total_delta:
        raise ValueError("Invalid CPU sample; try another sample interval")
    return 100 * (total_delta - idle_delta) / total_delta


def memory_usage(proc_meminfo):
    """Use MemAvailable so reclaimable cache does not inflate memory usage."""
    values = {}
    for line in proc_meminfo.splitlines():
        key, _, content = line.partition(":")
        if key in ("MemTotal", "MemAvailable"):
            values[key] = int(content.split()[0])
    total = values.get("MemTotal", 0)
    available = values.get("MemAvailable", -1)
    if total <= 0 or not 0 <= available <= total:
        raise ValueError("Missing or invalid memory counters")
    return 100 * (total - available) / total


def disk_usage(path):
    """Return percentage of filesystem storage used at the supplied path."""
    usage = shutil.disk_usage(path)
    if usage.total <= 0:
        raise ValueError("Invalid filesystem size")
    return 100 * usage.used / usage.total


def warnings_for(metrics, thresholds):
    """Return warning identifiers when a metric meets or exceeds its limit."""
    return [name for name, threshold in thresholds.items() if metrics[name] >= threshold]


def bounded_percent(value):
    number = float(value)
    if not math.isfinite(number) or not 0 < number <= 100:
        raise argparse.ArgumentTypeError("threshold must be greater than 0 and at most 100")
    return number


def sample_interval(value):
    number = float(value)
    if not math.isfinite(number) or not 0.1 <= number <= 60:
        raise argparse.ArgumentTypeError("sample interval must be between 0.1 and 60 seconds")
    return number


def collect_metrics(path, interval):
    first = cpu_counters(Path("/proc/stat").read_text())
    time.sleep(interval)
    second = cpu_counters(Path("/proc/stat").read_text())
    return {
        "cpu_percent": cpu_usage(first, second),
        "memory_percent": memory_usage(Path("/proc/meminfo").read_text()),
        "disk_percent": disk_usage(path),
        "uptime_seconds": int(float(Path("/proc/uptime").read_text().split()[0])),
    }


def human_uptime(seconds):
    days, remaining = divmod(seconds, 86400)
    hours, remaining = divmod(remaining, 3600)
    minutes = remaining // 60
    return f"{days}d {hours}h {minutes}m"


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--path", default="/", help="path on the filesystem to check")
    parser.add_argument("--cpu-warning", type=bounded_percent, default=80.0)
    parser.add_argument("--memory-warning", type=bounded_percent, default=85.0)
    parser.add_argument("--disk-warning", type=bounded_percent, default=90.0)
    parser.add_argument("--sample-seconds", type=sample_interval, default=1.0)
    parser.add_argument("--json", action="store_true", help="print a JSON report")
    args = parser.parse_args(argv)

    thresholds = {
        "cpu_percent": args.cpu_warning,
        "memory_percent": args.memory_warning,
        "disk_percent": args.disk_warning,
    }
    try:
        metrics = collect_metrics(args.path, args.sample_seconds)
    except (OSError, ValueError, IndexError) as error:
        print(f"Health check failed: {error}", file=sys.stderr)
        return 2

    warnings = warnings_for(metrics, thresholds)
    metrics = {key: round(value, 1) if key.endswith("_percent") else value
               for key, value in metrics.items()}
    status = "WARNING" if warnings else "OK"
    if args.json:
        print(json.dumps({"status": status, "metrics": metrics,
                          "thresholds": thresholds, "warnings": warnings}, indent=2))
    else:
        print("Linux Server Health Monitor")
        print(f"CPU:    {metrics['cpu_percent']:.1f}%")
        print(f"Memory: {metrics['memory_percent']:.1f}%")
        print(f"Disk:   {metrics['disk_percent']:.1f}% ({args.path})")
        print(f"Uptime: {human_uptime(metrics['uptime_seconds'])}")
        print(f"Status: {status}")
        for name in warnings:
            print(f"  {name} met or exceeded {thresholds[name]:g}%")
    return 1 if warnings else 0


if __name__ == "__main__":
    sys.exit(main())
