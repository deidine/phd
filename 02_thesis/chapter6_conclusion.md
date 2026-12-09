# Chapter 6 — Conclusion

**Thesis:** Moving Target Defense and Formal Authorization Verification
for Securing Distributed Microservices Against Network Attacks

**Author:** Deidine Cheigeur | PhD in Computer Science | 2026

---

## 6.1 Summary of Contributions

This thesis set out to address three open problems in distributed
microservices security — static attack surfaces, unverified authorization
policies, and ML-dependent anomaly detection (Chapter 1, §1.2) — with a
three-layer framework that uses no machine learning anywhere. All three
layers were designed and implemented; only one has been evaluated to date,
and this chapter states that distinction as plainly in summary as it has
been stated throughout.

**Contribution 3 — FV-Zanzibar** is complete and evaluated. A TLA+
specification of the Keto/Zanzibar authorization model (`Authorization.tla`)
checks two safety invariants — `NoPrivilegeEscalation` and
`NoLateralMovement` — against a fixed, as-deployed policy under a
policy-gated attacker model. Five concrete scenarios (`Scenarios.tla`) were
checked with the TLC model checker: a clean baseline passed with no false
positive, and four deliberately-flawed configurations — a transitive
privilege-escalation path, an over-broad wildcard grant, a stale
administrative grant, and a ring of mutually-fine-looking trust edges — were
all correctly found (Chapter 4, §4.2). Getting to that point required fixing
four soundness defects in the specification itself, surfaced by its own
first verification run (Chapter 4, §4.2.1) — a result in its own right about
how easy it is to write a formal model that proves nothing useful on a first
attempt.

**Contribution 1 — MKE** and **Contribution 2 — SAAD** are implemented but
not yet evaluated. The MTD controller (`mtd_controller.py`) and the
statistical detector (`detector.py`) both exist as working prototype code,
and a concrete evaluation protocol for each was designed in Chapter 3
(§3.6.3–§3.6.4). Neither protocol has been executed: no live Kubernetes
testbed run, nmap timing data, or CIC-IDS2017 result exists in this
repository. The 7.6× MTTC and 94.0% F1 figures that appear elsewhere in this
thesis and in the submitted conference paper are the targets that
evaluation was designed to test, not its outcome.

## 6.2 Answer to Research Questions

**RQ3** (§1.3) — *can TLA+ model checking prove the invariants, and does it
find policy flaws that escape manual review?* — is answered: **yes**, with
direct evidence. TLC proved both invariants hold for a clean policy and
found real violations in 4 of 5 flawed configurations, including one
(`TransitiveLogging`) specifically constructed so that no single tuple,
reviewed in isolation, looks wrong — the composition is what fails, and only
a tool that checks transitive reachability against the invariant can see
it (Chapter 4, §4.2.4; Chapter 5, §5.1).

**RQ1** (MKE's effect on MTTC) and **RQ2** (SAAD's detection performance) are
**not yet answered**. Both remain open empirical questions, pending the
evaluations identified as the thesis's single most important remaining task
(Chapter 4, §4.5; Chapter 5, §5.4, item 1).

**The combined hypothesis** (§1.3) — that all three mechanisms together
outperform any one alone — is accordingly **not yet testable as stated**.
What this thesis currently supports is the narrower claim that formal
verification of Zanzibar-style authorization policies is practical and
finds real, non-trivial flaws (RQ3); it does not yet support, because it has
not yet measured, the combined claim the hypothesis makes. This is not a
hedge added at the end — it is the same distinction maintained consistently
from Chapter 4 onward, and restating it here is meant to leave no doubt about
which parts of this thesis rest on evidence and which remain designed but
unexecuted.

## 6.3 Broader Implications

For practitioners operating Zanzibar-style authorization systems (Ory Keto
or otherwise), the concrete implication of RQ3's result is narrower and more
actionable than "use formal methods": it is that *transitive* and
*runtime-dependent* policy flaws — a bug only visible two hops away, or only
exploitable after a specific service is compromised — are a real,
demonstrated blind spot for tuple-by-tuple manual review, and are exactly
the class of bug a lightweight, scenario-specific TLA+ model can catch
before deployment, at a verification cost (sub-second, for the model sizes
checked here) low enough to run as a CI gate rather than an occasional audit
(Chapter 5, §5.3).

For researchers attempting similar formal-verification work, the more
transferable lesson may be methodological rather than architectural: this
specification was not correct on its first iteration, and the fixes needed
(constraining the policy to a fixed, as-deployed `INITIAL_TUPLES` rather
than an unconstrained edit space; gating the attacker's write capability on
an actual `can_grant` relation; making reachability transitive) were each
found only by actually running the model against real input and getting a
result that, on inspection, proved something vacuous rather than something
useful (Chapter 4, §4.2.1). This thesis's own literature review (Chapter 2,
§2.7, Gap 3) found no published TLA+ work on authorization policy
correctness; this thesis's experience suggests one reason that gap persists
is not that the tooling is unsuited to the problem, but that building a model whose
invariants check something real — rather than something trivially true or
trivially false — takes more than one pass, and that process is rarely
visible in a paper's final, cleaned-up specification. The decision to
document the fix history explicitly in this thesis (Chapter 4, §4.2.1),
rather than only presenting the final corrected model, is deliberate for
this reason.

For the thesis's own central position — that distributed-microservices
security can be meaningfully improved without machine learning, using
statistical and formal methods instead (Chapter 2, §2.5; Chapter 1
Introduction) — the honest state of the evidence at this point is partial
support. FV-Zanzibar demonstrates that a non-ML, formal approach to one of
the three stated problems (unverified authorization policies) is not only
feasible but finds real bugs cheaply. Whether the same no-ML philosophy
holds up equally well for the other two problems — reconnaissance-resistant
endpoints and ML-free anomaly detection — is exactly what Chapter 4's
remaining evaluations (§4.3, §4.4) are designed to test, and is the
condition on which the thesis's broader claim should be judged once they are
run. Completing them is not a finishing touch on an otherwise-settled
argument; it is the evidence the argument's remaining two-thirds currently
rests on.

---

## References (Chapter 6)

- Kulik, T., Dongol, B., Larsen, P.G., Macedo, H.D., Schneider, S., Tran-Jørgensen, P.W.V., & Woodcock, J. (2022). A survey of practical formal methods for security. *Formal Aspects of Computing*, 34(1), Article 5. DOI: https://doi.org/10.1145/3522582
