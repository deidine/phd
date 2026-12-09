# Jury Review — Internal Pre-Defense Audit

**Role:** This document was produced acting as a PhD defense committee critically
evaluating the thesis for correctness, citation integrity, and internal
consistency — not as a co-author. **All findings below that were fixable
have already been fixed in the working tree** (see "Fixes applied" per
finding). This file records what was wrong and what was done about it, so
the fixes are auditable rather than silent.

**Scope reviewed:** `02_thesis/chapter1_introduction.md` through
`chapter6_conclusion.md`, `01_paper_summaries/`, `04_conference_paper/`,
root `README.md`.

**Overall recommendation: Defensible, with conditions.** The formal-methods
contribution (FV-Zanzibar) is real, independently reproducible, and
honestly reported (raw TLC logs, wall-times, 4/5 bug-detection rate). The
thesis is honest about MKE/SAAD being unexecuted design-stage work, not
measured results — this is the single most important integrity property a
jury checks for, and it holds. The committee's conditions are about
citation integrity (below), not about the core technical contribution.

---

## Priority 1 — Citation fabrication / misattribution (fixed)

**Finding:** A citation to "Ryan et al. (2023)," *A Survey of Practical
Formal Methods for Security* (DOI 10.1145/3522582), appeared in seven
locations across the thesis, the conference paper, and the literature
review, each time attached to a specific claimed finding or quote about a
gap in formal verification of Zanzibar/ReBAC systems. **The paper at that
DOI has no author named Ryan.** Its real authors are Tomas Kulik, Brijesh
Dongol, Peter Gorm Larsen, Hugo Daniel Macedo, Steve Schneider, Peter W. V.
Tran-Jørgensen, and James Woodcock (*Formal Aspects of Computing*, 34(1),
Article 5, 2022). Available abstract/content for the real paper shows no
connection to Zanzibar, ReBAC, or tuple-based authorization — meaning the
specific quotes previously attributed to "Ryan et al." were very likely
fabricated outright, not just misdated.

This is the most serious finding in this review because it underpinned
**Contribution 3's novelty claim** ("first formal verification of
Zanzibar-style authorization policies") and had already propagated into an
**externally submitted** conference paper (submitted 2026-12-01 to the
*Journal of Edge Computing* — see `journal_submission_log.md`).

**Fixes applied (all committed in this working tree):**
- `01_paper_summaries/P15_Ryan_FormalMethods_Security.md` → renamed to
  `P15_Kulik_FormalMethods_Security.md`, rewritten with a correction notice;
  every previously-asserted quote marked unverified rather than repeated.
- `01_paper_summaries/index.md` — entry corrected.
- `02_thesis/chapter1_introduction.md` (Contribution 3 description) —
  novelty claim rescoped to "within the literature reviewed for this
  thesis," not an unverifiable claim about the entire published literature.
- `02_thesis/chapter2_background.md` — §2.4.4 intro, Gap 3's evidence
  bullet, and the References entry all corrected to Kulik et al. (2022);
  the withdrawn quote is explicitly flagged rather than silently dropped.
- `02_thesis/chapter5_discussion.md` (line ~36) and
  `02_thesis/chapter6_conclusion.md` (lines ~93, ~123) — reframed as this
  thesis's own literature-review finding rather than Kulik et al.'s stated
  claim; References entries corrected.
- `README.md` — corrected.
- `04_conference_paper/references.bib` and `paper_draft.md` — BibTeX key
  and reference-list entry corrected; the fabricated direct quote removed
  from the paper body and reframed.
- `reserch/PhD_2Year_Catchup_Plan.md` — corrected for consistency (not a
  thesis deliverable, but carried the same wrong attribution).

**⚠ Condition the jury cannot resolve by editing files:** The conference
paper was already **submitted** to the *Journal of Edge Computing* on
2026-12-01, before this correction. Editing `references.bib` and
`paper_draft.md` now fixes the local source files but does **not**
retroactively correct the PDF already in the journal's hands. **You need
to contact the journal editor about an erratum/corrigendum, or withdraw and
resubmit, before this is actually resolved** — this is a decision only you
can make, and it should happen before any defense where a committee member
might independently check the submitted paper's bibliography.

---

## Priority 2 — Other unverifiable or wrong citations (fixed)

- **"Zhuang et al., 2012"** (chapter2 §2.3.1), claimed as the origin of a
  Stackelberg-game MTD framework. The real Zhuang/DeLoach/Ou paper from that
  period ("Towards a Theory of Moving Target Defense," MTD Workshop 2014)
  is about configuration-space entropy, not a Stackelberg game. **Fixed:**
  reattributed to Li & Zheng (2019), "Optimal Timing of Moving Target
  Defense: A Stackelberg Game Model" (IEEE MILCOM), with the correction
  noted inline.
