#!/usr/bin/env python3
"""
Legitimate-client traffic generator for the Service Disruption Rate (SDR)
metric — chapter3_methodology.md §3.6.2 ("% of legitimate requests failing
due to MTD", target < 1%).

Implements the Client Discovery Protocol described in §3.3.3: look up the
service's *current* port from Keto before every request, rather than
caching it — so a request only counts as "disrupted" if it fails even
though the client did the lookup correctly (e.g. it raced a rotation
mid-flight), not because it used a stale port on purpose.

Run concurrently with an MKE experiment (see README.md) for the whole test
window, then read the printed SDR off stdout, or --out-csv for a per-request
log.

Targets only the local minikube cluster this project stood up — not any
third-party host.
"""

import argparse
import csv
import subprocess
import sys
import time

import requests

SERVICE_NAME = "svc-frontend"
KETO_NAMESPACE = "services"
KETO_RELATION = "exposes_port"


def minikube_ip() -> str:
    return subprocess.run(
        ["minikube", "ip"], capture_output=True, text=True, check=True
    ).stdout.strip()


def current_port(keto_read_url: str, service_name: str) -> int | None:
    """Looks up the service's current NodePort from its Keto relation tuple."""
    try:
        resp = requests.get(
            f"{keto_read_url}/relation-tuples",
            params={
                "namespace": KETO_NAMESPACE,
                "object": service_name,
                "relation": KETO_RELATION,
            },
            timeout=2,
        )
        resp.raise_for_status()
        tuples = resp.json().get("relation_tuples", [])
        if not tuples:
            return None
        return int(tuples[0]["subject_id"])
    except (requests.RequestException, KeyError, ValueError, IndexError):
        return None


def run(duration_s: float, interval_s: float, node_ip: str, keto_read_url: str, out_csv):
    writer = csv.writer(out_csv) if out_csv else None
    if writer:
        writer.writerow(["timestamp", "port_looked_up", "outcome"])

    total = 0
    failed = 0
    start = time.monotonic()

    while time.monotonic() - start < duration_s:
        total += 1
        ts = time.time()
        port = current_port(keto_read_url, SERVICE_NAME)
        outcome = "fail_no_port"
        if port is not None:
            try:
                resp = requests.get(f"http://{node_ip}:{port}/", timeout=2)
                outcome = "ok" if resp.status_code == 200 else f"fail_http_{resp.status_code}"
            except requests.RequestException as e:
                outcome = f"fail_conn_{type(e).__name__}"

        if outcome != "ok":
            failed += 1
        if writer:
            writer.writerow([ts, port, outcome])

        time.sleep(interval_s)

    sdr = (failed / total) if total else float("nan")
    print(f"requests={total} failed={failed} SDR={sdr:.4%}")
    return sdr


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--duration", type=float, default=300.0, help="seconds to run (default 300 = 5 rotations at 60s)")
    parser.add_argument("--interval", type=float, default=0.5, help="seconds between requests")
    parser.add_argument("--node-ip", default=None, help="defaults to `minikube ip`")
    parser.add_argument("--keto-read-url", default="http://localhost:4466", help="port-forward keto's read API here first: kubectl port-forward svc/keto 4466:4466")
    parser.add_argument("--out-csv", type=argparse.FileType("w"), default=None)
    args = parser.parse_args()

    node_ip = args.node_ip or minikube_ip()
    run(args.duration, args.interval, node_ip, args.keto_read_url, args.out_csv)


if __name__ == "__main__":
    sys.exit(main())
