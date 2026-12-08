---
name: stats-consistency-review
description: >-
  Compile a finished `stats-review` run into the consistency-review form for the
  human reviewer: Assignment, Decision boxes (computed), General comments, Major and
  Minor issues, Answers to the issues listed in the assignment, and what the review
  could not check. Writes the issue ledger ISSUES.md, gates it for facts, coverage and
  register, renders CONSISTENCY_REVIEW.md/.html (and .org), and can write REVIEW
  comments into a copy of the Quarto source, and hands the review to the human
  reviewer with the evidence behind each issue and a file for their decisions. Use when
  asked for "the consistency review", "the review form", "the reviewer's draft" or to
  "write up the review"; also when the human reviewer works through a finished review
  (explain an issue's evidence, re-run with changed inputs, record which issues they
  keep).
metadata:
  version: "0.5.0"
  based-on: "research_skills `review-digest` 0.9.8 (isitcredible/research_skills@5358c52)"
---

# Consistency review

Turns a `stats-review` run into what the second statistician reads and edits:

- **`ISSUES.md`**: the issue ledger (authored here, gated here);
- **`CONSISTENCY_REVIEW.md` / `.html` / `.org`**: rendered from the ledger by
  `scripts/render_review.py`, never written by hand; the Decision boxes are computed;
- **`work/annotated/<file>.REVIEW.qmd`**: optional, a copy of the source with
  `REVIEW` comments at the anchored lines (`scripts/annotate_source.py`);
- **`ERRATA.md`**: defects found in upstream artifacts (internal).

The output is a draft for a colleague. The human reviewer owns the final consistency
review and edits the rendered form freely.

