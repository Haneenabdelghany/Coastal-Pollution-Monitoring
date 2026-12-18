# Final notebook: what changed, why, and how to discuss it

## Which file should we use?

Use **[Coastal_Pollution_Monitoring_FINAL.ipynb](../Coastal_Pollution_Monitoring_FINAL.ipynb)**
for the final team discussion. It is the presentation edition of the verified
all-team workflow, with clear Markdown, all original scientific work, measured
results and explicitly separated extensions.

The integrated and standalone R3 notebooks remain as scientific source references.
The earlier all-team draft remains in local development history. The FINAL notebook is the new entry point; keep the supporting
repository files with it.

## Did we edit R1 or R2 code?

**No changes to their source notebooks or Python modules were needed.** All 45
existing scientific code cells from R1/R2 and the required R3 workflow are copied
with exact source equality. Their objective formulas, dataset, constraints,
MOPSO/MOGWO equations, personal-best rules, leaders, archive semantics, seeds and
budgets were not changed.

The boundary-penalty convention remains documented. The supplied contract checks
bounds separately, whereas the existing raw constraint checker also adds coordinate
deficits to V. They agree on our bounded candidates. Changing that API without the
original workbook would add risk and would require owner review; it is not needed
for the verified results.

We changed presentation and added separate postprocessing in a **new file**.
The small integration-code adjustments select the final output location and record
the optional analysis. No previous scientific implementation was silently repaired.

## What is inside the final notebook?

| Section | What to explain | Purpose |
|---|---|---|
| Team scope and setup | roles, data seed versus search seeds, isolated execution | reproducibility |
| 1. Data | 30 nodes, 24 hours, risk raster, depot, exclusion disks | model |
| 2. Objectives | worst-hour unmet demand, mean station risk, normalized depot effort | three separate minimization goals |
| 3. Constraints | map bounds, 0.08 separation, 0.09 exclusion distance, feasibility first | valid layouts |
| 4. MOPSO | velocity, personal memory, archive leader | R1 algorithm |
| 5. Shared archive | Pareto dominance, uniqueness, crowding, pruning, fallback | R2 shared infrastructure |
| 6. MOGWO | three leaders, averaged proposals, decreasing a | R2 algorithm |
| 7-8. Integration/native studies | numerical agreement and separate per-method seed variation | preserve the original evidence |
| 9. Extension A: XOF | direct station contributions, outages, local relocation and screened slopes | existing R1 additional explanation work |
| 10-11. Base-method recap/boundary | live station move, mathematical reference, safe output handling | discussion and preservation |
| 12. R3 comparison | Random Search, Rastrigin, tests, 15 paired runs, metrics/HV, decision and required stress | required comparative work |
| 13. Extension B | 12 fixed-pool cap/demand scenarios, table, plot and checks | additional decision sensitivity |
| 14. Main findings | actual median/IQR, chosen layouts, stress outcome and limitations | results in easy words |
| 15. Discussion | 20 questions with short answers and a suggested presentation route | oral preparation |
| 16. Export | all new evidence, original-file hashes and restored working directory | final checks |

All original scientific code, figures, demonstrations, XOF, tests and technical
formula/reference material remain available. The three integration-code sources
are collapsed by default so file-copy details do not dominate the presentation;
they can be expanded. Their printed verification output remains visible.

## What presentation changes did we make, and why?

| Change in the new FINAL edition | Why |
|---|---|
| One title, team-role table, navigation and consistent numbered sections | make it clear this is the whole team project |
| Rewrite narrative Markdown in shorter, easier language | explain the purpose before the code |
| Retain full objective/update equations and mathematical reference notes | keep technical depth for questions |
| Remove stale narrative saying R3 is outside the notebook | R3 is now included underneath |
| Correct the R3 introduction to describe fresh execution | this final run actually executes 15 new applications; it does not load old applications as if newly run |
| Explain native demonstrations versus paired R3 applications | their RNG conventions differ; do not mix their metrics |
| Clearly label mandatory work and optional extensions | do not imply every extra analysis is a required or graded item |
| Generate the final results discussion from saved measurements | avoid manually invented result claims |
| Add discussion questions and interpretation notes | help explain the method, evidence and limits in your own words |
| Keep setup and file handling in isolated-copy integration cells | avoid overwriting anyone's previous work |

No original explanation was deleted from its source notebook. In the FINAL copy,
long or outdated narrative was replaced by a coherent explanation while retaining
all executed scientific code and the essential equations/interpretation rules.

## Additional work / bonus section

