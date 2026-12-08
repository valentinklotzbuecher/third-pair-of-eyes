# Upstream: research_skills

The skills in this folder are a derivative of **research_skills** by The Catalogue of
Errors Ltd ([isitcredible.com](https://isitcredible.com)), released under the MIT
licence (`LICENSE-research_skills`, which must stay beside the derived files).

- Upstream: https://github.com/isitcredible/research_skills
- Fork used: https://github.com/valentinklotzbuecher/research_skills_
- Derived from: version **0.9.8**, commit `5358c52ecc107d5d094f7ee932a5738e8912a6ae`
  (2026-12-04)
- First derived from version 0.9.1 (commit `766f28f`, 2026-10-27). Suite 0.5.0 ported
  the changes of 0.9.2 to 0.9.8, read from a clone of upstream: the fork was still at
  0.9.1 on 5 December 2026.

Upstream reviews published economics papers with replication packages. This suite
keeps its architecture (staged review, fresh-context challenge, a single verdict,
mechanical audit, gated deliverable, progress file, agents-and-cost rules) and its
epistemic rules (the record, coverage as a list, traceable numbers, the burden on the
product, both-direction challenge), and replaces the domain: statistical products
(SSE, protocol statistics sections, SAP, report, manuscript) in Quarto/R, clinical
diagnostic modules, data-protection rules with optional synthetic data, and the
consistency-review form as the deliverable.

## Verbatim copies

Unchanged files; update them by copying the upstream version.

| Here | Upstream |
|---|---|
| `LICENSE-research_skills` | `LICENSE` |
| `stats-consistency-review/ai-sweep/` (whole folder) | `review-digest/ai-sweep/` |
| `stats-consistency-review/scripts/build_manifest.py`, `corpus_rules.py`, `style-questions.json` | `review-digest/scripts/` |
| `stats-consistency-review/scripts/tests/conftest.py`, `test_build_manifest.py`, `test_check_facts.py`, `test_check_style.py` | `review-digest/scripts/tests/` |
| `stats-review/references/anomaly-tests.md` | `review/references/anomaly-tests.md` |
| `stats-review/references/methods/*.md` (17 cribs; list in its `README.md`) | `review/references/methods/` |

## Adapted files

Rewritten for the clinical setting; compare with the upstream file when upstream
changes.

| Here | Upstream source |
|---|---|
| `stats-review/SKILL.md` | `review/SKILL.md` |
| `stats-review/document/SKILL.md` | `review/paper/SKILL.md` |
| `stats-review/code-and-data/SKILL.md` | `review/code-and-data/SKILL.md` |
| `stats-review/statements/SKILL.md` | `review/claims/SKILL.md` |
| `stats-review/challenge/SKILL.md` | `review/challenge/SKILL.md` |
| `stats-review/verdict/SKILL.md` | `review/verdict/SKILL.md` |
| `stats-review/modules/rct-diagnostics/` | `review/modules/experiment-diagnostics/` |
| `stats-review/modules/small-n-diagnostics/` | `review/modules/small-n-diagnostics/` |
| `stats-review/modules/sample-size-diagnostics/` (warrant grades) | `review/modules/whimsical-assumptions-diagnostics/` |
| `stats-review/modules/simulation-diagnostics/` | `review/modules/quantitative-model-diagnostics/`, `review/references/simulation-harness.md` |
| `stats-review/modules/observational-diagnostics/` (adjustment sets) | `review/modules/controls-samples-diagnostics/` |
| `stats-review/references/simulation-harness.md`, `construction-validity.md`, `source-protocol.md`, `literature-protocol.md` | same names in `review/references/` |
| `stats-review/references/statement-test-matrix.md` | `review/references/claim-test-matrix.md` |
| `stats-review/references/statement-grading-cases.md` | `review/references/claim-grading-cases.md` |
| `stats-review/references/chain-map.md` | `review/references/chain-map-protocol.md` |
| *Agents and cost* in `stats-review/SKILL.md` | `review/references/coordinator-protocol.md` (kept in the skill here) |
| `stats-review/assets/report-template.md` and the ledger CSV templates | `review/assets/` |
| `stats-review/scripts/check_job.py` | `review/scripts/check_manifest.py` (concept) |
| `stats-review/scripts/build_challenge_packet.py` and its test | `review/scripts/build_challenge_packet.py` (concept: this suite's files and columns; states each variant's estimate and precision beside its baseline, flags nothing) |
| `stats-review/scripts/check_suite_version.py` and its test | `review/scripts/check_suite_version.py` |
| `stats-review/spec-changes.csv` (format; rows restart at R001) | `review/spec-changes.csv` |
| `stats-review-audit/SKILL.md`, `references/audit-cases.md` | `audit-review/` |
| `stats-review-audit/scripts/check_spec_drift.py` and its test | `audit-review/scripts/check_spec_drift.py` (this suite's scopes; reads the intake record through `jobfiles.py`; a `done:` path is a file inside the job) |
| `stats-review-audit/scripts/check_coverage.py` | `audit-review/scripts/check_coverage.py` (concept) |
| `stats-review-audit/scripts/check_generalizations.py` and its test | `audit-review/scripts/check_generalizations.py` (concept: lists the sentences and checks their dispositions, without the signed-table check and with a narrower list of exempt phrases; a `verified:` path is a file inside the job) |
| `stats-consistency-review/SKILL.md` | `review-digest/SKILL.md` |
| `stats-consistency-review/scripts/check_facts.py`, `check_style.py` | `review-digest/scripts/` (this suite's fields; failures-only rule limited to the issue list and blind to the fix that ends an issue; the intake scan is no source of a number) |
| `stats-consistency-review/scripts/check_issue_coverage.py`, `render_review.py` | `review-digest/scripts/check_ledger_coverage.py`, `render_digest.py` (concepts) |

## New here

The clinical modules `estimand`, `missing-data`, `time-to-event`, `multiplicity`,
`regression-model`, `prediction-model` and `bayesian`; the references
`product-profiles.md`, `data-access.md`, `clinical-guidelines.md`, `estimands.md`,
`quarto-r-audit.md`, `r-traps.md`, `worked-cases.md`; the assignment, intake, agents and progress templates, the
consistency matrix, arithmetic checks, SAP adherence, specification map, assumption
ledger and questions templates, `recompute.R` and `inline_values.R`; `jobfiles.py`, `scan_job.py`,
`new_job.py` and the job `.gitignore` it writes (`assets/job-gitignore`); the whole
`stats-synthetic-data` skill; `issues.py`, `annotate_source.py` and
`check_dispositions.py`.

## Outside this folder

`../../chat-skills/stats-document-check/` condenses `stats-review/document/SKILL.md`
(adapted from upstream `review/paper/SKILL.md`) for Claude chat, with a Python port of
the document stage's helpers in `recompute.R` and unchanged copies of four references
(three new here, and the statement-grading cases); it carries
`LICENSE-research_skills`.

## Not carried over

The econometric modules (IV, difference-in-differences, RDD, shift-share, synthetic
control, panel, time series, cross-sectional, scale-sensitive, theory, quantitative
model, whimsical assumptions, controls and samples) except where adapted above; the
design matrix and software examples; 43 further method cribs, most of them
econometric;
`check_inference.py` (Stata bootstrap gate); `deposit_inventory.py` and
`prewhiten.R`; the fairness scanner gate (replaced by a manual collegial-register
pass); the evaluator digest renderer. For a product with an econometric design, the
code-and-data stage points to the upstream module of that design when the upstream
suite is installed beside this one.

From versions 0.9.2 to 0.9.8, not carried over, or present here in another form:

- **The update check before a run.** A review runs at the suite version its intake
  records; updating the skills is the operator's step.
- **Econometric, or dependent on analysis data most reviews here do not open**: fast
  copies of a replication package; the Bayesian-bootstrap check of a normal
  approximation with `sk_distance.py`, and the audit of the authors' resampling loops
  (the one to revisit for a report whose intervals come from a bootstrap); Conley and
  Conley–Kelly–Kozbur standard errors; Shapley and LMG shares; construct composition
  and `source_accounting.py`; the variant moments file.
- **Sensitivity discipline without flags.** The manifest has no `causal_timing` column
  (covariates the review adds are ruled in `construction-validity.md`), the gate
  computes no hazard flags, and there is no `check_overclaims.py`: the packet puts
  each variant beside its baseline and the single changes of a stack, and the
  challenge and the verdict decide. A gate on the wording is a candidate once runs
  show the rule broken.
- **The verdict's write-back to the ledger and the three-way check.** The CSV keeps
  the statements stage's grades here, and the verdict gate requires a reason for every
  row whose grade moves.
- **A worker opening the evidence for the verdict agent.** The verdict agent here
  opens the log, script or page a row turns on itself.
- **One owner for a check several modules could run**, and modules dispatched before
  the stage's last part: not yet. The modules point to each other; their shared checks
  would first have to be assigned.
- **The scoped re-pass** after an edit to the form's ledger, and the word-overlap rule
  of the coverage check, which this suite's check does not have.
- **Already here in the suite's own form**: the line on AI authorship (the form's
  header), the paragraph on what the evidence establishes (the general comments open
  with its bottom line), protection of primary sources (product, governing documents
  and data stay untouched).
- **Layering.** The coordinator's rules stay in `stats-review/SKILL.md`; the design
  matrix was never carried over.

## Following upstream

`../../tools/upstream_diff.sh <path to a research_skills clone>` lists what changed
upstream since the commit above in the files this suite derives from, with the
upstream changelog. The clone must hold that commit: a clone of upstream, or of the
fork once it is synced. Port what applies, bump the suite version in all four
`SKILL.md` files, add rows to `stats-review/spec-changes.csv` for changed requirements,
and update the commit recorded here.
