# Linux Server Health Monitor

A small command-line utility for checking basic Linux system health. It reports CPU activity, memory use, filesystem use, and uptime. It is read-only and requires no administrator privileges or third-party Python packages.

## Features

- Samples CPU counters from `/proc/stat` over a short interval.
- Estimates memory usage using `MemAvailable` from `/proc/meminfo`.
- Checks storage usage for a selected filesystem path.
- Reads uptime from `/proc/uptime`.
- Supports configurable warning thresholds and JSON output.
- Returns meaningful exit codes for use in automation.

## Quick start

Requires Linux (for example, Ubuntu running in VirtualBox) and Python 3.8 or later.

```bash
python3 health_monitor.py
python3 health_monitor.py --json
python3 health_monitor.py --path / --cpu-warning 75 --memory-warning 80 --disk-warning 85
python3 health_monitor.py --help
```

Illustrative output (your measurements will differ):

```text
Linux Server Health Monitor
CPU:    12.5%
Memory: 40.1%
Disk:   30.0% (/)
Uptime: 0d 1h 0m
Status: OK
```

Exit codes:

| Code | Meaning |
| --- | --- |
| 0 | All measured resources are below the warning thresholds. |
| 1 | At least one threshold was met or exceeded. |
| 2 | Invalid input or a metric could not be collected. |

## Tests

```bash
python3 -m unittest discover -s tests -v
```

Tests cover CPU and memory calculations, warning boundaries, option validation, JSON output and exit codes. A GitHub Actions workflow runs the tests on pushes and pull requests.

## Design notes

A single CPU reading cannot show current utilization; the script calculates the change between two cumulative readings. Memory availability accounts for memory that Linux can reclaim. Disk utilization covers the filesystem containing the selected path, not every mounted disk.

This is a one-shot learning tool, not a production monitoring agent. It does not collect network traffic, run continuously, send alerts or retain measurements.

## Learning roadmap

- [ ] Run the program on an Ubuntu virtual machine and inspect the raw `/proc` files.
- [ ] Test a warning threshold and explain the exit status.
- [ ] Add a new metric, such as system load average, and write its unit test.
- [ ] Document findings and commit the improvements.

This is an independent, AI-assisted starter project for hands-on Linux and Python practice. No private coursework or proprietary training material is included.
