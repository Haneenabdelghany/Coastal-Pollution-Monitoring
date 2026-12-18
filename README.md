# Coastal Pollution Monitoring - Integrated R1 + R2 + R3

**Team S2-03 | Dataset seed 2611 | Normalized simulation units**

R1: Haneen Magdy Ata El-Ghany, student ID 231000549. R2: Khaled Tahawy Mohamed Metwally,
student ID 231003483. R3: team-wide comparative work.

This repository holds the complete team project. The submission package is
`final submission/Coastal_Pollution_Monitoring_Submission_2026-12-18.zip`; unpacked at the
repository root it adds `START_HERE.md`, `SUBMISSION_MANIFEST.json`, `OPEN_WEB_APP.cmd`,
`Web_App/README.md` and `Submission_Review/` to the files already tracked here. Every other
file in the package is byte-identical to its tracked copy.

Three documents carry the work, and they are not interchangeable:

- `Coastal_Pollution_Monitoring_FINAL.ipynb` is the presentation edition of the whole team
  workflow and the entry point for discussion. It contains R1, R2 and R3, the XOF extension
  and the decision sensitivity, with all saved outputs.
- `Coastal_Pollution_Monitoring_Integrated.ipynb` remains the canonical executable source for
  R1 and R2: R1's formulation, objectives, local MOPSO and Explainable Objective Functions
  (XOF), with R2's shared feasibility/archive infrastructure and MOGWO. The original R1 and R2
  algorithms stay distinct, and each keeps its own seed-0 run, seed study, results and
  validation evidence. R2's supporting Python modules remain under `src/coastal_monitoring/`.
- `R3_Experiments_and_Decision_Analysis.ipynb` is the standalone R3 study, and `R3/` holds its
  modules, tests and one authoritative final run. R3's Random Search baseline and the
  team-wide comparative experiments are included in this repository.

## Start here

| Item | What it is |
|---|---|
| `START_HERE.md` | Orientation for the package: what to open first, how to run the web app and the notebook |
| `Web_App/Coastal_Pollution_Monitoring.html` | Self-contained offline dashboard, about 31 MB, WebGL2 required |
| `Coastal_Pollution_Monitoring_FINAL.ipynb` | Complete project notebook, 105 cells and 22 saved figures |
| `Submission_Review/REVIEW_AND_DEMO_GUIDE.md` | Review findings, validation evidence, limitations and a suggested discussion route |
| `R3/final_results/20261208T163225Z_5e846e78/R3/official/R3_Report.pdf` | Four-page report of the core R3 comparative study |
| `SUBMISSION_MANIFEST.json` | SHA-256 inventory of every other submitted file |

The bundled report covers the core R3 study: model and protocol, the median/IQR comparison,
convergence, the decision and demand stress, and verification. It does not cover the per-member
R1 and R2 results, the optional sensitivity extension or the web app; the FINAL notebook and
`docs/` hold those.

## Execute

Use Python 3.11 or later from this repository's root:

```powershell
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
.\.venv\Scripts\python.exe -m nbconvert --to notebook --execute --inplace --ExecutePreprocessor.timeout=1200 Coastal_Pollution_Monitoring_Integrated.ipynb
```

Alternatively, restart the selected Jupyter kernel and run all notebook cells.
Execution loads and verifies the committed seed-2611 R1 dataset without
overwriting it. If `data\r1_instance.npz` is missing, restore the committed file
from the project repository or a trusted copy; the notebook does not regenerate it.

