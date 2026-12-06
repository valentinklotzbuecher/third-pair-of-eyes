# Worked cases

Stylised composite cases that show the procedures at work. They are not records of any
real review, and their numbers are invented; verify every new case on its own
evidence, and do not look for these patterns in a product because they appear here.

## A footnote that disagrees with the text

*Case: a SAP defines the primary endpoint at day 28 with a visit window of ± 3 days in
the text; the footnote of a mock table says ± 7 days.* The consistency walk records
both locations; the derivation code delivered with the SAP uses ± 3. The specification
row holds (text and code agree) and the footnote is a finding on a row that holds,
`where: text`. Had the code used ± 7 while the text said ± 3, the row would be `not
established`, ground `error`, until the author said which window is meant, and the
finding would be `where: unresolved`.

## Units in an event-driven sample size

*Case: time to first exacerbation over 48 weeks. The cited trial reports event-free
proportions at 48 weeks; the design function is called with those proportions while
its event time is left at the default of 12 and accrual and follow-up are entered in
weeks.* The function reads the 48-week proportions as proportions at week 12, so the
hazards it derives are four times too large and the event count and N it returns
belong to a different trial. The independent recomputation (exponential hazards from
the 48-week proportions, Schoenfeld's formula for events, the event probability over
the accrual and follow-up pattern) gives another N; the difference traces to the
time unit, not to the method. Lesson: time units and horizons are inputs of the
recomputation, written into the design question, not details checked afterwards.

## Inflating for dropout

*Case: 128 evaluable participants, 15% expected dropout, target "128 × 1.15 = 148".*
128 / 0.85 = 150.6, so 151 is the minimum at the stated dropout rate; 148 randomised
yields about 126 evaluable. The randomised-N statement is `narrower`, ground `error`
(the arithmetic contradicts it; it holds for a dropout rate up to about 13.5%), and the
finding is `where: text and code` when the code multiplies too.

## A calculation for one test, an analysis with another

*Case A: the sample size is for a two-sample t-test on the 6-month value; the SAP plans
an ANCOVA adjusting for the baseline value.* With a positive correlation between
baseline and follow-up, the ANCOVA needs fewer participants, so the calculation is
conservative; the statement holds when the product says so, and a missing sentence is
a text finding at most. *Case B: the calculation assumes the ANCOVA gain (correlation
0.6), but the SAP's primary analysis is a rank test on change scores.* The power the
calculation promises is not delivered by the planned analysis: a finding against the
sample-size statement, quantified by simulating the planned analysis.

## A filter that drops missing values

*Case: a report's analysis set is "all randomised participants with a baseline
measurement". The code filters `baseline_value > 0`.* On the synthetic `edge` dataset,
two participants with a missing baseline and one with a baseline of exactly 0 are
planted; the expected analysis set excludes the two missing ones only. The code
excludes all three (`filter()` drops the `NA` rows and the zero). The printed N cannot
be checked without data, but the code does not implement the printed definition: a
finding, `where: code`, established without patient data.

## A recomputation that agrees for the wrong reason

*Case: the review recomputes an SSE's N with a closed form and gets the printed N to
the participant, taking the standard deviation from the product's code (12 mmHg).*
The cited trial reports 15 mmHg for the same outcome in a comparable population. The
challenge stage rules the agreement a check of arithmetic only: the planning value is
`TRANSPORTED` or `UNANCHORED` depending on what the source contains, and the
recomputation with the source's value is the one that bears on the statement.

## A noisy grid and a smoothed curve

*Case: a cluster-randomised trial's number of clusters is chosen as the first grid
point whose simulated power reaches 90%, at 1,000 replicates per point, and the power
figure is drawn with `cummax()` so that it never decreases.* A power curve fitted to
the raw grid output crosses 90% one cluster per arm later than the product's choice,
with a Monte Carlo interval that excludes the chosen number. The finding is that the
chosen number is optimistic by about one cluster per arm; the smoothed figure is a
second finding where the text reads values off it.

## A planning value from another population

