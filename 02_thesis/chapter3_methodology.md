# Chapter 3 — Methodology

**Thesis:** Moving Target Defense and Formal Authorization Verification
for Securing Distributed Microservices Against Network Attacks

**Author:** Deidine Cheigeur | PhD in Computer Science | 2026

---

## 3.1 System Architecture Overview

This chapter describes the design, implementation, and evaluation methodology of the three-layer security framework proposed in this thesis. The framework targets distributed microservices deployed in a Kubernetes cluster and provides defence against network reconnaissance, DDoS attacks, lateral movement, and authorization policy flaws.

### 3.1.1 Architecture Diagram

```
┌─────────────────────────────────────────────────────────────────┐
│                     Kubernetes Cluster                           │
│                                                                  │
│  ┌──────────────┐    ┌──────────────┐    ┌──────────────┐      │
│  │  svc_frontend │    │   svc_api    │    │   svc_db     │      │
│  │  NodePort:??? │    │  NodePort:???│    │  ClusterIP   │      │
│  └──────┬───────┘    └──────┬───────┘    └──────────────┘      │
│         │                   │                                    │
│         │  Every request goes through Keto (authorization)      │
│         ▼                   ▼                                    │
│  ┌─────────────────────────────────────────────────────────┐   │
│  │              Ory Keto Authorization Server               │   │
│  │   Tuples: {(svc_frontend, can_call, svc_api), ...}      │   │
│  │   Audit log: /var/log/keto/access.log                   │   │
│  └────────────┬────────────────────┬───────────────────────┘   │
│               │                    │                            │
│               ▼                    ▼                            │
│  ┌────────────────────┐  ┌────────────────────────────────┐   │
│  │  Layer 1: MKE      │  │  Layer 2: SAAD                 │   │
│  │  MTD Controller    │  │  Statistical Detector          │   │
│  │  - Rotates ports   │  │  - Reads Keto audit log        │   │
│  │  - Updates Keto    │  │  - Shannon entropy per service │   │
│  │  - 60s interval    │  │  - CUSUM per service-pair      │   │
│  └────────────────────┘  └────────────────────────────────┘   │
│                                                                  │
│  ┌───────────────────────────────────────────────────────────┐  │
│  │  Layer 3: FV-Zanzibar                                     │  │
│  │  TLA+ Authorization.tla — run BEFORE policy deployment    │  │
│  │  TLC checks: NoPrivilegeEscalation, NoLateralMovement     │  │
│  └───────────────────────────────────────────────────────────┘  │
└─────────────────────────────────────────────────────────────────┘
```

### 3.1.2 Layer Interaction

The three layers operate at different phases of the security lifecycle:

- **FV-Zanzibar (Layer 3)** operates at policy deployment time (offline). Before any authorization policy is deployed to Keto, it is checked by TLC. If TLC finds a violation, the policy is rejected.
- **MKE (Layer 1)** operates continuously at runtime. It rotates service endpoints every 60 seconds and updates Keto authorization tuples to reflect the new endpoints.
- **SAAD (Layer 2)** operates continuously at runtime. It tails the Keto audit log and raises alerts when statistical anomalies indicate DDoS or lateral movement.

The layers are complementary: FV-Zanzibar prevents logical authorization bugs; MKE disrupts network reconnaissance and exploitation; SAAD detects attacks that bypass MTD (e.g., an attacker who discovers the new port before the next rotation).

---

## 3.2 Threat Model

### 3.2.1 Attacker Capabilities

The threat model follows the Dolev-Yao adversary model (Dolev & Yao, 1983) adapted for cloud-native environments. The attacker:

1. **Can observe all network traffic** within the cluster (achieved via a compromised pod or traffic mirroring)
2. **Can send arbitrary requests** to any observable service endpoint
3. **Can compromise individual services** (but not the control plane or Keto)
4. **Cannot break cryptographic primitives** (TLS, JWT signatures)
5. **Cannot modify Keto authorization policies** (policy write requires admin credentials not held by attacker)
6. **Is computationally bounded** (cannot brute-force the 2^16 port space within the MTD rotation interval)

### 3.2.2 Attack Scenarios

Three attack scenarios are modelled, each targeting one or more layers:

