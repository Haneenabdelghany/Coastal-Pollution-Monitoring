# R1 completion audit

This is a technical readiness assessment, not an instructor's grade or an
attestation of personal contribution.

## Authority and initial inspection

Authority: `Swarm_Intelligence_Final_Project_Team_Assignments.xlsx`, worksheet
`Final Project`, especially B25--B34 (model and optimizer), B37 (visual
evidence), B41/B45 (R1 and individual discussion), and C71 (team and seed).
The workbook was inspected directly; its generator was executed independently
during verification. The full notebook, every existing CSV and image, and both
R1 documents were inspected before edits.

Initially complete: assigned data and seed, three objective definitions,
constraints, local Pareto support, official MOPSO update, seed-0 results,
XOF direct/outage/relocation calculations, six valid figures and final exports.
Initial gaps: the required 2-D objective slice was absent; only one optimizer
seed had been reported; discussion prompts lacked model answers; symbol and
counterfactual traceability needed strengthening. No defect was found in the
existing objective, constraint, archive, optimizer or XOF implementation.

## Changes

- Added a feasible two-coordinate objective slice while holding five stations
  fixed. This is required by B37 and remains post-optimization.
- Added independent archived-objective, proposal-count, archive-behavior and
  slope-denominator checks without changing any existing function or class.
- Added a separate MOPSO-only seeds 1--4 study, retaining seed 0 and separate
  3,000-evaluation ledgers and archives.
- Added a symbol glossary, the bilinear interpolation identity, explicit outage
  normalization and interpretation limitations.
- Added concise model discussion answers; the personal contribution statement
  remains for the student to write and verify.
- Updated README, results report, validation CSV and exact figure/CSV checks.

No original model, constraint, archive, MOPSO or XOF function/class definition
was changed. No alternative optimizer, cross-algorithm benchmark or additional
notebook/module was introduced.

## Verified original evidence

The original seed-0 result remains **56 feasible archive points** and **1,063
feasible proposals** from exactly **3,000 evaluations**. Velocity limit remains
0.2, population 30, and instance seed 2611.

| Layout | f1 | f2 | f3 |
|---|---:|---:|---:|
| Minimum unmet | 0.404830 | 0.198483 | 0.247916 |
| Minimum exposure | 0.710410 | 0.115306 | 0.233342 |

All existing dataset and result artifacts, including their original recorded
timing values, were retained byte-for-byte. The six existing PNGs were also
retained byte-for-byte and reproduced pixel-for-pixel in the clean-kernel run.
The validation CSV and results report were intentionally regenerated to include
the added evidence. Verification timing can differ from retained baseline
timing; these measurement contexts are stated explicitly.

## Separate reproducibility evidence

| Optimizer seed | Budget | Feasible proposals | Archive size |
|---|---:|---:|---:|
| 0, original demonstration | 3,000 | 1,063 | 56 |
| 1 | 3,000 | 1,199 | 68 |
| 2 | 3,000 | 1,107 | 67 |
| 3 | 3,000 | 1,265 | 62 |
| 4 | 3,000 | 1,121 | 58 |

Median feasible count is 1,121 (IQR 92); median archive size is 62 (IQR 9).
Median run-wise minimum f1 is 0.430336 (IQR 0.042751). Per-objective archive
ranges, sample standard deviations and execution-specific runtimes are in
`r1_reproducibility_runs.csv` and `r1_reproducibility_summary.csv`. Complete
per-seed archived coordinates and objective vectors are retained separately;
they are not pooled into a new front.

## Validation

The full notebook executed in order from a clean kernel: **18 code cells**,
**14 recorded passed check groups**, **seven readable figures**, and **15
non-empty CSVs**. The independent workbook generator matched the data exactly.
Archived objectives were independently reconstructed. An instrumented
verification run observed exactly **100 objective calls of 30 candidates**,
reproduced the original archive and velocity, and did not mutate the original
run.

XOF retains **12 outage scenarios** and **588 relocation proposals**, of which
537 are feasible and 51 are excluded. All 48 reported slopes reconstruct from
their feasible central stencils; 24 unavailable slopes retain explicit reasons.
State/data/randomness checks passed, and XOF added no application evaluations.

Final figures: the original six plus `r1_objective_slice.png`. The seventh is
the newly generated assignment-required slice, not the obsolete earlier
landscape file. All figures are checked by exact filename, nonzero size and
image decoding.

## Readiness assessment

Each category is scored out of 10; the unweighted mean is **9.1/10**.

| Category | Score | Evidence and qualification |
|---|---:|---|
| Assignment compliance | 9.5 | Exact R1 model/parameters and required slice; this is not the full-team submission |
| Mathematical correctness | 9.5 | Independent equations, interpolation, attribution and outage identities; local slopes remain sampled |
| Algorithmic correctness | 9.5 | Exact update/budget, feasibility-first memory, archive tests and deterministic instrumented verification |
| Experimental evidence | 8.5 | Five specified seeds with separate budgets; one instance and descriptive statistics only |
| XOF contribution | 9.0 | Direct versus marginal separation, explicit outage policy and feasible local sensitivity; no novelty/causality claim |
| Reproducibility | 9.5 | Pinned environment, clean-kernel execution and original artifact equivalence; cross-platform bitwise equivalence untested |
| Documentation | 9.0 | Linked source, reports, assumptions and evidence; rendered submission pagination is not verified |
| Individual discussion readiness | 8.5 | Model answers and live modification are prepared; personal statement and actual oral performance remain unverified |

## Remaining limitations and manual actions

One normalized synthetic instance is not evidence of calibrated coastal
service or safety. Five seeds are insufficient for generalization or a
global-optimality claim. Outages are immediate availability counterfactuals,
not re-optimization or recovery of sunk costs. A small effect does not prove
redundancy. Sampled branch checks do not prove smoothness between samples.

The student must supply a truthful contribution summary of at most 150 words,
rehearse the live demonstration, and confirm final course submission formatting
(including the five-page report limit after rendering). Other team
deliverables and the full team discussion requirement are outside this R1-only
package. No claim of an actual course grade is made.
