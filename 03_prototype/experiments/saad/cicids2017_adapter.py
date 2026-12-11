#!/usr/bin/env python3
"""
CIC-IDS2017 -> SAAD input adapter — chapter3_methodology.md §3.6.4:
"NetFlow features are adapted to the Keto log format (source IP -> source
service name, destination IP -> target service name, packet count ->
request count per window). The detector runs offline on the dataset."

Rather than materializing an intermediate log *file* (detector.py's
StatisticalDetector.ingest()/tick() only need the in-memory counts a log
file would eventually produce), this adapter yields windowed batches
directly in detector.py's own `window_counts` shape
(Dict[object_service, Counter[subject_service, count]]) — offline_eval.py
assigns a batch straight onto a StatisticalDetector instance and calls
tick(). Same adaptation the thesis describes, no gigabytes of synthetic
log text written to disk.

CIC-IDS2017's exact column names/casing vary slightly by which CSV you
got (CICFlowMeter output has inconsistent leading spaces across release
copies) — _find_column() matches case/whitespace-insensitively and raises
a clear error listing what it actually found, so this is one line to fix
rather than a silent wrong mapping if your copy differs.
"""

from __future__ import annotations

import argparse
import collections
from dataclasses import dataclass
from pathlib import Path
from typing import Dict, Iterator

import pandas as pd

REQUIRED_COLUMNS = {
    "source_ip": ["Source IP"],
    "destination_ip": ["Destination IP"],
    "timestamp": ["Timestamp"],
    "fwd_packets": ["Total Fwd Packets"],
    "bwd_packets": ["Total Backward Packets"],
    "label": ["Label"],
}


def _find_column(columns: list[str], candidates: list[str]) -> str:
    normalized = {c.strip().lower(): c for c in columns}
    for candidate in candidates:
        key = candidate.strip().lower()
        if key in normalized:
            return normalized[key]
    raise KeyError(
        f"None of {candidates} found in CSV columns. Actual columns: {columns}. "
        "Fix REQUIRED_COLUMNS above to match your copy of CIC-IDS2017."
    )


def load_csv(path: Path) -> pd.DataFrame:
    df = pd.read_csv(path, low_memory=False)
    df.columns = [c.strip() for c in df.columns]

    resolved = {key: _find_column(list(df.columns), candidates) for key, candidates in REQUIRED_COLUMNS.items()}
    df = df.rename(columns={v: k for k, v in resolved.items()})

    df["timestamp"] = pd.to_datetime(df["timestamp"], errors="coerce", dayfirst=False)
    df = df.dropna(subset=["timestamp"])
    df["is_attack"] = df["label"].astype(str).str.upper() != "BENIGN"
    df["request_count"] = pd.to_numeric(df["fwd_packets"], errors="coerce").fillna(0) + pd.to_numeric(
        df["bwd_packets"], errors="coerce"
    ).fillna(0)
    df["request_count"] = df["request_count"].clip(lower=1).astype(int)
    return df[["timestamp", "source_ip", "destination_ip", "request_count", "is_attack"]]


@dataclass
class WindowBatch:
    window_start: float
    window_counts: Dict[str, "collections.Counter[str]"]  # object (dest IP) -> Counter[subject (src IP)]
    is_attack: bool  # True if any flow in this window carries a non-BENIGN label
    attack_services: set  # destination IPs with at least one attack-labelled flow in this window


def windowed_batches(csv_paths: list[Path], window_seconds: int = 10) -> Iterator[WindowBatch]:
    frames = [load_csv(p) for p in csv_paths]
    df = pd.concat(frames, ignore_index=True).sort_values("timestamp")
    if df.empty:
        return

    epoch = df["timestamp"].astype("int64") // 10**9  # seconds since epoch
    df["window"] = (epoch - epoch.min()) // window_seconds

    for window_id, group in df.groupby("window"):
        window_counts: Dict[str, "collections.Counter[str]"] = {}
        attack_services = set()
        for row in group.itertuples(index=False):
            window_counts.setdefault(row.destination_ip, collections.Counter())[row.source_ip] += row.request_count
            if row.is_attack:
                attack_services.add(row.destination_ip)

        yield WindowBatch(
            window_start=float(window_id) * window_seconds,
            window_counts=window_counts,
            is_attack=len(attack_services) > 0,
            attack_services=attack_services,
        )


def main() -> None:
    parser = argparse.ArgumentParser(description="Sanity-check the adapter against real CSV files.")
    parser.add_argument("csv_paths", nargs="+", type=Path)
    parser.add_argument("--window-seconds", type=int, default=10)
    args = parser.parse_args()

    n_windows = 0
    n_attack_windows = 0
    for batch in windowed_batches(args.csv_paths, args.window_seconds):
        n_windows += 1
        n_attack_windows += int(batch.is_attack)
    print(f"{n_windows} windows total, {n_attack_windows} with at least one attack-labelled flow")


if __name__ == "__main__":
    main()
