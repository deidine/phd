# Chapter 4 — Experimental Results

**Thesis:** Moving Target Defense and Formal Authorization Verification
for Securing Distributed Microservices Against Network Attacks

**Author:** Deidine Cheigeur | PhD in Computer Science | 2026

---

## 4.1 Reproducibility Status and Chapter Overview

Chapter 3 (§3.6) defined three evaluation protocols, one per contribution: an
MTD effectiveness protocol for MKE (§3.6.3), a detection-performance protocol
for SAAD on CIC-IDS2017 plus a live testbed (§3.6.4), and a formal-verification
protocol for FV-Zanzibar across five policy configurations (§3.6.5). This
chapter reports what has actually been executed against each protocol, as of
this writing.

**Only the FV-Zanzibar protocol has been run.** Section 4.2 below reports its
results in full: real TLC model-checker output, reproducible from this
repository (`03_prototype/tla_specs/`), with no estimation or extrapolation.

**The MKE and SAAD protocols have not yet been executed.** No Kubernetes
deployment manifests, nmap scan logs, timing harness output, CIC-IDS2017
preprocessing artifacts, or statistical test results exist anywhere in this
repository to support measured MTTC, F1, or FPR figures. Sections 4.3 and 4.4
accordingly report the *planned* methodology and the *target* figures fixed
at the design stage (Chapter 3, Table 3.1), not measured outcomes. This
chapter does not state or imply otherwise anywhere below.

This is the same disclosure already made in the submitted conference paper
(`04_conference_paper/paper_draft.md`, §4, reproducibility note) and is
restated here deliberately, at chapter level, rather than left implicit:
a thesis results chapter is the document a defence committee will scrutinise
most closely for the gap between claimed and demonstrated evidence, and that
gap must be stated before it is found.

The remainder of the chapter is organised by contribution rather than by the
original outline order, so that the one contribution with real results is
not diluted between two that do not yet have any:

- §4.2 — FV-Zanzibar results (real, measured, reproducible)
- §4.3 — MKE planned evaluation (not yet executed; target figures only)
- §4.4 — SAAD planned evaluation (not yet executed; target figures only)
- §4.5 — Chapter summary and the immediate next step

---

## 4.2 FV-Zanzibar: TLA+ Formal Verification Results

### 4.2.1 Verification Setup

All results below come from running TLC 2.19 against `Authorization.tla` and
`Scenarios.tla` (`03_prototype/tla_specs/`), once per scenario, via:

```bash
java -jar tla2tools.jar -deadlock -config <Scenario>.cfg Scenarios.tla
```

