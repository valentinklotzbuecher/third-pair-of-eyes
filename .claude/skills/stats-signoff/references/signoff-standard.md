# The sign-off standard

**Draft, 3 December 2026.** A proposal, not yet tried on a review. The minimum is
provisional.

Sign-off is the second statistician's decision in the consistency review of a
statistical product. This standard says what an AI-assisted review ("the AI review")
hands the reviewer, what they check themselves and what they record. The aim is a
reviewer more comfortable signing off on the code than without the AI review, having
seen where the numbers are made, what was checked and what was not.

A **statement** is a sentence or number the product rests on. Its kind is `calculation`
(a number derived from others), `result` (an estimate or test), `specification`,
`assumption` (a planning value) or `interpretation`. It is `primary` (the main output),
`supporting` (a primary one rests on it) or `peripheral`. The AI review finds that it
`holds`, holds in a `narrower` form or is `not established`.

The **pack** is three files: `REVIEW_MAP` (for each statement the file and line where
the code makes it, or that no code does; what each chunk does; which analytic choices
no document dictates), `EVIDENCE` (what was checked and what was not) and
`REVIEW_RECORD` (what the reviewer did). It adds no check, decides nothing and shows
aggregates only. A gap it exposes goes back to the AI review.

## Evidence types

`EVIDENCE` lists each statement's evidence by type, with the result. There is no score.

| Bears on | Type | Shows |
|---|---|---|
| number | `print` | it agrees with the printed numbers it derives from |
| number | `re-run` | the product's own code reproduces it; never counted as `independent` |
| number | `independent` | a second method agrees, on inputs from the sources and not from the code |
| implementation | `code-read` | the code implements the printed specification, by reading |
| implementation | `synthetic-run` | on synthetic data with edge cases, the analysis sets, derived variables and fitted models are the specified ones |
| implementation | `known-truth` | the estimator recovers an effect planted in synthetic data |
| robustness | `alternative` | a defensible alternative was run, with what it did to the statement |
| documents | `documents` | the element agrees with the governing documents |
| source | `source` | a planning value is in the source cited for it |

- Evidence is a check that ran, was valid and supports the statement. One that did not
  run or was not valid is a limit. One that contradicts the statement is a finding.
- Synthetic data show how the code behaves, never that a printed number is right.
- A substitute (a stand-in for a package) or agreement only within a band is shown as
  such.
- Every entry links to its script, log or ledger row, kept with the AI review. Every
  link resolves.

## The minimum (provisional)

What the reviewer may expect to exist before relying on a statement.

| Kind | `primary` | `supporting` |
|---|---|---|
| `calculation` | number: `independent`; implementation: `code-read` | number: `re-run` or `print` |
| `result` | number: `re-run` on shared data, otherwise `print` with the limit stated; implementation: `code-read` | number: `print`; implementation: `code-read` |
| `specification` | `documents`; `code-read` where code implements it | `documents` |
| `assumption` | `source` | `source` |
| `interpretation` | no type applies: a judgement item on the worklist | the same |

The minimum blocks nothing: a statement below it goes on the worklist. `peripheral`
statements have none. At high risk, the analysis sets and derived variables of a
primary result need a `synthetic-run` with edge cases or a `re-run` on shared data. The
risk is the product's `final-product-risk`, unless the assignment states another. Where
neither states it, the rule does not apply and the limits say so.

## The reviewer's path

1. **Map.** No `holds` value, no severity, no finding, no result of a check. It can be
   used on its own.
2. **Own pass** (recommended): the product with the map only, before anything else is
   opened.
3. **Evidence**, then the worklist, each item with what to open and what to expect
   there.
4. **Issues.** In the consistency-review form each issue is kept, edited or dropped.
   Each own finding is marked as matching an issue or as new.
5. **Record**, in `REVIEW_RECORD.md`: own pass `yes` or `no`; own findings, or `none`;
   each `primary` and `supporting` statement `verified — <what I checked>`, `relied` or
   `not accepted — <reason>`; each worklist item `done — <what I saw>` or
   `skipped — <reason>`; the form's Decision boxes as the reviewer sets them; name and
   date.

Only the reviewer fills the record: the AI writes no decision, no Decision box and no
name. The record carries the hashes of the product's files and of the AI review's
synthesis and no longer applies when either changes. It attests nothing and is not a
signature: the form stays the outcome of the consistency review. Counts from records
are reported across reviews, never per reviewer.

## The worklist

What the reviewer checks personally, primary statements first: at most about 10 items
for a short product (up to 10 pages), 25 for a long one. The rest is counted as a limit.

1. `below-minimum`: each statement under its minimum. The reviewer verifies it, asks
   for the missing check or accepts the limit and says so.
2. `choice`: each analytic choice that no design or document forces and that has no
   alternative run.
3. `limit`: each limit that leaves a primary or supporting statement unverified,
   untested or on a substitute.
4. `judgement`: each interpretation; whether each primary planning value is plausible;
   in a report, the model formula against the SAP, the analysis-set boundaries and the
   direction of the effect.
5. `spot-check`: for each primary statement, one piece of evidence to open.

## Limits

`EVIDENCE` counts what was not checked, each a number and a list: statements with no
evidence beyond reading; tables, figures and chunks that no check names; checks not
run, blocked, without shared data or run on a substitute. A printed result that rests
on unshared data is unverified. The pack does not show that the checks suffice, that an
interpretation is sound or that a planning value is plausible.

## Sources

The order of the path: Bacchelli and Bird 2013
([doi:10.1109/ICSE.2013.6606617](https://doi.org/10.1109/ICSE.2013.6606617)); Tufano et
al. 2025 ([arXiv:2411.11401](https://arxiv.org/abs/2411.11401)). The own pass and the
links: Buçinca et al. 2021 ([doi:10.1145/3449287](https://doi.org/10.1145/3449287));
Vasconcelos et al. 2023 ([doi:10.1145/3579605](https://doi.org/10.1145/3579605)). The
map: Vilhuber et al. 2022
([doi:10.5281/zenodo.7293838](https://doi.org/10.5281/zenodo.7293838)). The minimum
by risk: ICH E6(R3), section 3.16.2 on statistical programming and data analysis;
Gamble et al. 2024
([doi:10.1177/17407745231204036](https://doi.org/10.1177/17407745231204036)). The
judgement items: Wu et al. 2026 ([doi:10.2196/99597](https://doi.org/10.2196/99597)).