*Case: a 30-day readmission rate taken from a national registry is applied to a single
tertiary centre whose case mix differs.* The value is `TRANSPORTED`. The sensitivity of
N to it decides what it costs: if a plausible local rate moves N by a few
participants, the row holds with a note; if it moves N beyond recruitment, the
sample-size statement is `narrower`, ground `reach` (nothing contradicts it; it holds
for the registry's rate only).

## A worst case that moves three values at once

*Case A: an SSE plans 108 participants per arm, 99 evaluable after 8% dropout, for a
difference of 9 points analysed with adjustment for baseline (standard deviation 24,
correlation with baseline 0.6), and states "at least 80% power". The cited studies
report standard deviations of 22 to 27, correlations of 0.45 to 0.7 and dropout of 7%
to 17%. The review's first draft reads: "under realistic assumptions the power
collapses to 70%".* The 70% is one scenario with all three values at the unfavourable
end of their ranges: a stack. One at a time, a standard deviation of 27 gives 83%, a
correlation of 0.45 gives 84% and a dropout of 17% gives 87%; the planning values give
91%. The manifest carries the product's calculation as `baseline`, the three as
`single_change` and the joint scenario as `stacked`, naming the three in
`stacked_from`. The statement holds: every value the sources support leaves at least
80%. The finding is joint sensitivity, written with all the numbers: 91% at the
planning values, 83% to 87% with any one value at its unfavourable end, about 70% with
all three there. A standard deviation of 31, which no cited source reports, would be a
stress test and shows nothing against the statement.

*Case B: a report estimates a difference of 4.5 points (95% interval 1.1 to 7.9). The
review re-fits the model in the per-protocol set, 74% of the participants: 3.8 points
(−0.1 to 7.8). First draft: "the effect does not survive the per-protocol analysis".*
The manifest carries the re-fit as a `single_change`: an analysis set is one choice
changed, not a subgroup, so no interaction test is owed. The estimate keeps about 85%
of its size and the interval is wider by about a sixth, as the smaller set alone would
make it; it includes the primary estimate. The two analyses are not distinguishable,
and the finding says that, with both estimates and intervals. Had the same restriction
been run on the four secondary endpoints as well, the finding would give the count: in
how many of the five the conclusion changed, and which did not move.

## Links that each check out and do not connect

*Case: a report. The SAP's primary estimand is the difference in mean change at week
24 in all randomised participants, whatever treatment they received. The code fits
the model to participants with a week-24 value; the primary table reproduces from the
code; the text quotes the table correctly; the conclusion says the treatment "improves
function in patients with" the condition.* Every link passes its own check: the model
is the specified one, the table is what the code makes, the text matches the table.
The chain map sets the links side by side. The joint between the estimand's
population and the analysis set is `tested` (the specification-map row that compares
the SAP's definition with the filter in the code) and `diverges`; the joint between
the estimate and the conclusion's population is `descriptive`. The joined-up
assessment: the numbers are consistent from the code to the conclusion, and the chain
does not connect at the population, since the estimate describes participants with a
week-24 value while the estimand and the conclusion speak of all randomised
participants. What the estimate would be for all randomised participants is not known
from the product, and the assessment does not guess it. The result row is `narrower`,
ground `error` (the code does not implement the printed analysis set); the conclusion
row is `narrower`, ground `reach`.

## "No difference" with a wide interval

*Case: a report concludes that sleep duration at week 26 "did not differ" between two
dosing times: difference 7 minutes, 95% interval −10.5 to 24.5, p = 0.43. The SAP
names 25 minutes as the clinically relevant difference; no document states an
equivalence margin; the report adds that the trial was planned with 80% power to
detect 25 minutes.* The thresholds go on the row first: no margin exists, and the
smallest difference that matters is 25 minutes. The 90% interval is −7.7 to 21.7, so
differences above 21.7 minutes are excluded and a difference of 21 minutes, close to
the clinically relevant one, is not. The statement is `narrower`, ground `reach`: the
kernel is the outer bound, and the planned power decides nothing. Had the interval
reached 25 minutes, the row would be `not established`. It would hold only with a
margin below 25 minutes, fixed before the results, that contains the whole interval.