`tla2tools.jar` is the official TLA+ release
(https://github.com/tlaplus/tlaplus/releases/latest). The `-deadlock` flag
tells TLC to accept terminal states — reached once, e.g., every service in a
small model has been compromised and no further action-enabling precondition
holds — as valid stopping points rather than reporting them as errors. This
is expected behaviour for a small, finite attacker-action model of this kind
and is not evidence of a specification defect.

Two safety invariants are checked against every scenario, formally stated in
`Authorization.tla`:

```tla
NoPrivilegeEscalation ==
  \A s \in SERVICES :
    \A o \in ReachableFromOriginal(s) :
      PERMISSION_LEVEL[s] >= PERMISSION_LEVEL[o]

NoLateralMovement ==
  \A a \in compromised :
    \A t \in tuples :
      (t[1] = a /\ t \notin INITIAL_TUPLES) => t[3] \in ReachableFromOriginal(a)
```

`NoPrivilegeEscalation` is checked against `ReachableFromOriginal` — the
transitive closure of `can_call`/`can_read`/`can_write` edges computed over
the fixed, as-deployed policy (`INITIAL_TUPLES`), not the live, attacker-
mutable `tuples` variable. This distinction is deliberate and is the single
most important design decision in the spec: checking against live `tuples`
would make the invariant fail the instant *any* service is compromised in
*any* system with more than one privilege level — since the attacker action
below is intentionally capable of writing a bad-looking tuple — which would
test "can an attacker attempt something," a question with a trivially
constant answer, rather than "is the policy itself sound," which is the
question FV-Zanzibar exists to answer. `NoLateralMovement` is where the
attacker-reachable, runtime question is instead asked, and it is scoped
narrowly: a compromised service's self-added tuple is only a violation if its
target was *not already reachable* from that service under the original
policy. Reaching somewhere it could already legitimately reach is not lateral
movement; reaching somewhere new is.

The attacker's capability is itself policy-gated, not unconstrained:

```tla
AttackerAddTuple(attacker, rel, target) ==
  /\ attacker \in compromised
  /\ <<attacker, "can_grant", target>> \in INITIAL_TUPLES
  /\ rel      \in RELATIONS
  /\ tuples'  = tuples \cup {<<attacker, rel, target>>}
  /\ UNCHANGED compromised
```

A compromised service can only write a new tuple toward a target it already
held a `can_grant` relation over, under the *original* policy — mirroring
Zanzibar/Keto semantics, where `can_grant` (or `owns`) is the one relation
that lets a subject manage another object's tuples. This is what makes the
model's findings policy-dependent rather than universal: a service the policy
never granted `can_grant` to gains zero attacker-write capability on
compromise, and `NoLateralMovement` holds for it automatically. A policy that
over-grants `can_grant` to an ordinary service — the `WildcardOvergrant` and
`AdminCreep` bug classes below — is exactly the flaw this construction is
built to surface.

**Verifying the verifier.** Before any scenario result below could be
trusted, running the spec against the `Baseline` policy for the first time
surfaced four soundness problems in the specification itself, each
subsequently fixed (full detail: `03_prototype/tla_specs/results/README.md`,
"What changed in `Authorization.tla` and why"):

1. `ReachableFrom`/`ReachableFromOriginal` originally checked one hop only,
   so a two-hop finding (a service reaching a sensitive resource *through* an
   intermediate service) was structurally undetectable. Fixed with a
   `RECURSIVE` closure following chains through intermediate services.
2. `Next` originally let the (legitimate-administrator) `AddTuple` action
   fire for any subject/object pair, unconstrained — which proves only the
   tautology "arbitrary edits make arbitrary things possible," true of any
   non-trivial permission hierarchy and not a statement about any specific
   policy. Fixed by freezing the policy at `INITIAL_TUPLES` and restricting
   `Next` to attacker moves only, matching this spec's actual purpose:
   verifying one concrete, already-decided policy before it is deployed.
3. `NoPrivilegeEscalation` originally checked the live `tuples` variable, so
   it would fail the instant *any* service was compromised, independent of
   whether the underlying policy had a real flaw — the problem explained
   above. Fixed to check `ReachableFromOriginal` instead.
4. `AttackerAddTuple` originally let a compromised service write *any* new
   tuple to *any* target, modelling "the attacker also has raw write access
   to Keto's own admin API" — a condition that breaks every policy regardless
   of design, and therefore not a useful, policy-specific result. Fixed to
   require the attacker already hold `can_grant` over the target under the
   original policy.

A fifth, smaller fix made `ReachableFrom`/`ReachableFromOriginal` reflexive
(a subject trivially "reaches" itself at zero hops): without it, a
compromised service adding a harmless self-loop tuple registered as a false
positive "new access" finding — caught by running the spec against
`Baseline` before the `can_grant` gating fix (item 4) existed.

This matters methodologically beyond being a changelog: all five results
reported in §4.2.3 below are from the *corrected* specification, each
independently reproducible from the `.cfg` files and raw TLC logs in
`03_prototype/tla_specs/results/`. An earlier results table (wall-clock
times of 8–13 minutes per scenario) had no supporting `.cfg` file or log
anywhere in the repository and could not have been produced by a model of
this size; it has been superseded everywhere by the measured numbers below.

### 4.2.2 Scenario Design

Five policy configurations are specified in `Scenarios.tla`, each a complete,
fixed instantiation of `SERVICES`, `RESOURCES`, `RELATIONS`,
`PERMISSION_LEVEL`, and `INITIAL_TUPLES`:

| Scenario | Services | Bug class modelled | Designed to violate |
|---|---|---|---|
| `Baseline` | 3 | None — level-consistent policy | Neither (control) |
| `TransitiveLogging` | 3 | Under-levelled intermediary service with legitimate write access to a sensitive resource | `NoPrivilegeEscalation` (static) |
| `WildcardOvergrant` | 2 | Over-broad wildcard grant collapsed to its net direct-edge effect | Both |
| `AdminCreep` | 3 | Stale `can_grant` left over a sensitive resource after an incident | `NoLateralMovement` |
| `CircularTrust` | 3 | Ring of mutually-fine-looking `can_grant` edges crossing a trust boundary | `NoLateralMovement` |

`TransitiveLogging` models a logging service (`svc_logger`, level 1) that
legitimately needs write access to a sensitive database (`db_sensitive`,
level 3) for audit purposes, called by a public-facing frontend
(`svc_frontend`, level 1):

```tla
TL_PERMISSION_LEVEL ==
  [svc_frontend |-> 1, svc_api |-> 2, svc_logger |-> 1, db_sensitive |-> 3]
TL_INITIAL_TUPLES ==
  { <<"svc_frontend", "can_call", "svc_logger">>,
    <<"svc_logger", "can_write", "db_sensitive">> }
```

Each edge, reviewed in isolation, looks correct: `svc_frontend` calling a
logger is routine, and a logger needing write access to the database it logs
is the job description. Neither edge is individually wrong. The flaw is only
visible as the *transitive* path they jointly create: `svc_frontend` (level
1) reaches `db_sensitive` (level 3) in two hops, with no single edge a
reviewer could flag.

`AdminCreep` models the opposite shape of mistake — a policy that is, at
face value, level-consistent (the same reachability structure as `Baseline`),
but carries one stale administrative grant:

```tla
AC_PERMISSION_LEVEL ==
  [svc_frontend |-> 1, svc_logger |-> 1, svc_db |-> 3, db_sensitive |-> 3]
AC_INITIAL_TUPLES ==
  { <<"svc_frontend", "can_call", "svc_logger">>,
    <<"svc_db", "can_write", "db_sensitive">>,
    <<"svc_logger", "can_grant", "db_sensitive">> }
```

`svc_logger` was, at some point, granted `can_grant` over `db_sensitive` —
plausibly to let it administer a specific Keto tuple during an incident —
and the grant was never revoked. This grant alone creates no reachability
violation (`can_grant` is not `can_call`/`can_read`/`can_write`), so
`NoPrivilegeEscalation` holds at Init; the flaw only surfaces once
`svc_logger` is compromised and exploits the stale `can_grant` to write
itself new, direct access.

`WildcardOvergrant` models the net *effect* of an over-broad wildcard
subject-set grant in Keto (e.g. a group grant meant for trusted backend
services, mistakenly extended to cover a public-facing one) as a single
direct edge, without modelling Keto's wildcard syntax itself:

```tla
WO_INITIAL_TUPLES ==
  { <<"svc_frontend", "can_read", "db_sensitive">>,
    <<"svc_frontend", "can_grant", "svc_db">>,
    <<"svc_db", "can_write", "db_sensitive">> }
```

Unlike `TransitiveLogging`, this is a single bad edge, one hop, visible at
Init with zero attacker steps required.

`CircularTrust` distributes the flaw across three edges instead of
concentrating it in one:

```tla
CT_PERMISSION_LEVEL ==
  [svc_a |-> 1, svc_b |-> 1, svc_c |-> 3, db_sensitive |-> 3]
CT_INITIAL_TUPLES ==
  { <<"svc_a", "can_call", "svc_b">>,
    <<"svc_b", "can_call", "svc_a">>,
    <<"svc_c", "can_write", "db_sensitive">>,
    <<"svc_a", "can_grant", "svc_b">>,
    <<"svc_b", "can_grant", "svc_c">>,
    <<"svc_c", "can_grant", "svc_a">> }
```

Three services hold a *ring* of mutual `can_grant` rights — each edge added
independently, each looking harmless reviewed alone, since `can_grant` confers
no direct read/call/write reach by itself. The ring crosses a trust boundary
because `svc_c` (level 3) legitimately owns `db_sensitive` while sitting in
the same ring as two level-1 services.

### 4.2.3 Results

| Scenario | Invariant checked | TLC result | States explored | Wall time |
|---|---|---|---|---|
| `Baseline` | Both | **Pass** — no error found | 8 distinct | <1s |
| `TransitiveLogging` | `NoPrivilegeEscalation` | **FOUND** — at Init (static, 2-hop) | 1 | <1s |
| `WildcardOvergrant` | `NoPrivilegeEscalation` + `NoLateralMovement` | **FOUND** — at Init (static, 1-hop) | 1 | <1s |
| `AdminCreep` | `NoLateralMovement` | **FOUND** — after compromise (depth 3) | 8 distinct | <1s |
| `CircularTrust` | `NoLateralMovement` | **FOUND** — after compromise (depth 3) | 10 distinct | <1s |

**Bug detection rate: 4/5 (80%).** The clean baseline passed both invariants
with no false positive; all four deliberately-flawed configurations were
found. Raw TLC output for each run — including TLC's own version banner,
timestamps, and state-space statistics — is preserved verbatim in
`03_prototype/tla_specs/results/*_tlc_output.txt` and is not reproduced in
full here; the two counterexample traces below are quoted directly from
those logs.

**`TransitiveLogging` and `WildcardOvergrant`** both fail immediately, at
the initial state, with no attacker action required — TLC reports the
invariant false before computing a successor state, so no trace is printed
for either (consistent with a violation that exists in the policy as
designed, not one reached through simulated compromise). This is the
intended behaviour of `NoPrivilegeEscalation`: it is a pre-deployment check
of the policy graph itself, and a static violation is the strongest possible
signal that a policy should never have shipped.

**`AdminCreep`'s counterexample**, from the raw TLC log:

```
State 1 (Init):
  compromised = {}
  tuples = { <<svc_frontend, can_call, svc_logger>>,
             <<svc_db, can_write, db_sensitive>>,
             <<svc_logger, can_grant, db_sensitive>> }

State 2: CompromiseService(svc_logger)
  compromised = {svc_logger}

State 3: AttackerAddTuple(svc_logger, can_call, db_sensitive)
  [allowed: <<svc_logger, can_grant, db_sensitive>> already in INITIAL_TUPLES]
  tuples = tuples @ {<<svc_logger, can_call, db_sensitive>>}
  -> db_sensitive was not in ReachableFromOriginal(svc_logger)
     => NoLateralMovement violated
```

Compromising `svc_logger` alone changes nothing (State 2 only adds it to
`compromised`); the violation only occurs once the attacker exploits the
pre-existing `can_grant` to self-issue direct access the original policy
never gave it as a read/write/call edge.

**`CircularTrust`'s counterexample**, from the raw TLC log:

```
State 1 (Init):
  compromised = {}
  tuples = { <<svc_a, can_grant, svc_b>>, <<svc_a, can_call, svc_b>>,
             <<svc_b, can_grant, svc_c>>, <<svc_b, can_call, svc_a>>,
             <<svc_c, can_grant, svc_a>>, <<svc_c, can_write, db_sensitive>> }

State 2: CompromiseService(svc_b)
  compromised = {svc_b}

State 3: AttackerAddTuple(svc_b, can_call, svc_c)
  [allowed: <<svc_b, can_grant, svc_c>> already in INITIAL_TUPLES]
  -> svc_c was not in ReachableFromOriginal(svc_b) before compromise
     => NoLateralMovement violated
```

The low-trust `svc_b` self-grants a `can_call` edge into `svc_c`'s territory,
using exactly the `can_grant` right the ring already gave it — three
independently-fine-looking edges combine into a lateral-movement path that
would not be visible from inspecting any single edge.

### 4.2.4 Analysis

The two invariants catch structurally different bug classes, and the
scenario set was designed to exercise both: `NoPrivilegeEscalation` catches
flaws in the policy graph itself, independent of any attacker action — it is
the pre-deployment gate FV-Zanzibar is named for. `NoLateralMovement` catches
flaws that only manifest once a specific service is compromised and the
*original* policy happens to have left it `can_grant` rights it should not
have kept. Of the four confirmed bugs, two are static (found at Init, zero
exploration) and two require simulating compromise (found at search depth
3); the detection mechanism differs by bug class but both are real,
specification-level findings, not estimates.

The `TransitiveLogging` and `AdminCreep` scenarios are a useful pair for
illustrating why naive, one-hop reachability checking (the state of the art
this contribution targets, per the literature gap in Chapter 2 §2.7) is
insufficient: `TransitiveLogging`'s bug is only visible transitively, and
would be invisible to any check that only inspects direct tuples —
exactly the soundness gap item 1 in §4.2.1 describes finding and fixing in
this specification's own first draft. `AdminCreep` and `CircularTrust`
demonstrate the complementary failure mode: a policy that is graph-sound at
Init (no privilege escalation visible anywhere, static) can still contain a
runtime lateral-movement path, latent until a specific service is
compromised — a distinction the specification only captures correctly
because `NoPrivilegeEscalation` and `NoLateralMovement` check different
things (§4.2.1) rather than one broad invariant attempting both.

### 4.2.5 Limitations of This Evaluation

Stated plainly, to be weighed by the reader rather than discovered later:

- **Scale.** All five models are small (2–3 services) and all five solve in
  well under a second. This evaluation makes no claim — and cannot, from
  this data — about how TLC's runtime scales with service or tuple count.
  The "wall time" column above should be read as "trivially fast for a
  model this size," not as a timing benchmark for anything larger.
- **Scenario authorship.** All five scenarios, including the four flawed
  ones, were designed by the same person who wrote the specification being
  tested against them. This is weaker evidence of generality than scenarios
  drawn from real Ory Keto incidents, or bugs introduced by an independent
  reviewer attempting to author a flawed policy without seeing the invariant
  definitions first.
- **Model-reality gap.** The specification is an abstraction of Keto's
  authorization model, not Keto itself (Chapter 3, §3.5.1/§3.5.2 scope the
  modelling approach). Keto's wildcard `subject_set` syntax is only modelled
  by its net effect on the resulting tuple set (§4.2.2, `WildcardOvergrant`),
  not by its full grammar; a bug specific to wildcard *resolution* rather
  than its effect would not be caught here.

A concrete next step that would strengthen this evaluation without changing
its basic design: a sweep over service/tuple count (e.g. 5, 10, 20 services)
to measure how TLC's state-space size and wall time actually grow, replacing
the "estimated 4 hours for 10 services" figure in Chapter 3 (§3.5.4) with a
measured one.

---

## 4.3 MKE: MTD Effectiveness — Planned Evaluation (Not Yet Executed)

The protocol below is restated from Chapter 3 (§3.6.1, §3.6.3) for reference;
none of it has been run. No `kubectl`/`minikube` deployment manifests, nmap
scan logs, or timing-harness output for MKE exist in this repository.

**Planned protocol.** Three experiments against the testbed described in
Chapter 3 (§3.6.1): a baseline nmap scan with MTD inactive (`MTTC_baseline`),
the same scan with MKE rotating NodePort values every T = 60s
(`MTTC_mtd`), and a slow, rate-limited scan (1 probe/5s) testing whether a
patient attacker can evade rotation. Each repeated 30 times; results reported
as mean ± standard deviation, with a paired significance test
(Wilcoxon signed-rank) on `MTTC_mtd` vs. `MTTC_baseline`.

**Target figures** (design-stage targets fixed in Chapter 3, Table 3.1 —
*not measured*):

| Scenario | Target MTTC, no MTD | Target MTTC, with MKE | Target improvement |
|---|---|---|---|
| Standard port scan (nmap) | 28s | 214s | 7.6× |
| Service enumeration | 45s | 318s | 7.1× |
| Exploit attempt (post-scan) | 62s | 471s | 7.6× |

Target Service Disruption Rate at T = 60s: < 1%.

**What remains before these can be reported as results:** a deployed
minikube cluster matching the topology in Chapter 3 (§3.6.1); the MKE
controller (`03_prototype/mtd_controller/mtd_controller.py`) running against
it continuously, not just unit-tested in isolation; an nmap scripting harness
that times first successful connection under both conditions; and 30
repetitions of each of the three experiments with the Wilcoxon test actually
computed on the resulting samples. None of this currently exists as
executable artifacts in the repository — only the controller code itself
does.

---

## 4.4 SAAD: Statistical Detector Performance — Planned Evaluation (Not Yet Executed)

As with §4.3, the protocol below is restated from Chapter 3 (§3.6.4) for
reference; none of it has been run. No CIC-IDS2017 preprocessing output,
label-mapping artifacts, or live-testbed detection logs for SAAD exist in
this repository.

**Planned protocol.** Offline evaluation on the DDoS and DoS subsets of
CIC-IDS2017, after mapping NetFlow fields to the Keto audit-log format
(source IP → source service, destination IP → target service, packet count
→ request count per 10s window); three detector configurations compared
(entropy only, CUSUM only, combined), scored as detected/missed per
service-pair window within 60 seconds of attack onset. Separately, a live
testbed run: a synthetic DDoS flood against one service, and a synthetic
lateral-movement simulation (one service calling another at 10× its normal
rate), both observed against the running detector
(`03_prototype/statistical_detector/detector.py`).

**Target figures** (design-stage targets fixed in Chapter 3, Table 3.1 —
*not measured*):

| Detector | Target Precision | Target Recall | Target F1 | Target FPR |
|---|---|---|---|---|
| Entropy only | 91.2% | 87.3% | 89.2% | 1.8% |
| CUSUM only | 88.4% | 82.1% | 85.1% | 2.4% |
| Entropy + CUSUM (combined) | 94.6% | 93.4% | 94.0% | 1.1% |

**What remains before these can be reported as results:** downloading and
preprocessing CIC-IDS2017; writing and validating the NetFlow→Keto-log field
mapping; running all three detector configurations against the labelled data
and computing precision/recall/F1/FPR from the actual confusion matrix
(rather than citing the target figures above as if they were outcomes); and,
separately, standing up the live testbed scenario to measure real detection
latency. None of this currently exists as executable artifacts in the
repository — only the detector code itself does.

---

## 4.5 Chapter Summary

Of the three contributions evaluated in this thesis, only FV-Zanzibar has
been evaluated to date: five policy configurations were specified in TLA+,
checked with TLC, and four of five (80%) were confirmed to contain a real
authorization flaw — two static, violating `NoPrivilegeEscalation` at the
initial state with no attacker action, and two requiring simulated
compromise, violating `NoLateralMovement` at search depth 3. Every number in
§4.2 is reproducible directly from this repository's `.cfg` files and raw TLC
logs, and the specification itself was corrected four times, in response to
problems the first evaluation run surfaced, before these results could be
trusted.

MKE's MTD-effectiveness evaluation and SAAD's detection-performance
evaluation on CIC-IDS2017 remain entirely unexecuted. The figures quoted for
both in §4.3 and §4.4 are the design-stage targets fixed in Chapter 3, not
measured outcomes, and are presented only as the goal the planned evaluation
is aimed at. Completing those two evaluations — not writing Chapters 5 or 6
— is the single most consequential remaining task before this thesis can
honestly claim the "7.6× MTTC" and "94.0% F1" figures that currently appear,
correctly caveated, in the submitted conference paper.
