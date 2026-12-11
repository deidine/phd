#!/usr/bin/env python3
"""
SAAD offline evaluation on CIC-IDS2017 — chapter3_methodology.md §3.6.4,
replaces Table 2's projected F1/FPR with measured numbers.

Reuses ../../statistical_detector/detector.py unmodified. Three
"configurations" (Entropy only / CUSUM only / Entropy+CUSUM) are scored
from a *single* detector run rather than three separate ones: entropy and
CUSUM keep fully independent per-service/per-pair state inside
StatisticalDetector (confirmed by reading detector.py — update_cusum never
touches baseline_entropy or vice versa), so disabling one check never
changes what the other would have alerted on. Scoring which alert *types*
count is equivalent to running the detector three times with the other
check compiled out, at a third of the compute.

A window is "detected" if an alert of the scored type(s) fires for a
service that window flagged as under attack (per the adapter's
attack_services), within DETECTION_TOLERANCE_WINDOWS windows after the
attack starts in that window — mirrors §3.6.4's "within 60 seconds of the
attack start."
"""

import argparse
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "statistical_detector"))
from detector import StatisticalDetector  # noqa: E402

from cicids2017_adapter import windowed_batches  # noqa: E402

WINDOW_SECONDS = 10
DETECTION_TOLERANCE_WINDOWS = 6  # 60s / 10s


def run_detector(csv_paths: list[Path], window_seconds: int):
    """
    Runs StatisticalDetector over every window once, returning a timeline of
    (window_is_attack, attack_services, entropy_alert_services, cusum_alert_services) tuples.
    """
    detector = StatisticalDetector()
    timeline = []

    for batch in windowed_batches(csv_paths, window_seconds):
        detector.window_counts = batch.window_counts
        n_alerts_before = len(detector.alerts)
        detector.tick()
        new_alerts = detector.alerts[n_alerts_before:]

        entropy_services = {a.service for a in new_alerts if a.alert_type == "ENTROPY_DROP"}
        cusum_services = {a.service for a in new_alerts if a.alert_type == "CUSUM_SPIKE"}

        timeline.append((batch.is_attack, batch.attack_services, entropy_services, cusum_services))

    return timeline


def score(timeline, alert_services_for_window) -> dict:
    """
    alert_services_for_window(i) -> set of services alerted on in window i.
    A window is TP if it's an attack window and some service in
    attack_services[i] appears in the alerted set of window i..i+tolerance.
    """
    tp = fp = tn = fn = 0
    n = len(timeline)

    for i, (is_attack, attack_services, _, _) in enumerate(timeline):
        detected = False
        for j in range(i, min(i + DETECTION_TOLERANCE_WINDOWS + 1, n)):
            if attack_services & alert_services_for_window(j):
                detected = True
                break

        if is_attack and detected:
            tp += 1
        elif is_attack and not detected:
            fn += 1
        elif not is_attack and alert_services_for_window(i):
            fp += 1
        else:
            tn += 1

    precision = tp / (tp + fp) if (tp + fp) else float("nan")
    recall = tp / (tp + fn) if (tp + fn) else float("nan")
    f1 = 2 * precision * recall / (precision + recall) if precision == precision and recall == recall and (precision + recall) else float("nan")
    fpr = fp / (fp + tn) if (fp + tn) else float("nan")
    return {"precision": precision, "recall": recall, "f1": f1, "fpr": fpr, "tp": tp, "fp": fp, "tn": tn, "fn": fn}


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("csv_paths", nargs="+", type=Path, help="CIC-IDS2017 DDoS/DoS CSV files")
    parser.add_argument("--out", type=Path, default=Path("./results/saad_offline_results.md"))
    args = parser.parse_args()

    timeline = run_detector(args.csv_paths, WINDOW_SECONDS)
    print(f"{len(timeline)} windows evaluated")

    configs = {
        "Entropy only": lambda i: timeline[i][2],
        "CUSUM only": lambda i: timeline[i][3],
        "Entropy + CUSUM": lambda i: timeline[i][2] | timeline[i][3],
    }

    lines = ["| Method | F1 | FPR |", "|---|---|---|"]
    for name, selector in configs.items():
        result = score(timeline, selector)
        lines.append(f"| {name} | {result['f1']:.1%} | {result['fpr']:.1%} |")
        print(f"{name}: {result}")

    args.out.parent.mkdir(parents=True, exist_ok=True)
    args.out.write_text("\n".join(lines) + "\n")
    print("\n".join(lines))
    return 0


if __name__ == "__main__":
    sys.exit(main())
