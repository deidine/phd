# SAAD Evaluation — how to actually run it

Replaces Table 2's projected F1/FPR with measured numbers. Nothing here
has been run yet.

## Part A — Offline (CIC-IDS2017), no cluster needed

```bash
pip install -r requirements.txt
./download_dataset.sh   # read it first — UNB gates the dataset behind a request form, this isn't automatable

python offline_eval.py datasets/Friday-WorkingHours-Afternoon-DDos.pcap_ISCX.csv \
                       datasets/Wednesday-workingHours.pcap_ISCX.csv \
                       --out results/saad_offline_results.md
```

Sanity-check the adapter alone first if you want to see window/attack
counts before running the full detector:

```bash
python cicids2017_adapter.py datasets/*.csv
```

If `_find_column` raises a KeyError listing the actual CSV columns, your
copy of CIC-IDS2017 uses slightly different names than `REQUIRED_COLUMNS`
in `cicids2017_adapter.py` expects (known variation between release
mirrors) — fix the mapping there, not in the detector.

## Part B — Live testbed, needs the MKE cluster up

Requires the same minikube + Keto deployment as
`../mke/README.md` steps 0-1 (MKE's rotation doesn't need to be running,
just the cluster + Keto).

**Before trusting any live-testbed result:** `detector.py`'s log parser
expects a CSV format that was a guess, never checked against Keto's real
audit-log output. `live_testbed/keto_log_shim.py` bridges the two but
assumes specific JSON field names — read its docstring and verify against
`kubectl logs deploy/keto` once Keto is actually running, fix the
`FIELD_MAP` there first.

```bash
# 1. Bridge Keto's real log to the format detector.py expects
kubectl logs -f deploy/keto > /tmp/keto_raw.log &
python live_testbed/keto_log_shim.py /tmp/keto_raw.log

# 2. Run the detector against the bridged log
cd ../../statistical_detector && python detector.py &

# 3. Synthetic DDoS (needs svc_api's current NodePort — read it from Keto
#    first, same lookup legit_traffic.py does)
cd ../experiments/saad/live_testbed
python ddos_flood.py --port <current-nodeport> --duration 30

# 4. Synthetic lateral movement
kubectl port-forward svc/keto 4467:4467 &
python lateral_movement_sim.py --baseline-rps 1 --multiplier 10 --duration 60
```

Watch `detector.py`'s own stdout for `ALERT:` lines and note the latency
from each generator's start to the first matching alert (targets from
§3.6.2: entropy < 30s, CUSUM < 60s).