### Extension A: existing XOF, retained and explained

R1's XOF work is present in full. It answers:

1. **Direct contribution:** how are served/unmet demand, exposure and effort
   allocated among the stations in a chosen layout?
2. **Outage:** what changes if one station becomes unavailable while the others
   stay fixed and nodes use surviving stations?
3. **Relocation:** what happens when one station moves a little and five stay fixed?

The notebook explains why these are different questions. Direct share is not the
same as removal impact. Outage uses an explicitly declared five-active-station
counterfactual. Local slopes are shown only when feasibility, branch and stability
conditions pass; missing slopes are reported with reasons.

### Extension B: new fixed-pool decision sensitivity

We added **12 scenarios**:

- Risk caps: **0.25, 0.35, 0.45**.
- Demand multipliers: **1.0 baseline, 1.25, 1.5, 2.0**.
- The (0.35, 1.5) scenario must exactly reproduce the required stress choice.
- Every scenario uses the same **722 original final-archive candidates**, preserving method,
  seed, archive index and pool index. No station coordinates move.
- Only `D[8:12,0:10]` is scaled. All other demand cells are unchanged.
- Risk, deployment effort, bounds and feasibility stay associated with each fixed layout.
- The original risk-cap rule, f1 minimization, f3 tie-break and explicit fallback are reused.

There are **zero added optimizer evaluations**. Baseline objective values are reused;
three scaled-demand pool evaluations add **2166 postprocessing candidate evaluations**,
recorded separately from the required 45,000 optimization candidates. The required
comparison metrics/archives are not replaced or pooled with optional scenarios.

The extension saves a provenance-rich CSV, all scenario objective arrays, an
interpretable three-panel figure and a verification JSON. Assertions check the exact
slice, fixed coordinates, unchanged f2/f3, selected feasibility, actual decision
rule, required-stress reproduction and reopened output files. These are additional
assertions; we do not call them extra unit tests when reporting the 53-test suite.

**What the extra results say:**

- At baseline, cap 0.25 selects f1=0.434266 and f2=0.225986, versus f1=0.399653 and
  f2=0.286608 at cap 0.35. Lower risk comes with worse coverage in these choices.
- Raising the cap from 0.35 to 0.45 does not change the selected member at any
  tested demand level in this fixed pool. More eligible candidates do not always
  improve the best eligible f1.
- At cap 0.35, the chosen member changes between the sampled 1.25x and 1.5x cases.
  We do not infer an exact switching threshold between those points.
- The cap-0.25 member stays selected across the four tested levels. This is
  sensitivity within this scenario set, not proof of robustness to all uncertainty.

The original workbook is unavailable. These sections are clearly presented as
additional work; **no bonus marks, grade or novelty claim is guaranteed**.

## Actual final execution and preservation

Final execution ID: **20261208T163225Z_5e846e78**.

| Check | Actual result |
|---|---|
| Notebook structure | **105 cells**, including **50 code cells** |
| Clean-kernel execution | all 50 code cells executed in order; zero error outputs |
| Existing scientific code | all **45 code cells** match their original source exactly |
| Figures in notebook | **22 embedded PNG outputs**, including the sensitivity figure |
| Unit tests | **24 R3 + 29 existing = 53 passed**, zero failures/errors/skips |
| Existing notebook checks | **16 R1 and 13 R2 passed check groups**, separate from unit-test counts |
| Required comparison | **15 runs**, 3,000 candidates each, **45,000 total** |
| Optional sensitivity | **12 checked scenarios**, fixed coordinates, zero added optimizer evaluations |
| Regression | all per-run NPZ arrays, non-runtime run metrics, historical HV and decision records exactly match prior official R3 data |
| Original files | **425 pre-existing deliverables checked, zero changes** |
| Publication scope | final notebook, required runtime inputs, one reference study and validation logs |

The count of 425 includes the earlier source notebooks, modules, reports, original
R3 evidence and previous combined validation exports. Environments, bytecode, Git
internals and temporary workspaces are excluded from this deliverable inventory.
The 67-file R1/R2 baseline and earlier 173-file integration inventory remain valid
subsets; these different counts describe different preservation scopes.

The required study remains exactly 15 runs **per execution**. Earlier successful
validation studies are preserved separately and are not pooled into the final
study. Timing varies between executions; numerical results matched exactly.

