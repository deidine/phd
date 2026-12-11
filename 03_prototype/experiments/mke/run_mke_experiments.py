#!/usr/bin/env python3
"""
MKE evaluation harness — implements chapter3_methodology.md §3.6.3,
Experiments 1-3, against the local minikube testbed only (never a
third-party host — this is the author's own cluster, a defensive-research
self-test of their own MTD controller).

Prerequisites (see README.md for exact commands): minikube cluster up,
../../mtd_controller/k8s/*.yaml applied, Keto installed and reachable, the
mtd-controller image built and loaded, nmap installed.

Produces:
  mke_results.csv       — one row per (scenario, condition, rep)
  mke_results_summary.md — mean +/- stdev table, same shape as the
                            thesis's Table 1 (chapter4_results.md)

Usage:
  python run_mke_experiments.py --reps 30 --out-dir ./results
"""

import argparse
import re
import statistics
import subprocess
import sys
import time
from dataclasses import dataclass
from pathlib import Path

import requests

PORT_RANGE = "30000-32767"
ROTATION_INTERVAL_S = 60  # must match mtd_controller.py's ROTATION_INTERVAL


def minikube_ip() -> str:
    return subprocess.run(
        ["minikube", "ip"], capture_output=True, text=True, check=True
    ).stdout.strip()


def set_mtd_active(active: bool) -> None:
    replicas = "1" if active else "0"
    subprocess.run(
        ["kubectl", "scale", "deployment/mtd-controller", f"--replicas={replicas}"],
        check=True,
    )
    if active:
        # Let the first rotation happen before timing starts, so "MTD
        # active" never accidentally measures the brief window before any
        # rotation has occurred yet.
        time.sleep(5)
    else:
        time.sleep(2)


def _first_open_port(nmap_grepable_output: str) -> int | None:
    for line in nmap_grepable_output.splitlines():
        m = re.search(r"(\d+)/open", line)
        if m:
            return int(m.group(1))
    return None


def port_scan(ip: str) -> float:
    """Experiment 1/2 core: time (s) from scan start to first open port found."""
    start = time.monotonic()
    proc = subprocess.run(
        ["nmap", "-p", PORT_RANGE, "--open", "-oG", "-", ip],
        capture_output=True, text=True,
    )
    port = _first_open_port(proc.stdout)
    return time.monotonic() - start if port is not None else float("nan")


def service_enumeration(ip: str) -> float:
    """port_scan, then -sV version/banner fingerprinting on the port found."""
    start = time.monotonic()
    proc = subprocess.run(
        ["nmap", "-p", PORT_RANGE, "--open", "-sV", "-oG", "-", ip],
        capture_output=True, text=True,
    )
    port = _first_open_port(proc.stdout)
    return time.monotonic() - start if port is not None else float("nan")


def exploit_attempt(ip: str) -> float:
    """
    Proxy for 'successful exploitation': find an open port, then actually
    receive an application-layer response from it (http-echo's fixed text)
    rather than just completing a TCP handshake — i.e. the attacker reached
    the service, not just the port.
    """
    start = time.monotonic()
    proc = subprocess.run(
        ["nmap", "-p", PORT_RANGE, "--open", "-oG", "-", ip],
        capture_output=True, text=True,
    )
    port = _first_open_port(proc.stdout)
    if port is None:
        return float("nan")
    try:
        requests.get(f"http://{ip}:{port}/", timeout=2)
    except requests.RequestException:
        return float("nan")
    return time.monotonic() - start


SCENARIOS = {
    "port_scan": port_scan,
    "service_enumeration": service_enumeration,
    "exploit_attempt": exploit_attempt,
}


@dataclass
class RotationEvent:
    rotation_time: float
    name: str
    old_port: int
    new_port: int


def pull_rotation_log() -> list[RotationEvent]:
    """Copies /var/log/mtd/rotation.log out of the controller pod and parses it."""
    pod = subprocess.run(
        ["kubectl", "get", "pod", "-l", "app=mtd-controller", "-o", "jsonpath={.items[0].metadata.name}"],
        capture_output=True, text=True, check=True,
    ).stdout.strip()
    if not pod:
        return []
    tmp = Path("/tmp/rotation.log")
    result = subprocess.run(
        ["kubectl", "cp", f"default/{pod}:/var/log/mtd/rotation.log", str(tmp)],
        capture_output=True, text=True,
    )
    if result.returncode != 0 or not tmp.exists():
        return []
    events = []
    for line in tmp.read_text().splitlines():
        parts = line.strip().split(",")
        if len(parts) != 4:
            continue
        events.append(RotationEvent(float(parts[0]), parts[1], int(parts[2]), int(parts[3])))
    return events


