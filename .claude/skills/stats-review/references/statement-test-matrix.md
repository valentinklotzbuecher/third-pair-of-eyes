# Statement-test matrix

One row for every material proposition in the supportable version of each primary
statement, as a table in `review/statements-REPORT.md`. Adapted from the upstream
claim-test matrix.

| Field | Meaning |
|---|---|
| row_id | the statement-ledger row the proposition belongs to |
| proposition | one falsifiable statement |
| role | calculation input, calculation, specification, result, interpretation, design validity, framing |
| evidence | the exact script and log, recomputation, specification-map row, or printed location |
| source | the cited work and page, for planning values and external claims |
| independence | independent, partly independent, dependent, unknown: for a source, `literature-protocol.md`; for a check the review ran, independent where its inputs and method come from the print and the sources, dependent where it re-runs the product's code or reuses the product's inputs |
| result | supports, contradicts, qualifies, not addressed, blocked, unverified-here |
| effect on statement | the clause retained, narrowed, replaced or removed |
| status / defence | the ledger status (settled, INTERIM, untested, unverifiable, unverified-here); the strongest defence and whether it was tested |

## Chains

The links of a calculation or a result are mapped once, in
`analysis/statements/chain-map.md` (`chain-map.md`). The matrix takes its propositions
from those links and cites the joints (`J1`, `J2`, …) in its evidence column; it does
not rebuild the chain in a second table.

**A sample size statement** is split into at least:

1. each planning value → its source;
2. the effect → its clinical and empirical rationale;
3. the inputs → the calculation (method, test, sidedness, units);
4. the calculation → the evaluable N;
5. the evaluable N → the randomised N (dropout allowance, rounding);
6. the calculation's test → the planned primary analysis.

A recomputation that agrees fills only rows 3 and 4.

**A result statement** is split into the estimand, the analysis set, the estimate with
its interval, the handling of missing data and intercurrent events, and the
interpretation. "Significant" fills only the estimate row; "effective" needs every
row.

## Framing comparison

Extract the statement from each place it appears rather than paraphrasing the product
as one undifferentiated conclusion. A product can be careful in a table note and
expansive in its summary; that difference is part of the result.
