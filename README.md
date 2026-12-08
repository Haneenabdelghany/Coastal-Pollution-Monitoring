# Coastal Pollution Monitoring - Integrated R1 + R2

**Team S2-03 | Dataset seed 2611 | Normalized simulation units**

R1: Haneen Magdy Ata El-Ghany, student ID 231000549.

The canonical executable source is
`Coastal_Pollution_Monitoring_Integrated.ipynb`. It combines R1's formulation,
objectives, local MOPSO and Explainable Objective Functions (XOF) with R2's
shared feasibility/archive infrastructure and MOGWO. The original R1 and R2
algorithms remain distinct, and each keeps its own seed-0 run, seed study,
results and validation evidence. R2's supporting Python modules remain under
`src/coastal_monitoring/`. R3's Random Search baseline and team-wide comparative
experiments are not included.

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
`reports\NOTEBOOK_CONSOLIDATION_REPORT.md` for the authoritative artifacts and
an independent Git-blob comparison.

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
(at most 150 words) and rehearse the five-minute discussion. This integrated
R1 and R2 package is not the full-team submission; R3's assigned algorithm and
experiment responsibilities are outside its scope.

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

The Random Search baseline and the team experiments belong to R3 and are not part of R2.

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
