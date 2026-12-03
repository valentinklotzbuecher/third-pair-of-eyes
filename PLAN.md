# Plan: a sign-off pack for the human reviewer (`stats-signoff`)

**Status: proposal.** Nothing here is agreed until the owner settles the list under
"Decisions first". This is the working file of the branch `signoff-pack`: delete it
before the branch merges to `main`; what it decides ends up in the skill, the standard
and `spec-changes.csv`.

Written on 3 December 2026 against suite version 0.4.1 (`main` at `8a7d5e9`), from a
planning conversation. Every file name, column and status word below was read from
this repository that day. Nothing in the design has been built or run on a job.

## Why

The suite prepares the human consistency review by finding what is wrong. The form's
issue list reports failures only (the register gate enforces it); what held, on what
evidence, and what no check reached stays in `SYNTHESIS.md` and the ledgers, and the
reviewer is not led through them. The second statistician signs the form. To sign,
they need three things the suite does not hand them:

- where in the code each load-bearing statement is made, and what the code decides
  that no document dictates;
- for each statement, what was checked, by which kind of check, and what was not;
- a place to record what they verified themselves and what they relied on.

A review that raises no major issue gives the reviewer the least to go on, and that is
where a signature rests most on the review.

The recorded demo runs point the same way (`scto-ai-review`,
`demo/runs/scoreboard.csv`): every run found every planted issue, so the score no
longer separates approaches; no test case is free of planted issues, so a correct "no
changes needed" is never scored; and the score rates the tool's findings, never the
reviewer's decision.

What others found, and what the design takes from it:

- **Reviewers who start from an automated review look where it looked.** In a
  controlled experiment (29 developers, 72 reviews) they judged most of its issues
  valid, stayed on the code it had flagged, found more low-severity issues but no more
  high-severity ones, and were neither faster nor more confident (Tufano et al. 2025).
  So the reviewer reads a map without verdicts first, and the issues last.
- **Understanding the code is the main difficulty of review** (Bacchelli and Bird
  2013). So the first deliverable orients and does not judge.
- **Replication packages tie each exhibit to its program.** The social science data
  editors' README template asks for a list of tables and programs: which script, and
  ideally which line, makes each table, figure and in-text number (Vilhuber et al.
  2022). The result map is that list for a clinical product.
- **With AI-written code, review gets harder upstream.** Reviewers report larger
  changes, less time and authors less able to explain their change; the workflow
  strategies they rate most helpful are a self-review before submission and the
  author's intent handed to the reviewer (Newman et al. 2026; reported helpfulness,
  not measured outcomes). So the author runs the review and the pack before handing
  over, as the suite already has it.
- **Reliance on an AI's answer can be designed down.** Designs that force people to
  engage before they see or accept the AI's suggestion reduced overreliance compared
  with explanations alone (Buçinca et al. 2021), and an explanation lowers overreliance
  only when checking it costs less than doing the task (Vasconcelos et al. 2023). So
  there is an own pass before the evidence, and every evidence claim is one link from
  its script, log or line.
- **An agent's analysis errors do not show in its output.** A cohort boundary, a
  covariate that did not belong in the model and an inverted hazard ratio sat in runs
  that completed and read plausibly; the authors name the model formula against the
  SAP, the cohort boundaries and the direction of the effect as what a human must
  check (Wu et al. 2026). These are standing worklist items.
- **GCP asks for the record and names no method.** Documented quality control of
  statistical programming and analysis, traceable derivations, outputs traceable to
  their programs (ICH E6(R3), section 3.16.2; Finnemeyer and Phares 2026). A network
  of academic trials units sets the method by risk: independent programming for the
  primary outcome, safety, complex derivations and analysis populations; output checks
  with code review for simple derivations (Gamble et al. 2024). So the minimum
  evidence for a statement follows its kind, its centrality and the product's risk.

## What is built

1. **`stats-signoff`**, a fifth skill. From a finished `stats-review` run and its
   consistency review it writes into the job:
   - `REVIEW_MAP.md` / `.html`: where things are. No verdict.
   - `EVIDENCE.md` / `.html`: for each statement, what was checked, by which type of
     check, with what result, and what was not checked; then the reviewer's worklist.
   - `SIGNOFF.md`: the reviewer's record, written once as a template.