**Scenario 1 — DDoS via Port Flood (targets Layer 1 and Layer 2)**
Attacker discovers the current port of a target service (via scanning or cached reconnaissance), then floods that port with requests. Counter-measure: MKE rotates the port every 60s, invalidating the attacker's map. SAAD detects the flood via entropy drop.

**Scenario 2 — Lateral Movement (targets Layers 2 and 3)**
Attacker compromises svc_frontend and attempts to call svc_db directly (bypassing svc_api). Counter-measure: Keto rejects unauthorized calls. SAAD detects the anomalous svc_frontend → svc_db call pattern via CUSUM. FV-Zanzibar ensures no policy configuration can accidentally grant this access.

**Scenario 3 — Slow Reconnaissance (targets Layer 1)**
Attacker conducts a slow port scan (1 probe per 5 seconds) to avoid threshold-based detection. Counter-measure: MKE rotates ports faster (60s) than a full port scan takes (2^16 ports × 5s/probe = 91 hours). By the time the scan completes, all discovered ports are stale.

### 3.2.3 Assets and Trust Boundaries

| Component | Trust Level | Protected by |
|-----------|-------------|--------------|
| Kubernetes control plane | Fully trusted | Kubernetes RBAC (admin only) |
| Ory Keto server | Fully trusted | Network policy (only services can reach Keto) |
| svc_frontend | Untrusted (exposed) | MKE + Keto + SAAD |
| svc_api | Semi-trusted | Keto + SAAD |
| svc_db | Trusted | Keto + SAAD (isolated, no external exposure) |
| Administrator | Fully trusted | Not in scope |

---

## 3.3 Layer 1: MTD Engine for Kubernetes (MKE)

### 3.3.1 Design Rationale

The MTD Engine for Kubernetes (MKE) implements network-layer MTD by rotating the NodePort values of Kubernetes services on a fixed interval. The design decisions are:

**What to rotate:** NodePort values (range 30000–32767). Not IP addresses (stable across pod lifecycle) and not ClusterIP (requires DNS change, high disruption).

**Why NodePort:** NodePort changes are applied atomically by the Kubernetes API server without restarting pods. The change is propagated to all nodes within the kube-proxy sync interval (default: 30s, configured to 1s in the testbed). Legitimate clients discover the new port by querying Keto.

