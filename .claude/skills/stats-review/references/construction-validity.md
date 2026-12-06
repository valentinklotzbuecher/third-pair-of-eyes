# Construction validity: checks on calculations the review built

The challenge stage's reference for calculations the review built itself
(`../challenge/SKILL.md`). A construction bug reproduces cleanly on every re-run; these
checks exist because re-execution cannot see it. Adapted from the upstream file, with
the econometric command traps replaced by the constructions a clinical review builds.

## Independent recomputations

A recomputation counts as independent only if its inputs come from the printed text
and the cited sources, not from the product's code.

- **Inputs.** List each input with its source location; compare with the product's
  inputs and say which differ.
- **Method.** The same test, sidedness, allocation, units and rounding as the product
  intends, or the difference stated with its expected direction (normal approximation
  versus exact; continuity correction; unadjusted versus adjusted analysis).
- **Units and horizons.** Rates, hazards and probabilities on the same time scale; an
  event probability at 12 months is not one at 304 days.
- **Agreement is a control, not validation.** A recomputation that agrees with the
  product to the last digit after taking its inputs from the product's code checks the
  arithmetic only.

## Synthetic data and known-truth tests

The question every check answers: **does the generated data exercise the code the way
real data would, and could the test have failed?**

- **Contract.** The generator produces every variable the code reads, with the types,
  levels, units, visit structure and missing-value codes the data contract states;
  rebuilding the contract from the generated data reproduces it.
- **Edge cases, written before the run.** Each edge case (a missing outcome, an
  out-of-window visit, a duplicated record, an absent factor level, a boundary value)
  has its expected effect on the analysis sets and derived variables written down
  before the code runs; the check compares against that expectation, not against
  whatever the code produced.
- **Known truth.** The planted effect is on the estimand the analysis targets (same
  scale, same analysis set, same handling of intercurrent events); its size is large
  enough, and the replicate count high enough, that a wrong estimator (wrong arm
  coding, a dropped covariate, a sign error) would visibly fail. A known-truth test
  that would pass with a broken estimator tests nothing.
- **Planted missingness** follows the mechanism the analysis claims to handle (MAR
  given observed covariates for a MAR method), and one departure from it shows the
  method is sensitive where it should be.

## Stochastic procedures: resampling, permutation, simulated assignment

- **Assignment units.** Permutations and resamples move units at the level that was
  randomised (participant, cluster, centre) and stay within strata.
- **Derived columns.** Every column derived from the assignment (treatment dummies,
  period indicators, cluster-level treatment) is re-derived from the permuted labels;
  regenerating from the observed labels must reproduce the shipped columns exactly.
- **Statistic and tail.** Name the statistic and the tail, and verify the code computes
  that tail.
- **Inspect draws.** Dump a few generated assignments or datasets and check them by eye
  against the design: arm sizes, strata, support.

## Product-attributed constructions

A calculation the review presents as "the product's specification" must be the
product's: resolve the attribution against the printed text and the code at
`file:line` before building on it. An analogue built because the exact object cannot be
built (data not shared) is labelled as the closest feasible analogue, never as the
product's analysis.

## Derived quantities

A ratio, share or bound computed from estimates carries the uncertainty of its inputs.
Two numbers that agree to several decimals across different samples, windows or
methods coincide until shown to be the same object.

## Variants the review runs: sensitivity discipline

A review that tries scenarios until one fails has done to the product what a product
does when it tries specifications until one is significant. The rules below bind every
variant the review builds of a calculation or an analysis (another planning value,
covariate set, analysis set, handling of missing data, test or subgroup), in both
directions. They never soften a verified error.

- **A correction or a test** (`variant_class` in the check manifest). `baseline`: the
  product's own calculation or analysis as the product specifies it, re-run or
  recomputed. `correction`: the repair of a verified defect (a formula, a unit, a coding
  error, a value its cited source does not give, code that does not implement the
  printed specification, inference below the level the design demands) that changes
  nothing else. `single_change`: one choice changed, an analysis set among them (per
  protocol, complete cases, an as-treated set). `stacked`: more than one choice changed
  at once. `subset`: a subgroup defined by a baseline characteristic (a sex, an age
  band, a centre, a stratum). `external`: a value or data the product does not cite.
  Where the printed specification and the delivered code differ, the code as delivered
  is the `baseline` (it made the printed numbers) and the calculation as the text
  specifies it is a `correction`. A change made on a correction is a `single_change`
  whose reference is the corrected calculation, named in `notes`, and no stack. Only a
  correction counts whatever its precision: the corrected number replaces the product's.
  Every other class is a test and must be able to count (`../SKILL.md`, the rule on
  checks that count): at least as defensible as the product's choice, and able to come
  out either way.
- **One change at a time.** A `stacked` variant cited for or against a statement names
  its parents in `stacked_from`, each making one of its changes alone (`single_change`,
  `subset`, `external` or `correction`), each run and reported beside it. A "worst case"
  that moves every planning value to its unfavourable end is a stack. Where each change
  alone leaves the statement intact and only the stack does not, the finding is joint
  sensitivity ("at least 80% power under each change alone, about 70% under all three
  together"), never a refutation on its own.
- **Inside the supported range.** A changed planning value comes from the range the
  sources support (the assumption ledger). A value from outside it, or for a planning
  value that has no source, is a stress test, named as one: it shows how far the
  number depends on the value, never that the number is wrong.
- **Less precise is not different.** Say how far the estimate moved and how far the
  precision fell, separately. A variant whose estimate keeps most of its size while
  its interval widens (as a rule: at least three quarters of the estimate, a standard
  error more than a quarter larger), or whose interval still covers the product's
  estimate, shows a loss of precision or is uninformative; a simulated number within
  Monte Carlo error of the printed one agrees with it
  (`../modules/simulation-diagnostics/SKILL.md`). On such a variant the words
  "collapses", "breaks", "fails", "disappears", "vanishes" and "refuted" are wrong:
  state the estimate, the interval and what they cannot separate.
- **The whole family.** Where one change is run across several scenarios, outcomes,
  time points or tables, the rows share a `perturbation_group`, and every finding that
  cites one of them gives the count: in how many of the group the conclusion changed,
  which rows did not change and which moved in the product's favour. One failing
  scenario cited without the others, or one rescuing scenario cited against the rest,
  is the same error.
- **Subsets.** A subgroup is read beside the test of the difference between it and
  the rest (the interaction; `methods/gelman_stern_2006_difference_test.md`), never as
  "driven by" or "absent in" from its own significance. Leaving out one centre or
  cluster at a time is an influence check and exempt. A subset of a subset bears on no
  statement unless the SAP specifies it. An analysis set is no subgroup: a re-fit in
  the per-protocol set is a `single_change`, read by how far the estimate and its
  precision moved.
- **Covariates the review adds** meet the product's own standard: measured before
  randomisation or exposure, and prespecified or justified
  (`methods/cinelli_forney_pearl_2024_bad_controls.md`). A covariate measured later is
  added only with the reason why it is not on the path from treatment to outcome.
- **What keeps its full weight**: a verified error, a correction, the source's own
  value in place of the product's, the planned analysis in place of the test the
  calculation assumed, a single well-founded change that removes a statement.