2. **The sign-off standard**, `stats-signoff/references/signoff-standard.md`: two
   pages a statistician can read without the skills. The evidence types, the minimum
   per statement, the reviewer's path, the record, the limits.
3. **Test cases and scoring** in a separate private repository (below). Never here: an
   answer key in a public repository is one web search away from any agent.

Not built: a new check, a new finding type, a severity, or any change to what the five
stages decide.

## Rules of the pack

1. **Extraction, never re-adjudication.** `holds`, the kernel and the limits come from
   `SYNTHESIS.md` as it stands. A gap the pack exposes (a primary statement that holds
   with no evidence behind it) is a finding-bearing `ERRATA.md` item for the verdict
   stage, never an in-place fix; the form is not final until the item is closed.
2. **The map carries no verdict.** No `holds` value, no severity, no finding, no result
   of a check, no specification-map `status`. It says where a number is made
   (`file.qmd:line`, or "typed in the prose: no code computes it") and what the code
   decides, never whether either is right.
3. **Evidence is typed, never summed.** A statement's evidence is listed by claim and
   type (table below); there is no score. A run on synthetic data is evidence about
   the code's behaviour and never about a printed number (the suite's rule on what a
   data mode allows).
4. **Every link resolves.** A `file.qmd:line` exists in `01_product/`; an evidence path
   exists in the job and is committed with it; nothing links to a copy of the product,
   its documents, literature or data (`NEVER_LINKED` in `issues.py`).
5. **Limits are counted.** Statements with no evidence beyond reading; printed tables,
   figures and chunks no ledger names; checks recorded `unverified-here`, `PROXY`,
   `NOT_RUN` or `BLOCKED`: each a number and a list, never a sentence of reassurance.
6. **The agent decides nothing in the record.** It never writes a decision on a
   statement, a worklist item or a Decision box, and never the reviewer's name.
   `SIGNOFF.md` is written once and never overwritten, like `DISPOSITIONS.md`.
7. **The record binds to the version reviewed.** It carries the hashes of the product
   files from the intake scan and of `SYNTHESIS.md`; the gate fails when either no
   longer matches.
8. **The run's data rules bind.** Aggregates only; the clearance scan before anything
   is opened; the data mode as the assignment set it.
9. **Proportion.** Limits by size class in `jobfiles.py` (`WORD_LIMITS`): the pack is
   read in the time a review takes.
10. **Counts are about the method.** Numbers drawn from sign-off records (what
    reviewers verify, drop or add) are reported across reviews, never per reviewer.

## The reviewer's path

`REVIEWER.md` leads through five steps, in this order:

1. **Map.** `REVIEW_MAP.html`: the product's identity and versions, a reading path
   through the code for each primary statement, the result map, the choices.
2. **Own pass.** With the map and the product only. What the reviewer finds goes under
   "Own findings" in `SIGNOFF.md`, or `none`.
3. **Evidence.** `EVIDENCE.html`: per statement, the checks behind it and its limits;
   then the worklist, item by item.
4. **Issues.** `CONSISTENCY_REVIEW.html` and `DISPOSITIONS.md`, as now. Each own
   finding then gets `matches: <label>` or `new`.
5. **Record.** One decision per statement and per worklist item, the Decision boxes as
   the reviewer sets them, name and date; then `check_signoff.py`.

Two finding lists made independently (the reviewer's own pass, the form's issues) are
also what an estimate of the issues both missed needs: capture–recapture on the
overlap of independent reviewers' findings (Eick et al. 1992). With a handful of
issues per review the estimate is usable only pooled over many reviews, and issues
that are easy for both lists bias it downward: read it as a lower bound.

## What the skill writes

Authored by the sign-off agent, each gated, under `analysis/signoff/`:

