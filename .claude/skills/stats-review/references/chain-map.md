# The chain map

A review can check every link of a product's argument on its own and still miss that
two links are about different things: a planning value measured at another time point
than the endpoint, a sample size for a test the analysis will not use, a conclusion
about a population the analysis set does not hold. The chain map sets the product's
links side by side, checks each joint between adjacent links, and states once where
the chain connects end to end and where it does not. It is written before the
statement ledger, so that every ledger row inherits what the joints show.

Hold both directions to the same bar. A chain that connects end to end is a valid
result, recorded as such. A difference in wording that the documents reconcile, or one
that changes no statement, is not a divergence.

Adapted from the upstream chain-map protocol.

## Who writes it, and from what

For a long product at depths `standard` and `full` a bounded agent *(analysis)* writes
the map in its own context before the statements agent starts; otherwise the agent that
runs the statements stage writes it first. It is written at every depth. Read in one
turn, never from memory:

- the product's summary, objectives, methods and conclusions, quoted from the rendered
  product with printed locations (`review/extracts/`);
- `review/document-REPORT.md`, `review/code-and-data-REPORT.md` and every fired module
  report;
- `analysis/document/consistency-matrix.csv`, `arithmetic-checks.csv` and, for reports
  and manuscripts, `sap-adherence.csv`;
- `analysis/code-and-data/spec-map.csv`, `assumption-ledger.csv` (where it exists),
  `results.csv` and `construction-ledger.md`: the rows needed, not the whole files.

`Status: NOT_APPLICABLE — <reason>` as the file's only line when the product has one
link and no joint: a randomisation list, a listing, a table shell with no statement
resting on another.

## Links, by product

State each link in the product's own words with its printed location, from the
question to the number or conclusion the product delivers.

- **Sample size** (an SSE, the sample size section of a protocol): the question → the
  primary endpoint (definition, time point, scale) → the effect measure and the target
  effect with its rationale → each planning value and its source → the calculation and
  the test it assumes → the planned primary analysis → the evaluable N → the randomised
  N (dropout allowance, rounding) and, where stated, recruitment.
- **Analysis plan** (a SAP, the analysis sections of a protocol): the objective → the
  estimand (population, treatment, variable, intercurrent events, summary measure) →
  the analysis set → the estimator or model → the handling of intercurrent events and
  missing data → the sensitivity analyses → multiplicity → the conclusion the plan
  allows.
- **Results** (a report, a manuscript): the SAP's specification → the code → the
  tables and figures → the text → the summary or abstract → the conclusion.

A product with several primary calculations or result families has one chain for each;
links they share are written once.

## Joints

A joint is the place where one link hands over to the next. For each, write what must
match and what each side says, with numbers and locations:

- **the endpoint**: definition, time point, scale, direction, unit;
- **the population**: the source's population against the trial's; the analysis set
  against the estimand's population; who counts as evaluable;
- **the effect measure**: a difference against a ratio, a change score against a final
  value, a hazard ratio against a difference in proportions at a time point;
- **the test or model**: the test the calculation assumes against the planned primary
  analysis; the model in the SAP against the model in the code;
- **the estimand**: the strategy for intercurrent events in the objective, the
  analysis, the missing-data handling and the dropout allowance;
- **the error rates**: the alpha in the calculation against the alpha left after the
  multiplicity rule and the interim looks; one-sided against two-sided;
- **the counts**: events against participants, clusters against individuals, evaluable
  against randomised, each table's N against the flow;
- **the wording**: the conclusion against the estimate it rests on (for whom, at what
  time, against what comparator), and the summary against the body's qualifiers.

**Basis.** A joint is `tested` only when a check with a saved artifact compared its two
sides: a recomputation of the later link under the earlier link's specification (the
power of the planned analysis at the calculated N; the N at the source's value), a
ledger row that compares them (a specification-map, consistency-matrix or
SAP-adherence row, an assumption-ledger row whose source was opened), or the cited
source opened and quoted (`source-protocol.md`). Everything else is `descriptive`: read
from the text, its effect on the statement not computed. A check the map needs and no
stage ran is run now, analytic first, saved under `work/scripts/` and `work/logs/` and
logged in `analysis/code-and-data/battery-manifest.csv` with family `chain-alignment`
and in `results.csv`; it is a calculation the review built (`construction-validity.md`).

**Verdict.** `connects`: the two sides are about the same thing, or differ in a way the
product states and accounts for. `diverges`: they differ, the product does not say so,
and a statement rests on the joint. `untested`: neither a check nor the documents
settle it (a source not obtained, code not delivered); its basis is `descriptive`.

A `diverges` on a `descriptive` basis narrows at most: it is written as what the
documents do not connect and what would connect them, never as a break whose size is
known. A difference between two analyses that their intervals do not separate is not a
divergence (`statement-grading-cases.md`, a statement of no difference).

## The joined-up assessment

One paragraph. Where the chain connects end to end, say so, with the numbers that show
it. Where it does not, name each diverging joint, what differs, its basis (`tested` or
`descriptive`) and the statements that rest on it. Assert the gap, never the
alternative: what the true value is, which analysis is right or what the author meant
is not the review's to state where no document says it. A scenario the review computed
(the N at another planning value, the power of another analysis) is labelled as the
review's scenario and never stands in for the product's number.

## The file: `analysis/statements/chain-map.md`

At most about 400 words for a short product, 1,000 for a long one, the rows of the
Joints table not counted. The statements gate reads these headings and the table's
columns:

```markdown
# Chain map — [product title]

## Status
`COMPLETE` or `INTERIM` (name what is open).

## Chain
1. [link, in the product's words] ([location])
2. …

## Joints
| Joint | Links | What must match | Found | Basis | Verdict | Statements | Evidence |
|---|---|---|---|---|---|---|---|
| J1 | 4 → 5 | [the standard deviation's time point] | [source: week 8; endpoint: week 26] | tested | diverges | ST02, ST05 | analysis/code-and-data/assumption-ledger.csv (A2) |

## Joined-up assessment
[One paragraph.]
```

`Basis` reads `tested` or `descriptive`; `Verdict` reads `connects`, `diverges` or
`untested`. `Statements` names the ledger rows that rest on the joint (filled in once
the ledger exists; a joint that diverges names at least one). `Evidence` gives a path
in the job tree for every `tested` joint.