Structured evidence: [R3/FINAL_NOTEBOOK_VERIFICATION.json](../R3/FINAL_NOTEBOOK_VERIFICATION.json).
Publication input inventory: [R3/publication_preservation_baseline.json](../R3/publication_preservation_baseline.json).
The historical 425-file inventory remains local; it includes deliberately unpublished drafts.
`FINAL_NOTEBOOK_VERIFICATION.json` records the latest publication validation, whose input scope is smaller.

## Final execution files

- [Execution summary](../R3/final_results/20261208T163225Z_5e846e78/execution_summary.json)
- [Required R3 per-run metrics](../R3/final_results/20261208T163225Z_5e846e78/R3/official/run_summary.csv)
- [Required R3 median/IQR](../R3/final_results/20261208T163225Z_5e846e78/R3/official/metric_summary.csv)
- [Required history](../R3/final_results/20261208T163225Z_5e846e78/R3/official/convergence.csv)
- [Original/stressed selections](../R3/final_results/20261208T163225Z_5e846e78/R3/official/selection.json)
- [Required figures](../R3/final_results/20261208T163225Z_5e846e78/R3/official/figures)
- [Core-study R3 report](../R3/final_results/20261208T163225Z_5e846e78/R3/official/R3_Report.pdf)
- [Optional sensitivity decisions](../R3/final_results/20261208T163225Z_5e846e78/R3/official/bonus_sensitivity/sensitivity_decisions.csv)
- [Optional sensitivity figure](../R3/final_results/20261208T163225Z_5e846e78/R3/official/bonus_sensitivity/sensitivity.png)
- [Optional analysis checks](../R3/final_results/20261208T163225Z_5e846e78/R3/official/bonus_sensitivity/verification.json)
- [Measured discussion summary](../R3/final_results/20261208T163225Z_5e846e78/R3/official/FINAL_DISCUSSION_SUMMARY.md)
- [Unit-test logs](../R3/final_results/20261208T163225Z_5e846e78/R3/official_validation)

The existing R3-generated report/audit covers the core R3 study. Its standalone
workflow wording and optional-work checklist reflect that stage of execution;
this final notebook, its bonus verification and this guide document the later
additional sensitivity analysis and full-team execution. That PDF is not silently
relabelled as a new full-team course report.

## How to use this for discussion

Open the FINAL notebook and follow the navigation. Explain concepts and figures
before showing implementation details. A good order is: problem and data; one
objective calculation; constraints/Pareto archive; MOPSO versus MOGWO; fair HV
comparison; original versus stressed choice; one XOF example; one sensitivity
finding; limitations. The notebook has 20 short-answer questions to rehearse.

Use your own words and truthful contribution statement. The notebook is evidence
and a discussion aid; it cannot attest who personally performed every task.
Follow the actual course time limit rather than assuming one from this guide.

## Execute again

From the repository root, use the environment already tested:

```powershell
R3/.venv313/Scripts/python.exe -B R3/execute_final_notebook.py
```

Or restart a kernel using that environment and Run All from the repository root.
Each execution creates fresh isolated/results directories, so previous evidence
is preserved. Keep the canonical R1/R2 source notebook, src/, data/, baseline
artifacts, R3 modules and preservation snapshots. This is a single notebook
workflow, not a dependency-free single file.

For another machine, create a Python 3.13 environment and install the existing
`R3/requirements-r3.txt`. Do not install the root and R3 exact-pin requirements
files together. The delivered final notebook runs directly; earlier notebook
builders are local development history and are not required for Run All.

## What still needs team action?

No known numerical or integration blocker remains for this final notebook.
Before course submission, obtain/check the original rubric, confirm whether a
separate full-team report is required, review the documented out-of-bounds V
terminology/historical PDF paths, write truthful contribution statements and
rehearse. Optional RNG/observer API improvements are not needed to run this version.
Publication is now authorized by the user. Only the selected final package is included.

## Selective GitHub publication

We publish the executed final notebook, this guide, R3 runtime modules/tests,
requirements, original-file preservation records, scientific source notebooks,
and one complete final R3 study with its test logs. The original tracked R1/R2
files remain unchanged. The final runner was checked in a separate copy containing
only tracked and selected publication files, proving that excluded drafts are
not required. The packaging change replaces the local 425-file development-history
check with a manifest of published inputs; it changes no objective or optimizer.

Virtual environments, caches, temporary workspaces, earlier all-team drafts,
duplicate studies, intermediate review notes and redundant regenerated R1/R2
exports stay local. Each new Run All still exports fresh R1/R2 and R3 evidence.
The 425-file preservation claim above describes the earlier full local validation;
the publication verification states its own, smaller preservation scope.