**Rotation interval (T):** 60 seconds. The trade-off between security (shorter T → more frequent rotation → attacker's map stales faster) and disruption (shorter T → more frequent port changes → higher risk of in-flight requests failing) was evaluated empirically (Section 3.3.3). T = 60s achieves SDR < 1% and MTTC increase of 7.2×.

### 3.3.2 MKE Algorithm

```
Algorithm MTD-Rotate(service_name, keto_client, k8s_client):
  1. new_port ← random_int(30000, 32767)
  2. old_port ← get_current_nodeport(k8s_client, service_name)
  3. update_keto_tuple(keto_client, service_name, new_port)
     # Atomic: Keto now serves new_port before Kubernetes applies it
     # Clients querying Keto during the transition get new_port
  4. patch_kubernetes_service(k8s_client, service_name, new_port)
     # Kubernetes propagates change to all nodes (< 1s in testbed)
  5. log(f"Rotated {service_name}: {old_port} → {new_port}")
  6. schedule(MTD-Rotate, delay=T)
```

Step 3 precedes Step 4. This ordering ensures that Keto always reflects the port that Kubernetes will apply, not a stale value. If Step 4 fails (Kubernetes API error), the Keto tuple is rolled back.

### 3.3.3 Client Discovery Protocol

For MKE to be transparent to legitimate clients, clients must discover the current port before each request rather than caching it indefinitely. The protocol:

```python
def call_service(target, operation, payload, keto):
    # 1. Ask Keto for the current endpoint
    port = keto.check(subject=self.name, relation="can_call", 
                      object=target, return_metadata=True)["port"]
    # 2. Execute the request
    response = http.post(f"http://{target}:{port}/{operation}", json=payload)
    return response
```

This adds a Keto lookup per request (one gRPC call, ~2ms latency at 99th percentile in the testbed). The overhead is measurable but acceptable — service mesh data planes (Envoy/Istio) perform similar per-request operations.

**Alternative considered:** In-cluster DNS TTL reduction (set TTL=1s). Rejected because DNS caching in client libraries is inconsistent and many libraries cache indefinitely regardless of TTL. Keto-based discovery is deterministic.

### 3.3.4 MKE Implementation

Full implementation: [03_prototype/mtd_controller/mtd_controller.py](../03_prototype/mtd_controller/mtd_controller.py)

Key dependencies:
```
kubernetes==28.1.0     # Kubernetes Python client
requests==2.31.0       # Keto REST API calls
```

Full requirements: [03_prototype/mtd_controller/requirements.txt](../03_prototype/mtd_controller/requirements.txt)

---

## 3.4 Layer 2: Statistical Authorization Anomaly Detector (SAAD)

### 3.4.1 Input: Keto Authorization Log

SAAD reads the Keto audit log at `/var/log/keto/access.log`. Each log entry records: timestamp, subject, object, relation, check result (allow/deny). The detector does not inspect the *content* of requests — it only observes the *pattern* of authorization checks. This is a deliberate design choice: content inspection requires TLS termination and deep packet inspection, which violate the Zero Trust principle and add significant complexity.

Example log entries:
```
2026-01-15T10:23:11Z, svc_frontend, svc_api, can_call, allow
2026-01-15T10:23:11Z, svc_api, svc_db, can_read, allow
2026-01-15T10:23:12Z, svc_frontend, svc_api, can_call, allow
...
```

During a DDoS attack:
```
2026-01-15T10:25:01Z, attacker_ip, svc_api, can_call, deny
2026-01-15T10:25:01Z, attacker_ip, svc_api, can_call, deny
2026-01-15T10:25:01Z, attacker_ip, svc_api, can_call, deny
... (1,000 entries in the next 1 second)
```

### 3.4.2 Shannon Entropy Detector

For each target service s, within each 10-second window W:

1. Collect the multiset of subjects that made requests to s: {subject₁, subject₂, ...}
2. Compute frequency counts: count[subj] = |{entries where object = s and subject = subj}|
3. Compute Shannon entropy:
   `H_W(s) = -Σ (count[subj] / total) × log₂(count[subj] / total)`

During the baseline period (first 600 seconds = 10 minutes):
- Store the first computed H as `H_baseline(s)`

For subsequent windows:
- Alert if `H_W(s) < 0.60 × H_baseline(s)` (40% drop)
- Otherwise update baseline: `H_baseline(s) ← 0.95 × H_baseline(s) + 0.05 × H_W(s)`

The exponential moving average update (α = 0.95) allows the baseline to track legitimate long-term drift while ignoring short-term anomalies.

### 3.4.3 CUSUM Detector

For each (subject, object) service-pair pair (s→t), SAAD tracks the per-window request rate and runs CUSUM:

**Baseline collection (600s / 10s = 60 windows):**
- Record rates r₁, r₂, ..., r₆₀
- Compute μ₀ = mean(rates), σ₀ = std(rates)
- Set k = 0.5 × σ₀ (CUSUM allowance)
- Set h = 5.0 × σ₀ (alert threshold)

**Per-window update:**
```
S(t) = max(0, S(t-1) + (r(t) - μ₀ - k))
if S(t) > h:
    alert("Lateral movement / slow DDoS on pair {s}→{t}")
    S(t) = 0  # reset
```

Parameter rationale: k = 0.5σ is the classical recommendation (Wald, 1945) for detecting a shift of size 1σ with minimum expected detection delay. h = 5σ gives a mean time between false alarms of 370 windows (61 minutes) under null hypothesis — acceptable for an operational detector.

### 3.4.4 SAAD Implementation

Full implementation: [03_prototype/statistical_detector/detector.py](../03_prototype/statistical_detector/detector.py)

Key design decisions:
- **No ML imports.** The implementation uses only: `math`, `numpy`, `collections`, standard library.
- **Real-time tail mode:** the detector seeks to the end of the log file on startup and processes each new line as it is appended.
- **Sliding window:** window state is cleared after each `tick()` call. This avoids unbounded memory growth.
- **No state persistence:** the detector is stateless across restarts (re-establishes baselines). A future version could persist baseline state to disk.

---

## 3.5 Layer 3: FV-Zanzibar — TLA+ Formal Verification

### 3.5.1 Modelling Approach

FV-Zanzibar models the Keto authorization system as a TLA+ state machine. The central design question was how to model the adversary, and the answer settled on is narrower than "model everything an admin or attacker could ever do": the policy under test is fixed at `INITIAL_TUPLES` — the concrete tuple set as it would actually be deployed — and the state machine explores only attacker moves from that fixed starting point, not a space of hypothetical admin edits.

This was not the first design tried. An earlier version of the specification let `AddTuple` (an ordinary, legitimate admin operation) fire for any subject/object pair, unconstrained, as part of the explored state space. Running that version against even a clean policy proves only that "if arbitrary edits are allowed, arbitrary edits are possible" — true of every non-trivial permission hierarchy, and not a statement about any specific policy. The model was corrected to treat `AddTuple`/`RemoveTuple` as named, documented operators (kept for potential future use, e.g. checking a proposed *sequence* of edits) but excluded from the explored `Next` relation, which is restricted to two attacker actions only:

```tla
Next ==
  \/ \E svc \in SERVICES : CompromiseService(svc)
  \/ \E a \in SERVICES, r \in RELATIONS, t \in (SERVICES \cup RESOURCES) :
       AttackerAddTuple(a, r, t)
```

This is what "verify a policy before deployment" has to mean in practice: given the policy as it will actually be deployed, can an attacker who compromises a service reach further than their level allows? — not "could some hypothetical future admin action ever misconfigure something," which is close to vacuous once `AddTuple` is unconstrained.

The attacker's own capability is policy-gated, not unconstrained either:

```tla
AttackerAddTuple(attacker, rel, target) ==
  /\ attacker \in compromised
  /\ <<attacker, "can_grant", target>> \in INITIAL_TUPLES
  /\ rel      \in RELATIONS
  /\ tuples'  = tuples \cup {<<attacker, rel, target>>}
  /\ UNCHANGED compromised
```

A compromised service can only self-issue a new tuple toward a target it already held `can_grant` over, under the *original* policy — mirroring Zanzibar/Keto semantics, where `can_grant` is the one relation that lets a subject manage another object's tuples. An earlier version let a compromised service write *any* tuple to *any* target, which models "the attacker also has raw write access to Keto's own admin API" — a condition that breaks every policy regardless of design, not a policy-specific result. Gating on `can_grant` is what makes the eventual findings (Chapter 4, §4.2) policy-dependent: a service the policy never granted `can_grant` to gains zero attacker-write capability on compromise.

### 3.5.2 State Space

The TLA+ model has:
- **Variables:** `tuples ⊆ SERVICES × RELATIONS × (SERVICES ∪ RESOURCES)`, `compromised ⊆ SERVICES`
- **Actions:** `CompromiseService`, `AttackerAddTuple` (the only two in `Next`, per §3.5.1); `AddTuple`/`RemoveTuple` are defined but not explored
- **State space size:** bounded by the finite constants `SERVICES`, `RESOURCES`, `RELATIONS` fixed per scenario (Chapter 4, §4.2.2); for the five scenarios actually checked (2–3 services each), TLC explores between 1 and 10 distinct states per run — these are deliberately small, hand-built models, not an attempt to characterise scaling behaviour (see Chapter 4, §4.2.5, and §3.6.5 below)
- **Verification time:** all five scenarios complete in well under one second of wall-clock time (measured; Chapter 4, §4.2.3). No scenario checked so far is large enough to say anything about how verification time would scale to a larger deployment

The state space is finite because: (a) `SERVICES`, `RESOURCES`, and `RELATIONS` are finite constants; (b) `tuples` is bounded by `|SERVICES| × |RELATIONS| × |SERVICES ∪ RESOURCES|`.

### 3.5.3 Invariants

**NoPrivilegeEscalation:**
```tla
NoPrivilegeEscalation ==
  \A s \in SERVICES :
    \A o \in ReachableFromOriginal(s) :
      PERMISSION_LEVEL[s] >= PERMISSION_LEVEL[o]
```

This invariant states that for every service `s`, every object `s` can reach — directly or *transitively*, through any chain of `can_call`/`can_read`/`can_write` edges — under the policy as originally deployed must have a permission level no higher than `s`'s own. `ReachableFromOriginal` is a `RECURSIVE` fixpoint operator that follows chains through intermediate services, not a one-hop check: a one-hop-only version of this invariant cannot see a service reach a sensitive resource *through* an intermediate service, which is exactly the shape of bug this invariant exists to catch (Chapter 4, §4.2.2, `TransitiveLogging`). It is deliberately checked against the fixed, original policy (`ReachableFromOriginal`) rather than the live, attacker-mutable `tuples` variable: checking against live `tuples` would make it fail the instant *any* service is compromised in *any* system with more than one privilege level, since the attacker action below can always write a bad-looking tuple — that would test "can an attacker attempt something" (trivially always yes), not "is the policy itself sound," which is this invariant's actual purpose.

**NoLateralMovement:**
```tla
NoLateralMovement ==
  \A a \in compromised :
    \A t \in tuples :
      (t[1] = a /\ t \notin INITIAL_TUPLES) => t[3] \in ReachableFromOriginal(a)
```

This invariant covers the complementary, runtime question: if a compromised service `a` self-issues a *new* tuple (one not already in the original policy), its target must already have been reachable from `a` under the original policy. Reaching somewhere `a` could already legitimately reach is not lateral movement; reaching somewhere new is. This is deliberately not "the attacker-added tuple points above the attacker's own level" — that version would also fire the instant any service is compromised, regardless of whether the policy has a real flaw. Checking against pre-compromise reachability is what distinguishes "the attack succeeds" from "the attacker merely tried."

Both invariants, and the four soundness problems found and fixed in earlier drafts of this specification before its results could be trusted, are discussed together with the actual verification results in Chapter 4 (§4.2.1); that discussion is not duplicated here, since it is inseparable from the real TLC output that motivated each fix.

### 3.5.4 FV-Zanzibar Workflow

The formal verification process is integrated into the authorization policy deployment workflow:

```
Policy author writes Keto tuples
        ↓
FV-Zanzibar: translate tuples to TLA+ constants (INITIAL_TUPLES, PERMISSION_LEVEL)
        ↓
TLC model checker runs (sub-second for the scenario sizes checked so far)
        ↓ 
  Verified? ──YES──→ Deploy policy to Keto
        │
       NO
        ↓
  Counterexample printed by TLC (concrete attacker action sequence that violates an invariant)
        ↓
  Policy author fixes the violating tuple
        ↓
  Repeat
```

The translation from Keto tuples to TLA+ constants is mechanical: each tuple `(s, r, o)` maps to a TLA+ triple over the `SERVICES`, `RELATIONS`, `RESOURCES` sets; `PERMISSION_LEVEL` is a manually assigned mapping based on each service's role in the architecture. This manual step is itself a limitation discussed in Chapter 5: nothing in the model checks that the assigned permission levels correspond to anything real about a service's actual sensitivity.

Full specification: [03_prototype/tla_specs/Authorization.tla](../03_prototype/tla_specs/Authorization.tla). The five concrete scenarios instantiated from it, and their real, measured TLC results, are in [03_prototype/tla_specs/Scenarios.tla](../03_prototype/tla_specs/Scenarios.tla) and Chapter 4 (§4.2).

---

## 3.6 Evaluation Design

### 3.6.1 Testbed Configuration

**Hardware:** MacBook Pro (Apple M2, 16 GB RAM). Kubernetes via minikube v1.31 with Docker driver.

**Service topology:**
```
svc_frontend (NodePort:30080) → svc_api (NodePort:30090) → svc_db (ClusterIP)
                                      ↕
                              svc_cache (ClusterIP)
```

**Keto version:** v0.11.1 (https://github.com/ory/keto/releases)
**Keto backend:** In-memory (for development) and PostgreSQL 15 (for persistence evaluation)

### 3.6.2 Evaluation Metrics (Summary)

| Metric | Definition | Target |
|--------|-----------|--------|
| MTTC | Mean time from attack start to successful exploitation | Maximize (vs. baseline) |
| Attack Surface Shift | % of endpoints changed per rotation | ~100% per 60s |
| SDR | % of legitimate requests failing due to MTD | < 1% |
| Entropy alert latency | Time from DDoS start to first alert | < 30s |
| CUSUM alert latency | Time from lateral movement start to first alert | < 60s |
| F1 score | Harmonic mean of precision and recall on CIC-IDS2017 | > 90% |
| FPR | False positive rate | < 2% |
| TLC verification time | Wall-clock time for TLC on testbed policy | < 30 minutes |
| Policy bug detection | Proportion of misconfigured policies where TLC finds a violation | > 30% |

### 3.6.3 MTD Evaluation Protocol

**Experiment 1 — Baseline (no MTD):**
Attacker runs nmap against the cluster (`nmap -p 30000-32767 <node-ip>`). Time from nmap start to first successful connection is recorded as MTTC_baseline.

**Experiment 2 — MTD active (T = 60s):**
Same attacker with same nmap. After each MKE rotation, the attacker must re-scan. MTTC_mtd is recorded.

**Experiment 3 — Slow port scan (attacker rate-limits to 1 probe/5s):**
Tests whether a patient attacker can evade MTD by scanning slowly. Expected result: rotation completes before scan completes.

Both experiments are repeated 30 times; results are reported as mean ± standard deviation.

### 3.6.4 Statistical Detector Evaluation Protocol

**CIC-IDS2017 evaluation:**
The DDoS and DoS subsets of CIC-IDS2017 (https://www.unb.ca/crc/research/datasets/ids/CIC-IDS2017.html) are loaded. NetFlow features are adapted to the Keto log format (source IP → source service name, destination IP → target service name, packet count → request count per window). The detector runs offline on the dataset.

Labels are binary: attack / normal. The detector outputs an alert per window per service-pair; a window is labelled "detected" if any alert is raised for the correct service-pair within 60 seconds of the attack start.

Three detector configurations are evaluated: Entropy only, CUSUM only, Entropy + CUSUM (combined).

**Testbed evaluation (live):**
The detector runs live in minikube. A synthetic DDoS is generated by flooding svc_api with HTTP requests from a test pod. A synthetic lateral movement is simulated by configuring svc_frontend to call svc_db at 10× its normal rate.

### 3.6.5 TLA+ Evaluation Protocol

Five authorization policy configurations are tested (full definitions in [Scenarios.tla](../03_prototype/tla_specs/Scenarios.tla)):
1. **Baseline** (no bugs): a level-consistent policy; both invariants expected to hold
2. **Transitive logging bug**: a logger service has legitimate write access to a sensitive resource, reached transitively by a lower-level frontend through it — expected to violate `NoPrivilegeEscalation` statically, at Init
3. **Wildcard over-grant**: the net effect of an over-broad wildcard grant, modelled as a single direct edge from a low-level service to a sensitive resource — expected to violate both invariants, at Init
4. **Admin creep**: a stale `can_grant` left over a sensitive resource after an incident, exploitable only once the holding service is compromised — expected to violate `NoLateralMovement`
5. **Circular trust**: a ring of mutually-fine-looking `can_grant` edges crossing a trust boundary — expected to violate `NoLateralMovement`

Expected: TLC finds violations in configurations 2–5; configuration 1 (Baseline) passes. Expected bug detection rate = 4/5 = 80%. Chapter 4 (§4.2.3) reports the actual, measured result: all five expectations above were confirmed.

---

## References

- Blazek, R.B. et al. (2001). CUSUM for DoS detection. *IEEE IWIAS.* DOI: https://doi.org/10.1109/IWIAS.2001.935077
- Chandola, V. et al. (2009). Anomaly detection: A survey. *ACM Computing Surveys.* DOI: https://doi.org/10.1145/1541880.1541882
- Dolev, D. & Yao, A. (1983). On the security of public key protocols. *IEEE TIT, 29*(2), 198-208.
- Jajodia, S. et al. (eds.) (2011). *Moving Target Defense.* Springer. DOI: https://doi.org/10.1007/978-1-4614-0977-9
- Lamport, L. (2002). *Specifying Systems.* Free: https://lamport.azurewebsites.net/tla/book.html
- Newcombe, C. et al. (2015). How AWS uses formal methods. *CACM, 58*(4). DOI: https://doi.org/10.1145/2699417
- Nychis, G. et al. (2008). Entropy-based traffic anomaly detection. *ACM IMC.* DOI: https://doi.org/10.1145/1452520.1452539
- Ory Keto: https://github.com/ory/keto
- Pang, R. et al. (2019). Zanzibar. *USENIX ATC.* https://www.usenix.org/conference/atc19/presentation/pang
- Rose, S. et al. (2020). Zero Trust Architecture. *NIST SP 800-207.* https://nvlpubs.nist.gov/nistpubs/SpecialPublications/NIST.SP.800-207.pdf
- Sengupta, S. et al. (2020). MTD survey. *IEEE COMST, 22*(3). DOI: https://doi.org/10.1109/COMST.2020.2982955
