# Chapter 5 — Discussion

**Thesis:** Moving Target Defense and Formal Authorization Verification
for Securing Distributed Microservices Against Network Attacks

**Author:** Deidine Cheigeur | PhD in Computer Science | 2026

---

## 5.1 Interpretation of Results

Chapter 1 (§1.3) poses three research questions, one per contribution, and a
combined hypothesis spanning all three. Chapter 4 reports real, measured
results for only one of the three — RQ3, FV-Zanzibar — and this section
interprets what is actually in evidence accordingly, rather than discussing
all three RQs as if they were on equal evidentiary footing.

**RQ3 — can TLA+ model checking prove the invariants, and does it find
policy flaws that escape manual review?** Both halves of this question are
answered affirmatively, with evidence. TLC verified `NoPrivilegeEscalation`
and `NoLateralMovement` against a clean baseline policy with no false
positive, and found a real, reproduced violation in four of five
deliberately-flawed configurations (Chapter 4, §4.2.3) — two static
violations invisible without transitive reachability checking, and two
requiring simulated compromise, invisible without a policy-dependent
attacker model. The `TransitiveLogging` scenario in particular is a direct
answer to "escapes manual review": each of its two edges is individually
unremarkable to a reviewer checking tuples one at a time, and only the
two-hop composition is unsound. Equally informative is *how* this evidence
was produced: the specification's own first run, against nothing more
adversarial than the clean baseline, surfaced four soundness defects in the
model itself (Chapter 4, §4.2.1) — the verifier needed verifying before its
output could be trusted. That a careful author, applying the recommended
tool (Newcombe et al., 2015), still produced a specification that initially
proved a tautology rather than checked a policy is itself evidence for this
thesis's own finding in Chapter 2 (§2.7, Gap 3 — not a claim made by any
surveyed author): formal verification of authorization policies is not yet
routine enough that getting the model right on the first attempt should be
expected.

**RQ1 (MKE) and RQ2 (SAAD) are not yet answered.** No live-testbed or
CIC-IDS2017 evaluation has been executed for either (Chapter 4, §4.3–§4.4).
The MTTC and F1/FPR figures that appear in this thesis and the submitted
conference paper are design-stage targets, derived from the literature and
the evaluation protocol in Chapter 3 (§3.6), not measurements. Nothing in
this thesis currently demonstrates that endpoint rotation increases MTTC, or
that entropy+CUSUM reaches any particular recall or FPR on real or realistic
traffic. This is stated plainly because the alternative — citing the target
figures as if they answered RQ1 and RQ2 — would misrepresent a design goal
as a finding.

**The combined hypothesis is correspondingly only partially testable at
this stage.** The hypothesis (§1.3) is explicitly about the *combination* of
all three mechanisms outperforming any one alone. Demonstrating that is not
possible from FV-Zanzibar's results in isolation: a policy with no privilege-
escalation or lateral-movement flaws says nothing about whether a working
MTD layer or a working statistical detector would have stopped the same
attacker faster, or at all, in a scenario the formal model does not cover
(e.g. an attacker who never touches a Keto tuple). What this thesis currently
supports is the narrower, single-contribution claim: formal verification of
Zanzibar-style policies is practical and finds real flaws. Supporting the
full combined hypothesis requires executing §4.3 and §4.4, and is identified
as the immediate next step in §5.4 below and in Chapter 4's own summary
(§4.5).

---

## 5.2 Limitations

**FV-Zanzibar.** Beyond the scale, scenario-authorship, and model-reality-gap
limitations already stated against the specific results in Chapter 4
(§4.2.5), one further limitation is structural rather than empirical:
`PERMISSION_LEVEL` is a manually assigned mapping (Chapter 3, §3.5.4), and
nothing in the specification checks that the assigned levels correspond to
anything real about a service's actual sensitivity. A policy author who
mis-assigns a level (e.g. ranking a service that handles sensitive data as
level 1 "because it's just a logger," the exact framing `TransitiveLogging`
is built around) would have TLC faithfully verify invariants over an
*incorrect* level assignment, reporting a false "sound" result. FV-Zanzibar
verifies internal consistency between a policy and a given level assignment;
it does not verify that the level assignment itself is correct.

**MKE.** Two design-level limitations exist independent of whether the
planned evaluation (§4.3) confirms the target MTTC figures. First, an
attacker aware that MTD is running could attempt to synchronise scanning
with the rotation schedule, re-scanning immediately after each rotation
rather than continuously; a fixed 60-second interval is not resistant to this
by construction. A randomised interval (e.g. uniform over `[T/2, 3T/2]`) is
the natural mitigation but is not implemented in the current controller
(`03_prototype/mtd_controller/mtd_controller.py`) and so could not have been
evaluated even had the live testbed run been executed. Second, the design
assumes a single controller coordinating rotation for a cluster small enough
(the testbed in Chapter 3, §3.6.1, targets up to 10 services) that one
process can own the atomic "update Keto tuple, then patch NodePort" sequence
(Chapter 3, §3.3.2–3.3.3); scaling to 100+ services would need a distributed
controller with its own consistency guarantees, which Ory Keto's existing
replication mechanisms could plausibly support but which this thesis has not
designed or evaluated.