**Warning:** A full run overwrites existing CSV evidence, including baseline
tables, and refreshes figures under `results\` and reports under `docs\`. Run
in a disposable repository copy to preserve current evidence. The notebook
compares deterministic results with snapshots of the working-tree baseline CSVs,
which may differ from their committed versions; runtime is excluded. See
`docs\NOTEBOOK_CONSOLIDATION_REPORT.md` for the authoritative artifacts and
an independent Git-blob comparison.

### Run the FINAL notebook

The FINAL notebook needs Python 3.13 and its own exact-pin requirements. The runner
starts a clean kernel and works in an isolated copy, so original R1/R2 files and the
saved reference study are preserved:

```powershell
py -3.13 -m venv R3/.venv313
R3/.venv313/Scripts/python.exe -m pip install -r R3/requirements-r3.txt
R3/.venv313/Scripts/python.exe -B R3/execute_final_notebook.py
```

Do not install the root and R3 requirements files together. Each execution writes to
`R3/final_results/<run-id>/`, so earlier evidence is kept. Opening the saved notebook
does not require any of this: its outputs are already stored. See `R3/README_R3.md`.

## R3: comparative study and decision analysis

R3 compares R1's MOPSO, R2's MOGWO and a uniform Random Search baseline on the fixed
seed-2611 instance. Three methods, five seeds (0 to 4), 3,000 evaluations per run, which is
30 initial candidates plus 99 updates of 30. That is 15 runs and 45,000 evaluated candidates.
Infeasible candidates consume budget. Initial populations are paired across methods for each
seed, while each method draws its later random numbers from an independent stream. Final
hypervolume is exact, computed on the capacity-limited archive against the reference point
(1.1, 1.1, 1.1), and quartiles use NumPy linear interpolation (Hyndman-Fan type 7).

Median (IQR) over the five seeds, from `metric_summary.csv`:

| Method | Archive size | Final hypervolume | Feasible fraction | Seconds |
|---|---|---|---|---|
| MOPSO | 54 (18) | 0.6363 (0.0439) | 0.414 (0.0227) | 0.2547 (0.0112) |
| MOGWO | 57 (9) | 0.5855 (0.0139) | 0.4153 (0.0157) | 0.4273 (0.0390) |
| Random Search | 37 (9) | 0.5571 (0.0143) | 0.5513 (0.0090) | 0.1003 (0.0042) |

Runtime includes loader and observer overhead and excludes post-run hypervolume, so the
seconds column is descriptive. The decision pool holds all 722 final feasible archive
members. With the risk cap at 0.35, the rule selects MOPSO seed 0, archive index 68, with
objectives (0.399653, 0.286608, 0.223433). Under the required stress, which multiplies
`D[8:12,0:10]` by 1.5, it selects MOPSO seed 2, archive index 26, with objectives
(0.416964, 0.251777, 0.214031). No coordinate moves and no optimizer is re-run.

Optional extension B repeats the decision for three risk caps and four demand multipliers on
the same 722 candidates: 12 scenarios, zero added optimizer evaluations and 2,166
postprocessing candidate evaluations, recorded separately.

Evidence:

- `R3/final_results/20261208T163225Z_5e846e78/R3/official/` holds `run_summary.csv`,
  `metric_summary.csv`, `convergence.csv`, `selection.json`, `decision_pool.npz`, the
  per-run NPZ and archive CSVs, `figures/` and `bonus_sensitivity/`.
- `R3/final_results/20261208T163225Z_5e846e78/official_validation/` holds the test logs.
- `R3_FINAL_REVIEW_AND_GAP_ANALYSIS.md` is the full audit, findings F01 to F07, with the
  prioritized next actions. `R3_IMPLEMENTATION_PLAN.md` records the protocol decisions.
- `docs/FINAL_NOTEBOOK_CHANGES_AND_DISCUSSION_GUIDE.md` explains what the FINAL notebook changed,
  what it kept and how to discuss it.
- Unit tests: 24 R3 tests plus 29 existing R1/R2 tests, all passing, zero failures and zero
  errors.

Limits: one synthetic instance, five seeds, normalized units. The comparison is descriptive
for these runs. It is not a proof of global optimality, of general superiority, or of any real
coastal benefit.

## Web app

`Web_App/Coastal_Pollution_Monitoring.html` is a single self-contained file: fonts, JavaScript,
scientific data, images and media are embedded, and it runs offline after extraction. Open it in
Chrome or Edge, or double-click `OPEN_WEB_APP.cmd` on Windows. Use **Go straight to the tools**
for a short technical discussion; the illustrated story is optional. WebGL2 is required.

If your browser restricts local files, serve the folder instead:

```powershell
py -m http.server 8765 --bind 127.0.0.1
```

Then open `http://127.0.0.1:8765/Web_App/Coastal_Pollution_Monitoring.html` and stop the server
with Ctrl+C afterwards. The app replays the saved official runs and tables. Its browser sandbox
is labelled as non-official and uses its own random generator, so it is a demonstration, not
another experiment.

