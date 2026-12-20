---
title: <task name>
slug: <YYMMDD>-<task-slug>
study: <parent study slug>
status: abandoned     # cancelled 2026-12-15 by Luca: local 65 patch instead, no measurement (folded into 261215-cache-build)
created: YYYY-MM-DD
updated: YYYY-MM-DD
owner: study-worker
---

# <task name>

**Task:** <the single question this task answers, as a question.>

<!-- Written for a physicist who was not in the session that produced it — this page is
     served on the web. Keep it short; link evidence rather than pasting it. -->

---

## START HERE (status as of YYYY-MM-DD)

- **Answer:** <one line: the answer, or where it stands>
- **Next action:** <the next step, or "none — task closed">
- **Blocking on:** <what's needed, or "nothing">
- **Running:** <PID + log path of anything live, or "nothing">

<!-- A resume block, not the write-up: the answer with its numbers and caveats goes in
     ## Result. A task that grows into a sub-study (several sessions, several results) also
     gets a SUMMARY.tex, written by the study-summarizer when the orchestrator asks. -->

---

## Log

<!-- Newest first. What was tried, what happened, why — with an evidence path. -->

### YYYY-MM-DD
- <what was tried / observed — (evidence: <path>)>

---

## Result

<!-- Written for a reader who did not follow the task (study-worker.md, "Writing ## Result
     so it reads cold"): the one-line answer is in START HERE, not repeated here; define each quantity,
     ratio and study-specific name (fit IDs, ad-hoc symbols) where you first use it — analysis-wide
     jargon needs no explanation; state comparability caveats BEFORE
     the numbers (on the fly vs cache vs fit, Asimov vs data, linear replica vs rabbit, blinding
     family, PDF/order swap, card or freeze-list difference, excluded points); give each table or
     figure a one-line takeaway; keep process (bisects, commits, retries) in ## Log; end with the
     physics read, checked against AN-25-085 / knowledge/, not against the code. -->

---

## Findings

<!-- One line each. A finding that generalizes beyond the parent study → tell the
     orchestrator; it belongs in ../../../knowledge/. -->

1. <finding> — (evidence: <path>)

---

## Open questions

- <what this task turned up but did not chase>