**SAAD.** The entropy and CUSUM baselines (Chapter 3, §3.4.2–3.4.3) are
computed against recent traffic and implicitly assume that traffic is
broadly stationary absent an attack. A deployment with legitimate,
non-attack causes of sudden request-pattern change — a scheduled batch job,
an autoscaling event, a traffic spike from a legitimate marketing push —
would be expected to produce the same entropy drop or CUSUM accumulation the
detector is built to flag as an attack, unless baselines are recalculated
per time-of-day or explicitly suppressed around known legitimate events.
Separately, the "no training data required" property (§5.1, Chapter 2
§2.5) that makes SAAD immediately deployable also means it has no mechanism
for learning what a *specific* deployment's normal traffic actually looks
like beyond a short initial baselining window; a attacker who paces a slow
exfiltration just under the CUSUM alert threshold is a risk the design
discusses qualitatively (Chapter 3, §3.4.3) but — since the live and
CIC-IDS2017 evaluations have not been run — has not been demonstrated to
resist or fail against in practice.

**Cross-cutting limitation.** Two of the thesis's three contributions are,
as of this writing, unevaluated. This limits not any one contribution's
individual claims (each is scoped honestly in Chapter 4) but how much weight
the thesis's combined hypothesis can currently bear — restated from §5.1,
and not repeated at length here.

---

## 5.3 Deployment Considerations

A team adopting this framework, once all three evaluations are complete,
would need to address several operational concerns that neither the design
in Chapter 3 nor the evaluation protocol fully specifies:

**MKE/Keto coordination under failure.** The design requires the Keto tuple
update to precede the Kubernetes NodePort patch (Chapter 3, §3.3.2) so that
legitimate clients never query a stale port. This ordering is correct for a
single controller instance under normal operation, but the design does not
specify what happens if the controller crashes between the two steps, or if
multiple controller replicas race. A real deployment needs either a
leader-election mechanism or an idempotent, resumable rotation protocol —
neither currently exists in `mtd_controller.py`.

**Operational ownership of `PERMISSION_LEVEL`.** Since FV-Zanzibar's
soundness rests on this manually-assigned mapping (§5.2), a real deployment
needs a documented process for setting and reviewing it — ideally with a
second reviewer distinct from whoever last edited the Keto policy — rather
than leaving it as an implicit judgment call made once and never revisited
as services and their data sensitivity change over time.

**CI integration for the verify-before-deploy workflow.** Chapter 3 (§3.5.4)
describes FV-Zanzibar as a gate run before a policy change is deployed to
Keto, but describes it as a manual step. Real adoption needs this wired into
whatever CI/CD pipeline deploys Keto policy changes, with a failed TLC run
blocking the deploy automatically — the workflow diagram's "repeat" loop
needs to be enforced by tooling, not by author discipline.

**Alert routing and trust calibration for SAAD.** Once SAAD is actually
evaluated (§4.4) and, if the target figures hold, deployed, its alerts need
a destination — an on-call rotation, a SIEM, a ticketing system — and an
operational team needs to build trust in its false-positive rate through
observed behaviour before treating its alerts as actionable without
manual triage, rather than assuming the 1.1% FPR target transfers unchanged
to a specific deployment's actual traffic mix.

**A rotation kill-switch for MKE.** Given the Service Disruption Rate target
(<1%, Chapter 3 §3.6.2) is itself unmeasured (§4.3), a production deployment
should not enable MKE without an operational way to pause rotation quickly
if observed disruption exceeds what is acceptable, without requiring a full
redeploy of the controller.

---

## 5.4 Future Work

In order of what this thesis treats as most consequential:

1. **Execute the MKE and SAAD evaluations** described in Chapter 4 (§4.3,
   §4.4). This is not one future-work item among several — it is the
   precondition for RQ1 and RQ2 being answered at all, and for the combined
   hypothesis (§5.1) being testable. Nothing else in this list matters as
   much to the thesis's overall claim.
2. **Randomised rotation interval** for MKE (`[T/2, 3T/2]` or similar),
   implemented and evaluated against the same adaptive-attacker scenario the
   fixed-interval design is vulnerable to (§5.2).
3. **A measured TLA+ scaling sweep** (5/10/20-service configurations) to
   replace any estimated verification-time figure with a real one — the
   current results (Chapter 4, §4.2.5) make no claim about scaling at all,
   since every scenario checked so far solves in under a second.
4. **Independent scenario authorship for FV-Zanzibar** — a reviewer other
   than the specification's author attempting to construct a policy they
   believe is sound, to test whether the same four bug classes (or others)
   are found by someone who did not write the invariants being checked
   against.
5. **Fuller modelling of Keto's wildcard `subject_set` grammar**, beyond the
   net-effect approximation `WildcardOvergrant` currently uses (Chapter 4,
   §4.2.2).
6. **Time-of-day-aware or event-aware baselining for SAAD**, to address the
   stationarity assumption in §5.2 without reintroducing a machine-learning
   dependency this thesis deliberately avoids (Chapter 2, §2.5; Chapter 3
   Introduction).
7. **A distributed MKE controller design**, for cluster sizes beyond the
   single-controller assumption this thesis's design and testbed (Chapter 3,
   §3.6.1) are scoped to.
