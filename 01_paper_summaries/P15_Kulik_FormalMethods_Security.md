# P15 — A Survey of Practical Formal Methods for Security
## Kulik, Dongol, Larsen, Macedo, Schneider, Tran-Jørgensen & Woodcock (Formal Aspects of Computing, 2022)

**DOI:** https://doi.org/10.1145/3522582
**Candidate full-text sources (not yet confirmed to be the final published version — verify before quoting):**
https://arxiv.org/abs/2109.01362, https://eprints.whiterose.ac.uk/194011
**Journal:** Formal Aspects of Computing, 34(1), Article 5 (July 2022), 39 pages

---

## CORRECTION (this file previously misattributed this paper — read this before using anything below)

This file was previously titled `P15_Ryan_FormalMethods_Security.md` and attributed the
paper to "Ryan, M.D. et al. (2023)". **That attribution is wrong.** The paper at DOI
10.1145/3522582 is "A Survey of Practical Formal Methods for Security" by **Tomas Kulik,
Brijesh Dongol, Peter Gorm Larsen, Hugo Daniel Macedo, Steve Schneider, Peter W. V.
Tran-Jørgensen, and James Woodcock**, published in **2022**, not 2023. There is no author
named Ryan on this paper. This error propagated into `references.bib` (the *submitted*
conference paper's bibliography — `author = {Ryan, Mark D. and others}`), `paper_draft.md`
[8], `README.md`, and Chapters 2/5/6 of the thesis — all of those need the same correction
(tracked separately; see the jury review).

**More seriously: the specific quotes previously attributed to this paper — "Graph-based
authorization systems... lack formal verification tooling" (claimed Section 4.5, p.22),
"No published work applies TLA+ to the verification of authorization policy correctness in
production authorization systems" (claimed Section 5.3), and the three "Key Quotes" with
page numbers below — could NOT be verified against any available source for this paper.**
A web search for the real author list combined with Zanzibar/ReBAC/authorization terms
surfaced no connection between this survey and that topic at all; the available
description characterizes it as a general tool-coverage survey of formal methods across
cryptographic-protocol, access-control, and distributed-systems domains, with no mention
of Zanzibar or ReBAC found in the snippets available.

**These quotes must be treated as unverified, not as fact, until someone actually reads the
full text at one of the candidate sources above and confirms (or replaces) them.** The
summary below is kept for reference on what was previously *claimed*, with every unverified
quote marked **[UNVERIFIED — not confirmed against the actual paper]**. Chapter 2's "Gap 3"
claim (no published work applies TLA+ to Zanzibar-style authorization) has been rewritten
to rest on this thesis's own literature review (01_paper_summaries/, 15 papers read) rather
than on an invented direct quote from this or any other single paper — see the jury review
for the reasoning.

---

## Original Summary (content below is UNVERIFIED pending a real read of the paper)

The survey was previously described, in this file, as reviewing formal methods in three
security domains: cryptographic protocol verification (ProVerif, CryptoVerif, Tamarin),
access control and authorization verification (Margrave, Alloy, Z3), and distributed system
invariant verification (TLA+, SPIN, NuSMV). **This breakdown is itself unverified** — it may
be accurate, partially accurate, or invented; it has not been checked against the real
paper.

### Previously-claimed content, Section 3 — Cryptographic Protocols

ProVerif (Blanchet, 2001), Tamarin prover (Meier et al., 2013) — described as verifying
communication protocols, not authorization graphs. Independently plausible general
knowledge about these tools, not dependent on this specific paper being read correctly.

### Previously-claimed content, Section 4 — Access Control Policies

Margrave (Fisler et al., 2005), Alloy (Jackson, 2006), Z3-based firewall analysis
(Jayaraman et al., 2011) — described with specific limitations relative to FV-Zanzibar.
These three tools and their general character are independently real and documented
elsewhere (e.g. Chapter 2 §2.4.4 cites Fisler et al. 2005 and Jackson 2012 with real DOIs/
ISBNs). What is **not** independently verified is that *this specific survey* makes the
comparison attributed to it here, with the specific page-numbered quote:

> "Graph-based authorization systems, particularly those implementing relationship-based
> access control (ReBAC) as in Google Zanzibar, lack formal verification tooling. Existing
> tools target either rule-based systems (Margrave, Z3) or bounded models (Alloy), and none
> model dynamic policy operations under adversarial conditions." (claimed Section 4.5, p.22)
> **[UNVERIFIED — not confirmed against the actual paper]**

### Previously-claimed content, Section 5 — TLA+ for Distributed Systems

AWS (Newcombe et al., 2015) and Azure Cosmos DB (Bernstein et al., 2017) as real,
independently-documented TLA+ industrial applications — plausible and likely real
regardless of this survey, but the claim that *this survey discusses them* is unverified.

> "No published work applies TLA+ to the verification of authorization policy correctness
> in production authorization systems." (claimed Section 5.3)
> **[UNVERIFIED — not confirmed against the actual paper. This exact sentence is the
> load-bearing justification for Contribution 3's novelty claim across Chapter 2, the
> conference paper, and README — do not cite it as a direct quote until confirmed.]**

### Previously-claimed content, Section 7 — Limitations of Formal Methods

State space explosion, model fidelity (gap between model and real implementation), and the
safety-vs-liveness verification cost distinction — all independently well-known, general
formal-methods limitations, plausible regardless of whether this specific survey states
them this way.

### "Key Quotes" (previously listed with page numbers — all unverified)

- "The most significant gap in formal authorization verification is the lack of tools for
  dynamic, graph-based authorization systems." (claimed p.22) **[UNVERIFIED]**
- "TLA+ remains the most practical formal specification language for distributed system
  properties because of its direct support for temporal reasoning and free tooling."
  (claimed p.28) **[UNVERIFIED]**
- "Formal methods should be applied at the policy design stage, not after deployment — the
  cost of finding a bug before deployment is orders of magnitude lower than after."
  (claimed p.31) **[UNVERIFIED]**

---

## What to do before this paper is cited again

1. Open one of the candidate full-text sources above and actually read it.
2. Either confirm the quotes above (and fix the author/year everywhere they're used), or
   replace them with what the paper actually says, or drop this paper as support for the
   Zanzibar/TLA+ gap claim entirely if it turns out to be unrelated to ReBAC/authorization.
3. Until then, nothing in this file should be quoted directly in the thesis, the paper
   draft, or `references.bib` beyond the corrected author list, year, and DOI.