## Review evidence

`Submission_Review/` records the 18 December 2026 review of this package: a fresh clean-kernel
notebook execution with 50 code cells and zero error outputs, all 45 scientific cells unchanged,
81 protected input hashes passing, all 22 saved figures decoding, and exact numerical regression
against all 15 raw run files. The dashboard checks compare the app's embedded data with the saved
dataset: 722 pool layouts, 45,000 recorded evaluations, the 15 final archives, the run metrics and
the 12 sensitivity selections, with a maximum absolute objective difference of 4.45e-16.

To repeat the dashboard consistency checker, use the R3 environment and install Node.js if it is
not present:

```powershell
R3/.venv313/Scripts/python.exe -B Submission_Review/review_submission.py
```

Node.js is needed only for those JavaScript model checks. Neither the app nor the notebook needs
it. The browser observations in `browser_smoke_review.json` cover the principal views; they are not
a full compatibility or accessibility audit.

## Assignment parameters

The original assignment workbook is the specification. The seed-2611 generator
uses 30 sampling nodes, a 24-by-30 demand matrix, a 40-by-40 risk raster with
four hotspots, the central depot, and two fixed forbidden centers.

Six stations provide 12 coordinates in [0,1]. Minimum station separation is
0.08, forbidden-center distance is at least 0.09, and violation tolerance is
1e-9. MOPSO uses 30 particles, zero initial velocity, inertia 0.7,
accelerations 1.5 and 1.5, and the **official velocity clip [-0.2,0.2]**.
The one R1 application run uses seed 0 and exactly 3,000 objective-vector
evaluations: 30 initial candidates plus 99 updates of 30. All infeasible
candidates consume the same budget. Archive capacity is 100. Focused
verification runs are separate from this application budget.

The additional optimizer runs use seeds 1, 2, 3 and 4 on the unchanged
seed-2611 instance, each with its own 3,000-evaluation ledger and archive.
`results\csv\r1_reproducibility_runs.csv` records feasible counts, archive
sizes, per-objective ranges and runtime. The accompanying summary reports
median/IQR and sample standard deviation. This is descriptive optimizer-seed
variability, not cross-algorithm benchmarking or evidence of global optimality.
Runtime excludes post-run validation and XOF; timing in retained baseline
artifacts can differ from timing measured in a later verification execution.

## XOF

The bonus is deterministic post-optimization analysis, not a new objective
or replacement optimizer. Two placements from the R1 run are selected by
minimum unmet demand and minimum exposure, with a distinct minimum-effort
alternative if necessary. Station identities are local to each layout.

Nearest-station service partitions hourly served and residual demand. Residual
shares sum to the official unmet fraction at the common worst hour; they do
not equal marginal importance. Bilinear raster risk divided by six and
normalized depot distance are additive contributions.

An immediate outage masks one station's service, reassigns nodes to surviving
stations, averages risk over five active stations, and counts only active
deployment distance with the original six-slot normalization. This is a
declared counterfactual extension, not an official five-station evaluation,
re-optimization, or recovery of sunk costs.

Relocation tests a 7-by-7 local grid with offsets from -0.015 to 0.015 at
0.005 spacing. Five stations stay fixed. Invalid proposals are labeled and
never scored. Central slopes require feasible samples, a stable sampled
objective branch, and agreement between two step sizes; otherwise the result
is missing with an explicit reason. Timing and all post-hoc calls are recorded
outside the optimization budget.

## Evidence and limits