- **"Wang et al. (2020)" and "Ahmed et al. (2023)"** (chapter2 §2.7, Gap 2),
  cited alongside Mirsky et al. (2018) as ML-based authorization anomaly
  detectors. No paper matching the claimed topic/attribution could be
  found. **Fixed:** removed; the gap claim now rests only on the verified
  Mirsky et al. citation.
- **"DARPA's Cyber Analytic Framework in 2009"** (chapter2 §2.3.1), claimed
  as MTD's origin. The real 2009 event is NITRD's National Cyber Leap Year
  Summit, which proposed MTD as one of several "game-changing" research
  themes. **Fixed.**
- **Netflix "500 microservices by 2015"** (chapter2 §2.1.2), stated as fact
  from "the Netflix Engineering blog" with no citation. No primary source
  could be confirmed; secondary sources disagree on the exact figure.
  **Fixed:** reframed as an illustrative, unconfirmed figure rather than a
  sourced fact.

## Priority 3 — Stale content left over from a pre-fix version of the spec

- **chapter2 §2.4.2's TLA+ snippet** still showed `ReachableFrom(s)` and was
  captioned "directly from Authorization.tla," but the real, corrected
  specification uses `ReachableFromOriginal(s)` — a `RECURSIVE`
  transitive-closure operator over the *frozen original policy*, which is
  what actually lets the invariant catch privilege escalation via
  attacker-added tuples. The old snippet would mislead a reader checking the
  thesis against the real spec file. **Fixed:** snippet and explanation
  updated to match the real code.
- **chapter1 §1.5** pointed a cross-reference at "Chapter 3, Section 3.4"
  for formal-model limitations; Chapter 3 is the methodology chapter and
  has no §3.4 covering this. The real content is in Chapter 4 §4.2.5
  (Limitations of This Evaluation) and Chapter 5 §5.2 (Limitations).
  **Fixed.**

## Priority 4 — Reference-list completeness (fixed)

chapter2_background.md cited several sources inline that never appeared in
its end-of-chapter References list (Bell & LaPadula 1973, Brewer 2000,
Gilbert & Lynch 2002, Fisler et al. 2005, Fong 2011, Jackson 2012, Jayaraman
et al. 2011, Li & Zheng 2019, Lorden 1971, Mirsky et al. 2018, Newman 2021,
Page 1954, Zhou et al. 2025). A reference list that is missing a third of
its inline citations is the kind of thing a committee member checks first.
**Fixed:** all now have full entries, alphabetized correctly (the previous
list also had the Kulik/Ryan entry out of alphabetical order from an
earlier edit — now corrected).

Chapter 1 also inline-cited Goodfellow et al. (2015), Pearlson et al.
(2021), and the Senate Banking Committee (2019) without listing them in its
own end-of-chapter References. **Fixed:** added, with Goodfellow's citation
given a URL for consistency with every other entry in that list.

## Priority 5 — Noted but not changed (judgment calls for the author)

- **Citation style is inconsistent between chapters.** Chapter 1 cites
  inline as `[Author, Year: URL]` with no separate References section
  beyond a short end-list; Chapters 2–6 cite in prose as `Author (Year)`
  with DOIs resolved only in a full end-of-chapter References list. Neither
  style is wrong, and unifying them is a mechanical, low-risk task — but it
  touches every citation in the document, so it was left for you to do
  deliberately rather than folded into this correctness pass.
- **The TLC bug-detection result phrasing** ("TLC found a real transitive
  privilege escalation bug in a test policy") in chapter2 §2.7's Gap 3
  summary describes one bug, which is accurate but incomplete — Chapter 4
  reports 4 of 5 scenarios (80%) detecting real soundness/security defects.
  Not wrong, just less impressive than the full result; consider updating
  for impact, not correctness.

---

## What this review did not find a problem with

- The FV-Zanzibar TLA+ specification's design (restricted `Next`, `can_grant`
  gating, `ReachableFromOriginal` fixpoint, frozen-policy invariant checks)
  is internally consistent across Chapter 2's description, Chapter 3's
  methodology, and Chapter 4's reported results.
- MKE and SAAD are consistently and explicitly flagged throughout
  (Chapters 1, 3, 4, 5, 6) as unexecuted design-stage work with projected,
  not measured, figures. No chapter slips into presenting these as results.
- The five TLC scenarios (Baseline, TransitiveLogging, WildcardOvergrant,
  AdminCreep, CircularTrust) and their reported wall-times/outcomes in
  Chapter 4 are consistent with the raw logs and with the corrected
  `Authorization.tla`/`Scenarios.tla` design described in Chapter 2.

---

## Outstanding action for the author

1. Decide how to handle the submitted conference paper's bibliography
   (erratum vs. withdraw-and-resubmit) — see Priority 1's caveat. This is
   the one item this review could not resolve by editing a file.
2. Actually read the real Kulik et al. (2022) paper before citing it again
   with any specific claim — see the action list in
   `01_paper_summaries/P15_Kulik_FormalMethods_Security.md`.
3. Optional: unify chapter 1's citation style with chapters 2–6 (Priority 5).
