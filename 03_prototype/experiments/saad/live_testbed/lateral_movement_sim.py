#!/usr/bin/env python3
"""
Synthetic lateral-movement generator — chapter3_methodology.md §3.6.4:
"A synthetic lateral movement is simulated by configuring svc_frontend to
call svc_db at 10x its normal rate."

There's no real call path from svc_frontend to svc_db in this testbed (both
are just http-echo placeholders — see ../../mtd_controller/k8s/01-topology.yaml) — "configuring svc_frontend to
call svc_db" isn't something to script against an app that doesn't make
that call. This instead generates the *authorization request pattern* a
compromised svc_frontend calling svc_db at 10x its baseline rate would
produce against Keto, which is what SAAD's CUSUM check actually watches
(a per-service-pair request rate) — raise baseline_rps to whatever the
real baseline becomes once an actual frontend->db call path exists.

Targets only the local minikube cluster.
"""

import argparse
import subprocess
import sys
import time

import requests

KETO_NAMESPACE = "services"
SUBJECT = "svc-frontend"
OBJECT = "svc-db"


def minikube_ip() -> str:
    return subprocess.run(["minikube", "ip"], capture_output=True, text=True, check=True).stdout.strip()


def send_check(keto_write_url: str, subject: str, obj: str) -> None:
    try:
        requests.post(
            f"{keto_write_url}/relation-tuples/check",
            json={"namespace": KETO_NAMESPACE, "object": obj, "relation": "can_call", "subject_id": subject},
            timeout=1,
        )
    except requests.RequestException:
        pass


def run(keto_write_url: str, baseline_rps: float, multiplier: float, duration_s: float) -> None:
    rate = baseline_rps * multiplier
    interval = 1.0 / rate if rate > 0 else 1.0
    stop_at = time.monotonic() + duration_s
    sent = 0
    while time.monotonic() < stop_at:
        send_check(keto_write_url, SUBJECT, OBJECT)
        sent += 1
        time.sleep(interval)
    print(f"sent {sent} checks for {SUBJECT}->{OBJECT} at ~{rate:.1f} req/s over {duration_s}s")


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--keto-write-url", default="http://localhost:4467", help="port-forward first: kubectl port-forward svc/keto 4467:4467")
    parser.add_argument("--baseline-rps", type=float, default=1.0, help="observed normal svc_frontend->svc_db request rate")
    parser.add_argument("--multiplier", type=float, default=10.0)
    parser.add_argument("--duration", type=float, default=60.0)
    args = parser.parse_args()

    run(args.keto_write_url, args.baseline_rps, args.multiplier, args.duration)
    return 0


if __name__ == "__main__":
    sys.exit(main())