| File | One row per | Columns |
|---|---|---|
| `chunk-map.csv` | R chunk of every Quarto source in `01_product/` | `chunk` (the label, or `chunk@<line>` as `check_coverage.py` names it) · `lines` · `role` (`setup`, `data`, `derivation`, `model`, `simulation`, `table`, `figure`, `inline`, `helper`, `not-evaluated`) · `computes` (one phrase) · `feeds` (printed references, or `none`) · `reads` (files, or `none`) |
| `result-map.csv` | statement row of the synthesis's statement ledger | `row_id` · `chunks` (those that make the statement, in the order the number is made) · `made_at` (`file.qmd:line` of the printed number or specification) · `no_code` (the reason, when no chunk makes it: stated in the prose only, a number typed in the prose, a plan with no code yet) |
| `evidence-links.csv` | pairing of a statement row with a ledger row that bears on it | `row_id` · `claim` · `type` · `ledger` (path) · `key` (the ledger row's ID, or its identifying cells) · `note` |
| `choices.csv` | analytic choice in `construction-ledger.md` | `choice` · `location` · `forced_by` (`design`, the governing document named, or `none`) · `justification` (as the product gives it, with its location, or `none stated`) · `alternatives_run` (manifest IDs, or `none`) · `rows` |
| `worklist.csv` | check the reviewer does personally | `item` · `kind` (`below-minimum`, `choice`, `limit`, `judgement`, `spot-check`) · `row_id` · `open` (path and line, or page) · `expect` (what the reviewer should see there) · `minutes` · `why` |

A statement row with no evidence carries one link row with `type` `none` and the reason
in `note`. The worklist is generated by rule (below); the agent then fills `open` and
`expect`.

Rendered by script, never by hand:

- **`REVIEW_MAP.md` / `.html`**
  - `## Product`: title, internal ID, revision, the files with their hashes, the
    render environment, the governing documents with their versions (`00_INTAKE.md`,
    `review/intake-scan.json`).
  - `## Reading path`: for each primary statement, the chunks from the data read or
    the planning values to the printed number, in order.
  - `## Result map`: each statement verbatim with its printed location; kind;
    centrality; the chunks and lines that make it; the files it reads.
  - `## Choices`: the discretionary ones first.
  - `## Source layout`: every chunk.
  - `## Not on the map`: printed tables, figures and chunks no statement row depends
    on; the number of inline `r` expressions; files the code reads and does not
    create.
- **`EVIDENCE.md` / `.html`**
  - `## Status of the review`: the synthesis's status and header line, the depth, the
    data mode, whether the challenge stage ran.
  - `## Statements`: statement; centrality; `holds`; evidence by claim, with type and
    result; limits; links.
  - `## Below the minimum`, `## Limits` (the synthesis's limits, manifest rows not
    `done`, the coverage counts), `## Worklist`, `## Evidence files`.
- **`REVIEWER.md`**, rewritten for the five-step path when the pack is built.
- **`SIGNOFF.md`**, the template:

  ```markdown
  # Sign-off: <product title> (<internal ID>, <revision>)

  reviewer:
  date:
  product: <file> sha256:<first 12> ; <file> sha256:<first 12>
  review: <job path> · suite <version> · depth <depth> · data mode <mode> · SYNTHESIS.md sha256:<first 12>
  own pass before the evidence and the form: undecided

  ## Own findings

  - undecided

  ## Statements

  - ST01 (primary): undecided
    <the statement's first 80 characters>

  ## Worklist

  - W1 (spot-check, ST01): undecided
    <the item>

  ## Decision

  - [ ] Statistical product needs minor changes in the text
  - [ ] Statistical product needs major changes in the text (second review necessary)
  - [ ] Statistical product needs minor changes in the R programming
  - [ ] Statistical product needs major changes in the R programming (second review necessary)
  - [ ] Clarifications required about code or methods (meeting or communication)

  signed: no
  ```

  The reviewer replaces each `undecided`: the own pass with `yes` or `no`; the own
  findings with `none` or one line each, later ending in `matches: <label>` or `new`; a
  statement with `verified — <what I checked>`, `relied` or `not accepted — <reason>`;
  a worklist item with `done — <what I saw>` or `skipped — <reason>`. The last lines
  follow what the signature attests (first decision below).

## Evidence types

`claim` is what the evidence bears on; `type` is the kind of check. The type is
authored in `evidence-links.csv`, and the gate refuses a type its ledger row cannot
carry.

| Claim | Type | It shows | The ledger row must have |
|---|---|---|---|
| `number` | `print` | the printed number agrees with the printed numbers it derives from | `arithmetic-checks.csv`: `result` `match`, `rounding` or `within-band` |
| `number` | `re-run` | the product's own code reproduces the printed number | `results.csv`: `row_role` `rebuttal`, `state` `done` or `PROXY`, `validity` `clean`, `data_mode` `none` or `shared`, a `printed_value` |
| `number` | `independent` | a second method, its inputs taken from the sources and not from the product's code, agrees with the printed number | `results.csv`: `row_role` `verdict-bearing`, `state` `done`, `validity` `clean`, `data_mode` `none` or `shared`, a `printed_value` |
| `implementation` | `code-read` | the code implements the printed specification, by reading | `spec-map.csv`: `status` `identical` |
| `implementation` | `synthetic-run` | the code runs on synthetic `base` and `edge` data, and its analysis sets, derived variables and fitted models are the specified ones | `battery-manifest.csv`: `data_mode` `synthetic`, `state` `done`, `validity` `clean` |
| `implementation` | `known-truth` | the estimator recovers an effect planted in synthetic `truth` data | as `synthetic-run`, on the `truth` replicates |
| `robustness` | `alternative` | a defensible alternative was run, and the row records what it did to the statement | `results.csv`: `row_role` `verdict-bearing`, `state` `done`, `validity` `clean` |
| `documents` | `documents` | the element agrees with the governing documents | `consistency-matrix.csv`: `status` `consistent`; or `sap-adherence.csv`: `performed as specified` |
| `source` | `source` | a planning value is in the source cited for it | `assumption-ledger.csv`: `warrant` `SOURCED` or `DERIVED` |

A `PROXY` re-run and a `within-band` arithmetic check are shown as such, with the band.
A row whose `validity` is not `clean`, or whose `state` is `DATA_NOT_SHARED`, `NOT_RUN`,
`BLOCKED` or `NONREPRODUCED`, is never evidence for a statement: it goes under Limits,
or it is already a finding.

This vocabulary is the part of the plan most likely to change. Settle it on a real job
(the map milestone) before a script depends on it.

## The minimum (proposed defaults for the standard)

A minimum is what the reviewer may expect to exist before relying on a statement. It
is never a gate on the product: a row below its minimum becomes a worklist item, and
the reviewer verifies it, asks for the missing check, or accepts the limit and says
so.

| Statement kind | `primary` | `supporting` |
|---|---|---|
| `calculation` | number: `independent`; implementation: `code-read` | number: `re-run` or `print` |
| `result` | number: `re-run` in data mode `shared`, otherwise `print` with the limit stated; implementation: `code-read` | number: `print`; implementation: `code-read` |
| `specification` | `documents`; `code-read` where code implements it | `documents` |
| `assumption` | `source` | `source` |
| `interpretation` | no type applies: always a `judgement` item on the worklist | the same |

At high product risk (`final-product-risk: high`, a confirmatory report) a primary
result's analysis set and derived variables need more than reading: `synthetic-run`
with edge data, reproduction on shared data, or (later) a second implementation.

## Worklist rules

Generated in this order, primary rows first:

1. `below-minimum`: every row under its minimum.
2. `choice`: every choice with `forced_by` `none` and `alternatives_run` `none`.
3. `limit`: every limit that leaves a primary or supporting row `unverified-here` or
   `untested`, or resting on a `PROXY`.
4. `judgement`: what no check settles. Each `interpretation` row; the plausibility of
   each primary planning value for this population; for a report, the model formula
   against the SAP, the analysis-set boundaries and the direction of the effect.
5. `spot-check`: for each primary row, one evidence link to open, with what it should
   show.

At most about 10 items for a short product and 25 for a long one; what does not fit
stays in `EVIDENCE.md` under Limits, counted.

## Gates

`stats-signoff/scripts/check_signoff.py`, standard library only.

**`--stage map`** fails when:

- an R chunk of the source has no row in `chunk-map.csv`, or two (the chunk list is
  the intake scan's, `quarto_sources[].chunks`);
- a `lines`, `location` or code reference does not resolve to a line of a file in
  `01_product/`;
- a statement row has no row in `result-map.csv`, or a `primary` or `supporting` one
  has neither `chunks` nor a `no_code` reason;
- a `chunks`, `rows`, `row_id` or `key` cell names a chunk, a statement row or a ledger
  row that does not exist;
- the rendered map carries a verdict: a `Holds` column or one of its values as a cell,
  a severity, a finding ID, or a specification-map `status` (a fixed list in the
  script, tested);
- the map exceeds its length for the size class.

**`--stage evidence`** fails when:

- a link's `type` is one its ledger row cannot carry, or a `synthetic` row is linked
  to the claim `number`;
- a statement row has no link row at all;
- a `primary` row that holds has only `type` `none` and no `ERRATA.md` item names it;
- a worklist rule yields an item that `worklist.csv` lacks, or an item has no `open`
  or no `expect`;
- a linked path is missing from the job, or is one the job never commits.

**`--stage record`**, run by the reviewer, fails when:

- `reviewer`, `date` or the own-pass line is empty or `undecided`;
- a `primary` or `supporting` statement, or any worklist item, is `undecided`; a
  decision is outside the vocabulary; `verified`, `not accepted` or `skipped` has no
  text after the dash;
- an own finding has neither `matches:` nor `new` once `DISPOSITIONS.md` is complete;
- a label or statement no longer matches the current `SYNTHESIS.md`, or its hash
  differs from the one recorded (the message names the rows that changed);
- with `--product <path>`, a product file's hash differs from the one recorded;
- `check_dispositions.py` fails.

It prints the form's computed Decision boxes beside the reviewer's, without failing on
a difference, and with `--json` the counts: statements verified, relied on and not
accepted, by centrality; worklist items done and skipped, by kind; own findings,
matched and new; the dispositions.

## Changes to the existing suite

- Version 0.5.0 in all five `SKILL.md` files; `SUITE` in `check_suite_version.py`
  gains `stats-signoff`, with its test.
- `spec-changes.csv`: an `added` row for the skill and its outputs (scope
  `stats-signoff`); a `changed` row for the path `REVIEWER.md` gives (scope
  `stats-consistency-review`); a `layout` row for the job tree (scope `stats-review`).
  In `check_spec_drift.py`, add `stats-signoff` to `DOWNSTREAM_SCOPES`, so that its
  rows are not pending items of a review.
- `stats-review/SKILL.md`: the job tree, and the sentence on what follows the verdict.
- `stats-consistency-review`: the hand-off step and `REVIEWER_NOTE` in
  `render_review.py` say that the pack, where built, rewrites `REVIEWER.md`. The form
  itself does not change.
- `jobfiles.py`: `WORD_LIMITS` for the map and the evidence.
- `CLAUDE.md`, `README.md` (the skills table, the reviewer's step, the linking loop,
  the test command, the layout, the status paragraph), `AGENTS.md`, `UPSTREAM.md`
  ("New here").
- `chat-skills/`: untouched; the document stage does not change.

## Running it

- One fresh agent, after `render_review.py --finalize`. It reads the ledgers, the
  synthesis and the source, authors the five files and runs the builders and gates. It
  re-runs no check and rates nothing. Set its tool-call budget by size class after the
  first demo run (start at about 40 for a short product).
- Every depth. At `quick` the evidence states that no challenge stage ran.
- Tests under `stats-signoff/scripts/tests/`, built on
  `stats-review/scripts/tests/jobfixture.py`, with invented numbers: one test per line
  that fails a gate above, and one job that passes all three stages. Add the folder to
  the test command in `CLAUDE.md` and `README.md`.
- Develop against a demo job in `jobs/` (git-ignored). Give a run only the kit's
  `demo/sse/`; a session that reviews never opens the kit's answer key.

Open design questions, to settle in the map milestone:

- Should the code-and-data stage write the chunk map as part of its trace? It reads
  every chunk anyway; the sign-off agent would then only build from it.
- How does a synthetic row name its dataset (`base`, `edge`, `truth`): in the manifest
  if runs already say it there, otherwise in the link's `note`.
- Is a results row identified by `spec_id` alone, or by `spec_id` and `quantity`?

## Test cases and scoring (separate, private repository)

Working name `stats-review-cases`. The two public demos stay in `scto-ai-review` as
open practice cases.

```
cases/<case>/product/<variant>/   the only folder an approach may see
cases/<case>/key/                 answer-key.md and the script that recomputes it, per
                                  variant, with the expected Decision boxes;
                                  comprehension.csv; map.csv
cases/<case>/runs/<date>_<approach>_<variant>/   what the approach returned, and SCORE.md
scoreboard.csv
tools/                            scoring scripts
protocol/                         the reviewer pilot
```

- **Variants.** `planted` and `clean`. A clean variant is clean by agreement, never by
  construction: two statisticians sign it independently before it enters the set, and
  what they flag is fixed or entered in the key as a known minor issue. (Each recorded
  demo run found one to three valid issues nobody planted.)
- **`comprehension.csv`**: about ten questions per case on what the code does (which
  test, which analysis set, what happens to a missing outcome), each with a closed
  answer a script recomputes. It tests the bridge and needs no planted issue; compare
  the comprehension audits of Bodkin et al. (2026).
- **`map.csv`**: printed reference, value, and the chunk that makes it.
- **Scores per run**, added to the present columns: the variant; whether the computed
  Decision boxes are the key's; false Major and Minor issues on the clean variant; the
  share of `map.csv` the result map gets right; the comprehension questions a fresh
  agent answers correctly from the pack alone, and from the product alone; words,
  minutes, cost.
- **First cases.** A clean variant of DEMO-TKA; a first run of DEMO-CRT; one short
  report with synthetic data cleared as shared, since an SSE exercises little code.
- **The reviewer pilot** asks whether a reviewer with the pack decides better and
  faster, and relies less blindly, than with the form alone. Its protocol lives in
  `protocol/` only, so that no participant reads it here.

## Milestones

Each is one reviewable change. In order:

1. **Decisions.** The owner settles the list below. Done when each has an answer in
   this file.
2. **The standard, first draft.** `signoff-standard.md`: the evidence types, the
   minimum, the path, the record, the limits, the sources. Done when it fits two
   pages, every rule in it is checkable, and the owner would hand it to a colleague.
3. **The map.** The skill folder, `SKILL.md` (the map part), `chunk-map.csv`,
   `result-map.csv`, `choices.csv`, the map builder, `check_signoff.py --stage map`,
   tests. Done when
   the gate passes on a demo job, and a statistician who did not write the product
   answers that case's comprehension questions from the map and the product alone.
4. **Evidence and record.** `evidence-links.csv`, `worklist.csv`, the evidence
   builder, the `SIGNOFF.md` template, the other two gate stages, tests. Done when the
   gates pass on the demo job and the owner completes a record from start to end.
5. **Suite integration.** Everything under "Changes to the existing suite". Done when
   the full test command and `check_suite_version.py` pass; tag `skills-v0.5.0` after
   one run through all five skills.
6. **The cases repository.** The layout, the scoring scripts, the three first cases.
7. **The pilot**, then a revision of the standard from what it shows.

Later, each with its own plan: a second implementation written by an agent from the
governing documents and compared with the product's code on the same synthetic data
(Yan and Zhang 2026 describe agent-written QC programs in industry); map comments in a
copy of the source, beside the `REVIEW` comments; a script that pools sign-off counts
across reviews.

## Decisions first

1. **What the signature attests.** The wording the department uses for the second
   statistician's sign-off decides the last lines of `SIGNOFF.md`. This plan does not
   know it.

   **Answer (3 December 2026).** It is not a real signature. There is no wording to
   attest. "Sign-off" names what the pack should enable: the reviewer should be more
   comfortable signing off on the code than without the structured AI support.

   What follows for the record, to confirm with the draft of the standard: it attests
   nothing. It keeps `reviewer:` and `date:`, as `DISPOSITIONS.md` does, and has no
   `signed:` line.
2. **The own pass**: required, recommended, or only an arm of the pilot?

   **Answer (3 December 2026).** Recommended. The path asks for it. The record states
   `yes` or `no`, and the gate accepts either. The pilot can still compare reviews
   with and without it.
3. **The minimum table**: adopt, change, or leave out of the first version? Who sets a
   product's risk, and is `final-product-risk` the field?

   **Answer (3 December 2026).** Adopt the table in the first version, marked
   provisional until it has been tried on a real job in the map milestone. The risk is
   the product's `final-product-risk`, which its author sets in the front matter. The
   statistician who asks for the review can override it in the assignment. Empty in
   both means the risk is not stated: the high-risk rule does not apply, and the pack
   says so under Limits.

   What follows: the assignment has no risk line today. It gains one that the intake
   scan reads (suite integration).
4. **Granularity**: a decision on every `primary` and `supporting` row, or on
   `primary` rows only for a short product?

   **Answer (3 December 2026).** A decision on every `primary` and `supporting` row,
   at every size. `peripheral` rows get none.
5. **A map without a review**: may the map be built after the document and
   code-and-data stages alone, as a cheap product of its own?

   **Answer (3 December 2026).** Yes, as a later milestone of its own. The standard
   says the map can stand alone. The first version builds it from a finished review
   only: a stand-alone map needs a result map keyed on printed tables, figures and
   numbers in place of statement rows.
6. **Names**: `stats-signoff`, `REVIEW_MAP`, `EVIDENCE`, `SIGNOFF`.

   **Answer (3 December 2026).** `stats-signoff`, `REVIEW_MAP` and `EVIDENCE` stay. The
   reviewer's record is `REVIEW_RECORD.md`, so that nobody who finds it beside the
   product reads it as a signed document or as the form. Read `SIGNOFF.md` as
   `REVIEW_RECORD.md` everywhere in this plan.
7. **Where the standard is published**: in this public repository (the default here),
   or internally first.

   **Answer (3 December 2026).** In this repository, marked as a draft: a proposal not
   yet tried on a review. It names no department and carries no internal wording.

## Sources

- Bacchelli A, Bird C. Expectations, outcomes, and challenges of modern code review.
  ICSE 2013. <https://doi.org/10.1109/ICSE.2013.6606617>
- Bodkin RJ, Sokhansanj BA, Hadfield G. Comprehension audits to mitigate risks from
  automated AI research. 2026. <https://arxiv.org/abs/2610.10064>
- Buçinca Z, Malaya MB, Gajos KZ. To trust or to think: cognitive forcing functions
  can reduce overreliance on AI in AI-assisted decision-making. Proc ACM Hum-Comput
  Interact 2021;5(CSCW1):188. <https://doi.org/10.1145/3449287>
- Eick SG, Loader CR, Long MD, Votta LG, Vander Wiel SA. Estimating software fault
  content before coding. ICSE 1992:59–65. <https://doi.org/10.1109/ICSE.1992.753490>
- Finnemeyer M, Phares C. Next generation QC workflow optimization: current practices
  and future directions from the Emerging Trends and Technologies Working Group. PHUSE
  US Connect 2026, paper ET09.
  <https://phuse.s3.eu-central-1.amazonaws.com/Archive/2026/Connect/US/Austin/PAP_ET09.pdf>
- Gamble C, Lewis S, Stocken D, Juszczak E, Bradburn M, Doré C, Kean S. Determining a
  risk-proportionate approach to the validation of statistical programming for
  clinical trials. Clin Trials 2024;21(1):85–94.
  <https://doi.org/10.1177/17407745231204036>
- ICH E6(R3) Guideline for good clinical practice, consolidated guideline (file dated
  16 June 2026), section 3.16.2, Statistical programming and data analysis.
  <https://database.ich.org/sites/default/files/ICH%20E6%28R3%29_Step4_FinalConsolidatedGuideline_2026_0616_.pdf>
- Newman K, Bird C, Butler J, Murphy-Hill E. Level up! AI-driven challenges and
  adaptations to code review practices. 2026. <https://arxiv.org/abs/2611.18939>
- Tufano R, Martin-Lopez A, Tayeb A, Dabić O, Haiduc S, Bavota G. Deep learning-based
  code reviews: a paradigm shift or a double-edged sword? ICSE 2025.
  <https://arxiv.org/abs/2411.11401>
- Vasconcelos H, Jörke M, Grunde-McLaughlin M, Gerstenberg T, Bernstein MS, Krishna R.
  Explanations can reduce overreliance on AI systems during decision-making. Proc ACM
  Hum-Comput Interact 2023;7(CSCW1):129. <https://doi.org/10.1145/3579605>
- Vilhuber L, Connolly M, Koren M, Llull J, Morrow P. A template README for social
  science replication packages, v1.1. 2022. <https://doi.org/10.5281/zenodo.7293838>
- Wu Y, Fu DJ, Zhou Y, Wagner SK, Keane PA. Performance, failures, and oversight of a
  large language model agent for clinical data analysis: evaluation study. J Med
  Internet Res 2026;28:e99597. <https://doi.org/10.2196/99597>
- Yan J, Zhang J. Eliminating QC programming duplication through Claude AI-assisted
  independent code generation: a practical framework for regulatory-compliant
  validation. PharmaSUG 2026, paper AI-201.
  <https://pharmasug.org/proceedings/2026/AI/PharmaSUG-2026-AI-201.pdf>

## Starting a Claude Code session on this plan

```text
Read PLAN.md and CLAUDE.md. Write no code yet.
1. Check the plan against the repository as it is now: list every file name, column
   or status word in it that no longer matches.
2. Ask me the questions under "Decisions first", one at a time, and write my answers
   into PLAN.md.
3. Then propose the second milestone (the standard, first draft) as one change I can
   review.
```