`data\r1_instance.npz` contains the freshly generated instance, including its
seed. `results\csv\` contains MOPSO evidence, station explanations, outage and
relocation tables, and validation records. `results\figures\` contains R1 plots.
R2 evidence is in `results/csv/r2_*.csv` and `results/figures/r2_*.png`. The R3
comparison, its figures and its decision analysis are in
`R3/final_results/20261208T163225Z_5e846e78/`.

The notebook checks exact regeneration, equations, interpolation, constraints,
dominance, archive pruning, deterministic MOPSO, fixed budgets, XOF identities,
and unchanged optimization/data state after explanation.

This is a normalized synthetic scenario, not calibrated coastal detection or
safety. Five seeds on one fixed instance cannot establish optimizer superiority
or generalization to other scenarios. Small outage effects
do not establish redundancy; local sensitivity depends on feasible offsets.
The repository's earlier implementation was removed in a dedicated cleanup
commit. History remains available, and the historical R2 figure is retained
under `results\archive\figures\`.

Two documented convention points remain open. The existing constraint checker adds
coordinate deficits to the violation total, whereas the supplied contract checks bounds
separately; they agree on every bounded candidate evaluated here. The original course
workbook and the named master specification were not available to this repository, so
equivalence with the official rubric cannot be certified from the code.

## Submission evidence

The six existing R1 figures are retained. The required seventh figure,
`r1_objective_slice.png`, shows a two-coordinate objective landscape with the
other five stations fixed; workbook cell B37 explicitly requires this slice.
The final cell validates exact filenames and decodes every image.

[R1 execution report](docs/r1_results.md) contains the baseline, XOF and
separate reproducibility results. [Individual discussion preparation](docs/r1_discussion.md)
contains concise model answers. [Quality audit](docs/r1_audit.md) documents
the changes, evidence and remaining limitations.

Before course submission, write and verify the personal contribution statement
(at most 150 words) and rehearse the five-minute discussion. This repository now
contains the full team work, including R3, the FINAL notebook, the web app and the
review evidence; whether the course also expects a separate full-team report or a
particular submission name still has to be confirmed against the actual rubric.

---

# Coastal Pollution Monitoring - R2 (MOGWO & Shared Optimization)

**R2: Khaled Tahawy Mohamed Metwally, student ID 231003483 | Team S2-03 | Dataset seed 2611**

R2 continues the R1 flow. The data (`data/r1_instance.npz`), the three
objective functions and MOPSO are R1's and are used unchanged:
`src/coastal_monitoring/r1_bridge.py` reads R1's definitions from the integrated
notebook without running its cells. R2 adds:

- `constraints.py`: feasibility checks and total violation (equal to R1's `constraint_status` bit for bit);
- `pareto.py`: feasibility-first Pareto dominance and crowding distance;
- `archive.py`: shared feasible Pareto archive (capacity 100) with pruning, duplicate removal and
  least-violation leader fallback;
- `shared_interfaces.py`: shared `EvaluationLedger` (R1 objectives, every candidate counted) and the hook that
  runs R1's own MOPSO on R2's archive; the result is identical to R1's run;
- `mogwo.py`: MOGWO with 30 wolves, 3 archive leaders, and `a` falling from 2 to 0 over 99 updates
  (3,000 evaluations per run).

The Random Search baseline and the team-wide experiments are R3's work and are not part of R2;
they are included in `R3/` and in the FINAL notebook, described above.

## Execute R2

```powershell
python -m unittest discover -s tests -t . -v
python -m nbconvert --to notebook --execute --inplace --ExecutePreprocessor.timeout=1200 Coastal_Pollution_Monitoring_Integrated.ipynb
```

The integrated notebook checks R1 artifact hashes around the R2 core and
reproducibility runs, while separately validating R1's own seed study.

- [R2 technical documentation](docs/r2_documentation.md)
- [R2 executed results](docs/r2_results.md)
- [R2 discussion preparation](docs/r2_discussion.md)
- Evidence: `results/csv/r2_*.csv`, `results/figures/r2_*.png`