Two rules shape everything. **Extraction, not re-adjudication**: whether each
statement holds, what survives, what was checked and what was not come from
`SYNTHESIS.md` as it stands. A finding that looks wrong is an `ERRATA.md` item for the
verdict stage, never an in-place fix. **The subject is the product, never the
review's process**: no sentence reports what the review suspected, ran or discarded;
review artifacts, row IDs, stage names and the suite's own terms never appear in
rendered prose (provenance lives in `sources:`; an unsupported statement "is not
supported as worded", never "reaches beyond its support").

**Severity is assigned here** (Major or Minor) as the form needs it: a default
from the statement rows each issue carries, from which the compiler may depart with a
stated reason. **Where the fix lies** (text, R code, both, or a clarification) comes
from each finding's `where:` line in the synthesis.

## Steps

Commands run from the job root (the folder holding `SYNTHESIS.md`); `scripts/` is this
skill's directory.

0. **Check the inputs are current.** `SYNTHESIS.md` exists and its Status is not
   `BLOCKED`. At depth `full`, the audit's `HANDOFF.md` and `HANDOFF.manifest.json`
   exist. An `INTERIM` synthesis compiles and renders as a preview, never final.
1. **Compile `ISSUES.md`** in the format below, from `SYNTHESIS.md` (bottom line,
   statement ledger, cross-cutting findings, findings with `where:` and `fix:`,
   answers, limits) and the assignment. Numbers and quotations enter only from the
   synthesis and the stage reports, never paraphrased fresh from the product.
   - **One issue per problem a colleague would fix in one go.** A cross-cutting
     finding usually becomes one issue; several findings about the same table may
     become one issue. Every finding still maps somewhere (step 3).
   - **Each issue body** says what is wrong and where (printed location, and
     `file:line` for code: the Quarto source or a script the product runs), the
     evidence with its numbers, why it matters for the product's statements, and ends
     with the fix, opened by `Fix:` (from the `fix:` line of each finding it carries).
     Three to eight sentences; no hedging beyond what the evidence carries. Quotation
     marks hold only words of the product or its documents; a wording the review
     proposes stands without them. An issue against a second document the assignment
     asks about names that document in its title.
   - **Proportion.** The general comments, issues and answers stay within the form's
     length: at most about 1,000 words for a product of at most 10 rendered pages,
     3,000 for a longer one, counted over the review's own text (the general comments,
     each issue's title and body, each answer; not the field lines or the questions).
     The coverage gate prints the count and fails above 1.25 times the limit. The
     numbers a colleague needs to act go in the issue; the rest stays in `SYNTHESIS.md`.
   - **Assignment**: the product's name, the questions verbatim, and the documents the
     product depends on, each named as a document (kind, version, whether it was
     provided), never as a path in the job.
   - **Severity**: the default below, or a departure with `severity-reason:`.
     **change**: from the mapped findings' `where:` (`text`, `code`, `text and code`;
     `none` only for a pure question; a finding whose `where:` is `unresolved` gives
     `text and code`, since either may have to change). **clarification: yes** when a
     mapped finding's `where:` is `unresolved` or the fix needs the author's decision.
   - **General comments**: at most four sentences, about 100 words for a short product
     and 150 for a long one (the coverage gate fails above 1.25 times that), in this
     order, each only where there is something of its kind:
     1. **The bottom line**: whether the product's main result stands, with its
        number. Where it does not stand, the number the review's recomputation puts in
        its place and the one condition that number turns on most, said of the product
        and never of the review ("the stated design needs 310, not the planned 270, at
        the standard deviation the code uses"); where it stands, how that was confirmed
        ("the sample size of 270 is reproduced by an independent calculation"); where
        it cannot be judged, what is missing. The sentence answers the assignment's
        first question where that asks for this judgement and is no softer than the
        synthesis's bottom line.
     2. **What a check contradicts in it**: the errors (a number that does not
        recompute, text and code that disagree; ground `error` in the synthesis) that
        change the main result's number, the largest first, each named in a few words,
        and whether one alone changes it. A disagreement whose side is open is named
        as the disagreement ("the text states a two-sided test, the code runs a
        one-sided one").
     3. **What it rests on without support**: the unsupported value or assumption the
        main result moves with most (ground `reach`), and whether the judgement of the
        first sentence survives it ("the planned 270 are enough only below a standard
        deviation of 12, against the 15 assumed"). Where the assignment asks whether a
        second document rests on the product and a statement of it does not, that
        statement, named as that document's ("the summary's 'confirmed' is not
        supported as worded").
     4. **What is open, and the rest**: where the main result waits on a decision
        only the author can make (which of two disagreeing statements is meant), that
        question; otherwise, in a clause with the product as its subject, what was
        confirmed about the main result ("the code returns the printed sample size").
        Then the issues not named above, as one count that matches the list below, and
        whether any of them changes the main result's number ("two further issues
        leave it as it is"); none of them is named.

     A number stands here only where the reader needs it to act (the gate warns above
     ten), named for what it is ("a standard deviation of 12", never "below 12"); the
     others stay in the issues.
   - **Answers**: one block per assignment question, from the synthesis's answers,
     in the reviewer's voice, direct ("Yes, …", "No, …", "It depends on …, which the
     product does not state"). Keep each answer's `status:` line.
   - **Not checked**: the synthesis's limits, as facts about the review's reach
     ("Patient data were not shared, so the printed results tables were checked for
     internal consistency only."), never as faults of the product.
   - **Anchors** (optional): `anchor: 01_product/<file>.qmd:<line>` where a REVIEW
     comment in the source would help the author find the spot; several anchors are
     separated by semicolons.
2. **Fact gate.** `python3 scripts/check_facts.py ISSUES.md`: every quoted span must
   be found in a primary source (the product, governing documents, extracts, cited
   works; never the review's own prose) and every number in the job's corpus. A quote
   with an elision gets a line in `ISSUES.facts.md` confirming no qualifier was dropped.
   The judgment pass then confirms per hit that each number is the same quantity (N
   evaluable against N randomised, % against percentage points, months against days),
   and records `gate: <context> — <date> — sha256:<first 12 of ISSUES.md>` in
   `ISSUES.facts.md` (`<context>` as in the verify pass: who made the pass,
   `in-context` for the agent that compiled the ledger). A later pass that edits the
   ledger runs the sweep again, judges the lines it changed, adds a line saying so and
   moves the hash; the context word stays that of the pass that judged the whole
   ledger. The sweep lists each number's
   hits with primary sources first, then the review's logs and ledgers, then the
   review's own text, and says where a number stands only in that text: the pass then
   names the source or log line that carries it. A line of an extract is numbered as
   the sweep and `grep -n` number it: the form feed at a page break ends no line.
   Re-run until it exits 0.
3. **Coverage gate.** Write `ISSUES.coverage.md`: one line per declared finding of the
   synthesis, its ID in backticks: `` `F3` → issue 2 ("title words") ``,
   `` `G1` → issues 1, 3 ``, `` `ST04` → issue 2 ``, `` `F7` → not checked ``,
   `` `F8` → general comments ``, `` `F9` — excluded: <reason> ``. Declared findings
   are every statement row that does not hold, every cross-cutting finding and every
   finding; a primary or supporting row that does not hold always maps to an issue.
   Run `python3 scripts/check_issue_coverage.py ISSUES.md` until it passes; it also
   computes each issue's default severity and lists departures. Record the `gate:`
   line in `ISSUES.coverage.md`, in the fact gate's form.
4. **Register gate.** `python3 scripts/check_style.py ISSUES.md` runs the nested
   `ai-sweep` engine (machine register, exposed working) and the failures-only rule for
   the issue list: an issue reports what is wrong, never what checked out. Without a
   passage scanner (`PASSAGE_SCANNER` unset) the register layer is a manual pass over
   the whole ledger, recorded in `ISSUES.keeps.md` as
   `gate: manual pass — <date> — sha256:<first 12>`; with that record on the current
   revision and no tell left, the script exits 0. In the same pass, read for the
   colleague register: no motive or blame ("the author ignored"), no sarcasm, no
   absolute language the evidence does not carry ("clearly wrong"), and every issue
   has a concrete fix. Rewrites change wording only, never a finding, a number or a
   severity.
5. **Render a preview.** `python3 scripts/render_review.py ISSUES.md --org` writes the
   form, each file marked as a preview, and lists on `RENDER` lines what would print
   wrongly: an internal field left in a body, markup that does not render, a title or a
   question that the form's bold or italic type garbles, an asterisk between letters or
   digits (`arm*visit`; set such a term in a code span, or write a literal asterisk as
   `\*`), a folder of the job named in the form's text (`lit/`, `work/logs/`: name the
   document, or say in words what is missing). A `NOTE` line names a source in the
   working copy `work/pkg/`, which is not committed and so not linked: copy the file to
   `work/results/` and name that path. Fix those in the ledger; a changed ledger is a
   new revision, and the gates recorded on the old one are run again.
6. **Annotate** (when issues carry anchors): `python3 scripts/annotate_source.py
   ISSUES.md` writes `work/annotated/<file>.REVIEW.qmd`; the delivered source is never
   edited.
7. **Verify the preview**, in a fresh context where the harness allows: open
   `CONSISTENCY_REVIEW.html` and check that the Decision boxes follow from the issues
   (a Minor or Major issue ticks the changes of its severity in the text, in the R
   programming or in both, by its `change:`; `clarification: yes`, or a question that
   cannot be answered from the materials, ticks the clarifications; minor and major
   may both be ticked), that every issue has a fix and a location a reader finds
   without the product's numbering (a heading, a table or a figure by name), that each
   fix says what the `fix:` lines of its findings say, no narrower and no wider, that
   the first sentence of the general comments is the synthesis's bottom line (the
   opening of "What the product establishes and what it does not"), no softer, that
   they name no finding the main result does not turn on, a statement of a second
   document the assignment asks about apart, and their count matches the issues
   listed (the coverage gate's `COUNT` line says how many they must name), that every
   question is answered as asked, and that outside "What this review could not check"
   no rendered sentence's subject is the review's own activity.
   Paths appear in the evidence appendix and, as `file:line` (never a file without its
   line), in locations and where an issue places a code line, and nowhere else. Save
   the record as `work/digest/verify-pass.md`: per check, what was read and what was
   found, ending with `gate: <fresh-context | operator | in-context> — <date> —
   sha256:<first 12 of ISSUES.md>`. A different bottom line is an `ERRATA.md` item for
   the verdict stage, never a reorder. Every edit a gate or this pass requires is made
   in the ledger, and the gates and the preview run again on the new revision; no fix
   is left undone to keep a gate line valid.
8. **Finalise.** `python3 scripts/render_review.py ISSUES.md --org --finalize` writes
   the final form. It refuses unless the ledger's status is `COMPLETE`, the fact and
   coverage gates and the verify pass were recorded on this exact ledger revision,
   the coverage gate passes, nothing would print wrongly, no item of `ERRATA.md` is
   open and finding-bearing and (at depth `full`) the handoff manifest's inputs are
   unchanged. The pass that verified may run it: it changes nothing in the ledger.
9. **Hand off.** The render writes `REVIEWER.md` (where the reviewer starts),
   `DISPOSITIONS.md` (one line per issue for the reviewer's decision; it follows the
   ledger at each render until the reviewer writes in it, and is never overwritten
   after), and ends the form with "Evidence behind each issue": per issue, links
   to the files in its `sources:` that exist in the job and are committed with it, never
   a copy of the product, its documents, literature or data. Tell the operator where
   the job folder is; in the product's repository it is committed there (`stats-review`,
   Before the run).

## Working with the reviewer

When the human reviewer works through a finished review in its job folder:

- **The run's rules still bind.** Run the clearance scan before opening anything; the
  data mode and its disclosure rules hold as they did for the run.
- **Answer from the evidence.** Each answer cites the job's files it rests on (report,
  ledger, script and log, printed page). A question the evidence does not settle is
  said to be open, not answered from memory.
- **Re-run in a copy.** A variant the reviewer asks for (another correlation, a
  two-sided test) runs from a copy under `work/followup/<yyyy-mm-dd>_<topic>/`, with its
  script and log; the run's own files stay as they are.
- **The form is the reviewer's.** Change `ISSUES.md`, the form or `SYNTHESIS.md` only
  when the reviewer asks; then re-run the gates and re-render. Record a decision in
  `DISPOSITIONS.md` only as the reviewer states it, and run
  `scripts/check_dispositions.py DISPOSITIONS.md` when they are done.
- **Keep a short log** in `work/followup/LOG.md`: each question, the evidence of its
  answer, and any change made.

## Severity

The default for each issue is the most severe over the statement rows it carries
(mapped directly, or through the `bears on:` line of a mapped finding):

| Row's `holds` | `primary` | `supporting` | `peripheral` |
|---|---|---|---|
| `not established` | Major | Major | Minor |
| `narrower` | Major | Minor | Minor |

An issue that carries no row that fails defaults to Minor. "Major" in the form
means a change that needs a second review; depart from the default with a
`severity-reason:` naming the fact that justifies it ("the slip is in one caption;
the code and four other mentions use the right value", "the missing source exists and
is cited elsewhere in the protocol"). `check_issue_coverage.py` lists every departure.

## ISSUES.md format

```markdown
---
product: <title> (<internal ID>, <revision>)
statistical-product: <file name from the assignment>
status: COMPLETE | INTERIM | BLOCKED        # from SYNTHESIS.md's Status
verification: <copied from the SYNTHESIS header line>      # internal
depth: quick | standard | full
data-mode: none | synthetic | shared
date: <yyyy-mm-dd>
---

## Assignment

- Name of the statistical product: <…>
- Important issues for reviewer:
  1. <question, verbatim>
- Other documents this document depends on:
  - <…>

## General comments

<the bottom line first; at most four sentences>

## Issues

### 1. <title: the problem, stated as a fact>
severity: Major | Minor
severity-reason: <only when departing from the default>
change: text | code | text and code | none
clarification: yes | no
category: Design and estimand | Sample size | Analysis specification | Numerical consistency | Code and reproducibility | Interpretation | Reporting
evidence: established | strong | plausible | unresolved     # internal
location: <printed location; file.qmd:line for code>
anchor: <01_product/file.qmd:line; optional, internal>
sources: <;-separated paths from the job root, internal>

<body, ending with the fix>

## Answers to the assignment

### Q1. <question, verbatim>

<answer>

status: answered | partly answered | cannot be answered from the materials

## Not checked

- <limit of the review>
```

`location:` renders; `severity-reason:`, `evidence:`, `anchor:` and `sources:` never do.
`evidence:` grades the support behind the issue: `established` (read in print,
recomputed or reproduced), `strong` (several independent checks agree), `plausible`
(inferred from what was checked, not tested directly), `unresolved` (could not be
tested). Issues are numbered in reading order: the issue carrying the finding that
leads the bottom line first, then issues a later one rests on before that one, then
the product's own order. The renderer splits them into Major and Minor and numbers
each list from 1, so a body that refers to another issue names its title, never a
ledger number.

## Errata

`ERRATA.md` beside `ISSUES.md`, cumulative, items never deleted, each a `### E<n>.`
block with `status: open | closed` and `finding-bearing: yes | no`. A mechanical slip
in an upstream artifact that touches no finding is patched with a dated `CHANGELOG.md`
line. Anything that could change a statement's `holds` or `ground`, an answer, or the
bottom line is `finding-bearing: yes`, routed to the verdict stage (through
`stats-review-audit` at depth `full`), and blocks `--finalize` until closed. The
renderer reads the two field lines: an item that is open and not marked
`finding-bearing: no` blocks, and so does one whose `status:` it cannot read.
