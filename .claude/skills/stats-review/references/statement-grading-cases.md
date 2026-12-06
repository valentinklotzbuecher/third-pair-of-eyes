# Statement-grading cases

Five kinds of statement are graded by a rule of their own. Open this file whenever a
ledger row matches one; the statements stage, the challenge and the verdict grade the
row by the same rule. `holds` and `ground` are defined in `../statements/SKILL.md`.

## A stated conjecture

A sentence the product itself presents as conjecture ("may", "possibly", "one
explanation could be") and does not state or use elsewhere as a finding asserts only
that the proposition is plausible.

- `holds`, ground `none`, unless evidence contradicts it, the product's own results
  included. The kernel says that it is a conjecture the product does not test.
- Where the summary, the conclusion or a later calculation states or uses the same
  proposition as established, that stronger statement is the row, judged as stated.
- A hedge in wording only (a "may" on a result the product then builds on) is not a
  conjecture.

## A number conditional on stated planning values

A sample size, a power, a detectable effect or an expected precision says "under these
values, this number". Recompute it across the range the sources support for every
planning value it is sensitive to (the assumption ledger's `warrant` and
`effect_on_N`).

- `holds`, ground `none`, only when the condition travels with the number wherever the
  product states it (summary and conclusion included), every value the number is
  sensitive to has a range the sources support (`SOURCED`, `DERIVED`, or `CONTESTED`
  with the range reported), and the recomputation holds across that range.
- `narrower`, ground `reach`, when the recomputation holds at the stated values and in
  the centre of the supported range but fails at values the sources also support (a
  `CONTESTED` value's reported range; a `TRANSPORTED` value, whose range for this
  population is unknown), or when the summary states the number without its condition.
  The kernel names the range in which the number holds ("at least 80% power for a
  standard deviation up to 11 points; 66% at 13 points, which the cited registry also
  reports").
- `not established` when the recomputation fails at the product's own stated values
  (ground `error`), when the source cited for a value contradicts it (`error`), or
  when a value the number is sensitive to is `UNANCHORED` or `CONVENIENCE`, so that no
  range is supported (`reach`).

An input that barely moves the number decides nothing, whatever its grade. Neither does
a value whose cited source the review could not obtain (`unverified-here`): the row is
graded on the other values, its `status` is `unverified-here`, and the kernel names that
value and how far it moves the number. A hedge in wording only ("approximately", "at
least"), without the values, shields nothing. The supported range is taken one planning
value at a time: a scenario that moves several at once is reported as joint sensitivity,
and narrows the row only where the product claims the number for that scenario
(`construction-validity.md`, sensitivity discipline).

## An interpretation argued from context

A report or manuscript may argue an interpretation from the literature and the
clinical context instead of reading it from its own analysis: a mechanism, a reason
for a null result, an effect in a population, setting or period the study did not
include, a recommendation for practice.

- Framed as interpretation, consistent with the cited evidence and contradicted by
  none: `narrower`, ground `reach`, kernel "argued from the literature and context; the
  product's analysis does not show it". Never `holds` (the burden stays the product's),
  and never `not established` merely because the design could not show it.
- `not established` where evidence contradicts it, the product's own tables included
  (ground `error`), or where the product presents it as shown by its analysis
  ("demonstrates", "confirms") and no analysis in it could show it (`reach`).

One design limit behind several such sentences (no comparison group, a single centre,
one follow-up visit) is one cross-cutting finding, never a finding per sentence.

## A qualifier the summary drops

The body states a limit (a scope, an analysis set, a condition, an assumption, a
caveat) and the summary, abstract or conclusion states the same result or number
without it. A qualifier in the body does not rescue an unqualified summary.

- Judge the strongest statement as printed: normally `narrower`, ground `reach`, the
  kernel being the qualified statement; `not established` where the evidence
  contradicts even the qualified one.
- `not_established` gives the location of the qualifier in the body and says that the
  summary drops it.
- The verdict names it as a dropped qualifier, so that the reader sees a statement the
  product itself limits elsewhere and not an undisclosed failure.

A qualifier dropped between two versions of the product is a row of the drift table
(`../document/SKILL.md`); this case is about one version.

## A statement of no difference

A sentence saying that a difference, an effect, a risk or an interaction is absent,
negligible or acceptable ("no difference", "comparable", "similar", "equally
effective", "non-inferior", "well tolerated", "no safety signal", "consistent across
subgroups") is an equivalence statement. It holds only when the interval for the
difference lies inside a margin
(`methods/fitzgerald_2026_equivalence_testing.md`).

**Two thresholds, recorded on the row with their sources before the interval is
computed.**

- The margin: the first that exists of (1) a margin fixed before the results (the
  protocol, the SAP, the registry entry, an earlier version); (2) a margin from outside
  the product (a regulatory or guideline margin, or a minimal clinically important
  difference from a source opened for this outcome and population,
  `source-protocol.md`); (3) the product's own statement of what is negligible, only
  where (1) or (2) corroborates it. Uncorroborated, it can fail the statement and
  never pass it.
- The smallest difference that matters: the smallest one the product's own argument
  treats as real (the effect its sample size was planned to detect, the clinically
  relevant difference it names); where it gives none, the minimal clinically important
  difference the literature reports for the outcome. A standardised convention (a
  "small" effect of 0.2 standard deviations) only as a labelled last resort, and never
  as the margin.
- A margin at or above the smallest difference that matters is no margin.

**The interval** is the one that matches the test, by the design's own inference
(clustering, the planned model, an exact interval where the design calls for one). Two
one-sided tests at level α correspond to the (1 − 2α) interval: the 90% interval for
α = 0.05, the 95% interval where the governing documents fix a one-sided 2.5%, as
non-inferiority designs usually do. For a one-sided statement ("non-inferior", "no
increase") only the bound on that side counts.

**Grading.**

- `holds`, ground `none`: the interval lies inside the margin.
- `narrower`, ground `reach`: the interval excludes the smallest difference that
  matters but not the margin, or no valid margin exists.
- `not established`, ground `reach`: the interval reaches the smallest difference that
  matters, or is unbounded, or cannot be formed from what the product reports.
- The kernel is the interval's outer bound in the outcome's units ("differences above
  4.1 points are excluded"); for a one-sided statement, its bound on the stated side.

**Rules that go with it.**

- Power never decides. A non-significant test is not such an interval, with or
  without "adequate power" or a small minimum detectable effect.
- A significant but small estimate whose interval lies inside the margin holds as
  negligible, not zero; the kernel says so.
- A result called clinically relevant needs its 95% interval beyond the margin, not
  only its estimate; otherwise `narrower`, the kernel giving the direction and the
  sizes the interval allows.
- Each estimate the sentence rests on must pass. A statement about every outcome,
  every subgroup or every adverse event needs every interval inside the margin, with no
  multiplicity adjustment. "No heterogeneity" and "consistent across subgroups" are
  tested on the interaction, the difference between the groups
  (`methods/gelman_stern_2006_difference_test.md`), never on each subgroup's own
  significance.
- Few or no events bound a risk only as far as the sample goes: the kernel is the
  upper confidence bound of the rate or of the rate difference (no events among 75
  participants exclude, at the one-sided 95% level, rates above about 4%).
- "No significant difference" or "no evidence of a difference" in the summary,
  abstract or conclusion, with no size or precision beside it, is judged as a
  statement of no difference. Elsewhere it holds as stated when the test did not
  reject, with the outer bound on the row; a later use of it as an absence is a row of
  its own.
- A descriptive remark that randomised groups were similar at baseline is not graded
  by this rule (`../modules/rct-diagnostics/SKILL.md`, baseline tables); it becomes an
  equivalence statement where the analysis relies on it.
- **In a plan** (an SSE, a protocol, a SAP) a planned conclusion of equivalence,
  non-inferiority or no difference is a specification. It holds when the margin is
  stated with its justification and the planned analysis is the interval against that
  margin at the stated level. A plan to conclude no difference from a non-significant
  test of superiority is `not established`, ground `reach`.
