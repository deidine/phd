# Journal Submission Log — Journal of Edge Computing

**Date submitted:** 2026-12-01
**Journal:** Journal of Edge Computing (JEC), ISSN 2837-181X
**Publisher:** Academy of Cognitive and Natural Sciences (ACNS), Ukraine
**Site:** https://acnsci.org/journal/index.php/jec
**DOAJ listing (legitimacy check, fees, policies):** https://doaj.org/toc/2837-181X
**Indexing:** Scopus (since May 2025), DOAJ, DBLP, Crossref, Google Scholar
**Fees:** None — diamond open access, no APC, no submission fee
**Expected time to first decision:** ~10 weeks average (submission to publication)
**ORCID iD used:** https://orcid.org/0009-0006-8610-4987
**Login:** https://acnsci.org/journal/index.php/jec/login (account registered with cheigeurdeidine@gmail.com)

---

## Why this journal

- Needed a venue open to submission *this month* with effectively zero budget.
- No APC at any stage (unlike MDPI journals, which charge ~CHF 1,200–1,600 on acceptance).
- Scope fits: edge computing, IoT, cloud computing, distributed systems, cyber-physical systems — matches the Kubernetes/MTD/distributed-microservices angle of the paper.
- Legitimacy checked before submitting: real publisher, double-anonymous peer review, plagiarism check, CC BY license, permanent DOI, archived in Internet Archive + PKP PN, Scopus-indexed as of May 2025.

## Files submitted (in `submission_jec/`)

- `paper_anonymized.pdf` — manuscript with no author name/affiliation/email anywhere (verified in text *and* PDF metadata before upload). Uploaded as file type **"Article text"**.
- `article_sources.zip` — zipped Markdown source of the manuscript. Uploaded as file type **"Other"**.

Both were generated from `../paper_draft.md` via `../render_pdf.py`. To regenerate either file after editing the source:

```bash
# main (attributed) PDF
python3 render_pdf.py paper_draft.md paper_draft.pdf

# anonymized copy: strip the author block (name/affiliation/email lines
# right after the title) from a copy of paper_draft.md first, then:
python3 render_pdf.py paper_draft_anonymized.md submission_jec/paper_anonymized.pdf
```

## Submission wizard — steps actually taken

1. **Register** at the journal site (free, just name + email + password).
2. **Make a New Submission** → pick language (English) and article section.
3. **Details step:**
   - Title: the full paper title (watch out — it's easy to accidentally paste the keyword list here instead; double-check before continuing)
   - Keywords: Moving Target Defense, Kubernetes, Authorization, TLA+, Anomaly Detection, Microservices, Zero Trust
   - Abstract: the trimmed ~150-word version from `paper_draft.md` (the journal says "roughly 150 words" — their system doesn't hard-reject over this, but keep it close)
   - References: pasted one per line, plain text (no markdown `*italics*` — OJS reference box is plain text)
4. **Upload Files step:** added both files, labeled as above.
5. **Contributors step:** name/affiliation were already correct from the registration profile (deidine cheigeur, Faculté des Sciences et Techniques (FST), Université de Nouakchott Al Aasriya), marked as Primary Contact + Author automatically.
6. **For the Editors step:** left "Supporting Agencies" and "Funders" blank (no real funder — don't invent one). Filled "Data Availability Statement" with:
   > The TLA+ specifications, TLC model-checking outputs, and prototype code (MKE, SAAD) supporting this study are available from the corresponding author upon reasonable request.
7. **Review step — hit a blocker:** "At least one contributor must have an authenticated ORCID iD."
   - Fix: created a free ORCID account at https://orcid.org/register (just name + email, ~2 min), verified the email.
   - Back in Contributors → Edit own entry → ticked **"Send e-mail to request ORCID authorization from contributor"** → Save.
   - Got an email from the journal ("Tetiana A. Vakaliuk via ACNS Journals") with a **"Register or connect your ORCID iD"** link.
   - Clicked it, logged into ORCID, clicked Authorize. This cleared the warning.
8. **Confirmation step:** copyright checkbox (CC BY 4.0) was pre-ticked — just confirms the standard open-access license, no action needed beyond reviewing it.
9. **Submit.** Got the "Submission complete" confirmation + email.

## What's next (don't need me for this — just check email / log in periodically)

- Wait for editor assignment and review (~10 weeks typical).
- Any status updates come by email; can also check by logging into the dashboard at the login URL above.
- **Before this goes further:** the paper currently has MKE (Kubernetes MTD testbed) and SAAD (CIC-IDS2017 evaluation) marked as "not yet executed" — if reviewers ask for those results, that's when the real experiments (see main repo's README / results folder) need to actually happen, not be talked around again.

## Where to find free (no-APC) journals next time

**DOAJ (Directory of Open Access Journals)** — https://doaj.org is the main place:

1. Go to https://doaj.org/search/journals
2. Filter by subject/keyword (e.g. "cloud computing", "cybersecurity", "distributed systems")
3. Use the **"Has no article processing charge (APC)"** filter — narrows to genuinely free journals only
4. On each candidate's listing page, check: no fees, real publisher, peer review type, and any indexing claim (Scopus/Web of Science)
5. Cross-check the indexing claim by searching `"<journal name>" Scopus indexed`, since DOAJ doesn't always reflect current Scopus status

## Reusable pattern for next time (different journal, same drill)

1. Pick journal (via DOAJ, above) → check: real publisher, indexing (Scopus/DOAJ/etc.), fee structure, scope fit.
2. Prepare: anonymized PDF (strip author block, verify via text search *and* PDF metadata) + zipped source, matching whatever file types that journal's OJS asks for.
3. Trim abstract/title to whatever limits that journal states (varies by journal — check their "Submissions" page first).
4. Register → Make a New Submission → Details → Upload Files → Contributors → (any extra steps the journal adds) → Review → fix any blockers (ORCID is common) → Submit.
5. Save the confirmation email somewhere durable.