def run_scenario_matrix(ip: str, reps: int, out_rows: list[dict]) -> None:
    for condition, active in (("no_mtd", False), ("mtd_active", True)):
        set_mtd_active(active)
        for scenario_name, fn in SCENARIOS.items():
            for rep in range(1, reps + 1):
                duration = fn(ip)
                out_rows.append(
                    {"scenario": scenario_name, "condition": condition, "rep": rep, "seconds": duration}
                )
                print(f"[{condition}] {scenario_name} rep {rep}/{reps}: {duration:.2f}s")


def run_slow_scan(ip: str, reps: int, out_rows: list[dict], probe_interval: float, max_seconds: float) -> None:
    """
    Experiment 3 — attacker rate-limits to one probe every `probe_interval`
    seconds, scanning the port range sequentially instead of all at once.
    Tests whether MKE's 60s rotation completes before such a scan would.
    """
    set_mtd_active(True)
    ports = [p for p in range(30000, 32768)]
    for rep in range(1, reps + 1):
        start = time.monotonic()
        found_port = None
        probed = 0
        while time.monotonic() - start < max_seconds and probed < len(ports):
            port = ports[probed]
            probed += 1
            proc = subprocess.run(
                ["nmap", "-p", str(port), "--open", "-oG", "-", ip],
                capture_output=True, text=True,
            )
            if "/open" in proc.stdout:
                found_port = port
                break
            time.sleep(probe_interval)
        elapsed = time.monotonic() - start
        rotations_during_scan = int(elapsed // ROTATION_INTERVAL_S)
        out_rows.append(
            {
                "scenario": "slow_scan",
                "condition": "mtd_active",
                "rep": rep,
                "seconds": elapsed,
                "found_port": found_port,
                "rotations_during_scan": rotations_during_scan,
            }
        )
        print(
            f"[slow_scan] rep {rep}/{reps}: elapsed={elapsed:.1f}s "
            f"found_port={found_port} rotations_during_scan={rotations_during_scan}"
        )


def write_csv(rows: list[dict], path: Path) -> None:
    import csv

    fieldnames = sorted({k for row in rows for k in row})
    with path.open("w", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=fieldnames)
        writer.writeheader()
        writer.writerows(rows)


def write_summary(rows: list[dict], path: Path) -> None:
    groups: dict[tuple, list[float]] = {}
    for row in rows:
        if row["scenario"] == "slow_scan":
            continue
        key = (row["scenario"], row["condition"])
        groups.setdefault(key, []).append(row["seconds"])

    lines = ["| Scenario | Condition | MTTC (mean +/- stdev, s) | n |", "|---|---|---|---|"]
    for (scenario, condition), values in sorted(groups.items()):
        clean = [v for v in values if v == v]  # drop NaN (scan never found the port)
        mean = statistics.mean(clean) if clean else float("nan")
        stdev = statistics.stdev(clean) if len(clean) > 1 else 0.0
        lines.append(f"| {scenario} | {condition} | {mean:.1f} +/- {stdev:.1f} | {len(clean)}/{len(values)} |")
    path.write_text("\n".join(lines) + "\n")
    print("\n".join(lines))


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--reps", type=int, default=30)
    parser.add_argument("--out-dir", type=Path, default=Path("./results"))
    parser.add_argument("--skip-slow-scan", action="store_true")
    args = parser.parse_args()

    args.out_dir.mkdir(parents=True, exist_ok=True)
    ip = minikube_ip()
    print(f"Targeting local minikube node {ip} (this cluster only)")

    rows: list[dict] = []
    run_scenario_matrix(ip, args.reps, rows)
    if not args.skip_slow_scan:
        run_slow_scan(ip, args.reps, rows, probe_interval=5.0, max_seconds=180.0)

    write_csv(rows, args.out_dir / "mke_results.csv")
    write_summary(rows, args.out_dir / "mke_results_summary.md")

    rotation_events = pull_rotation_log()
    print(f"\n{len(rotation_events)} rotation events captured in rotation.log")

    return 0


if __name__ == "__main__":
    sys.exit(main())
