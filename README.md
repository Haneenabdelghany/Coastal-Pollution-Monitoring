# Coastal Pollution Monitoring - R1

**Team S2-03 | Dataset seed 2611 | Normalized simulation units**

R1: Haneen Magdy Ata El-Ghany, student ID 231000549.

This is a fresh, self-contained R1 implementation. Its **only executable
source** is `Coastal_Pollution_Monitoring_R1.ipynb`. It contains data generation,
validation and visualization, mathematical formulation, the three objectives,
R1 constraint checks, MOPSO with locally defined support utilities, individual
discussion material, and the Explainable Objective Functions (XOF) bonus.
It contains no comparative algorithms or team-wide experimental protocol.
An explicitly separate MOPSO-only study uses the assignment's optimizer seeds
0--4 without replacing the original seed-0 demonstration.

## Execute

Use Python 3.11 or later from this repository's root:

```powershell
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
.\.venv\Scripts\python.exe -m nbconvert --to notebook --execute --inplace --ExecutePreprocessor.timeout=1200 Coastal_Pollution_Monitoring_R1.ipynb
```

Alternatively, restart the selected Jupyter kernel and run all notebook cells.
Execution regenerates only this R1 notebook's dataset and evidence under
`data\` and `results\`. `docs\r1_results.md` is generated from actual execution.
The committed notebook includes executed outputs.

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
commit. History remains available, but no earlier implementation or generated
output is included in the new main tree.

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
(at most 150 words) and rehearse the five-minute discussion. This R1 package is
not the full-team submission; its scope deliberately excludes other assigned
algorithm and experiment responsibilities.

---

# Coastal Pollution Monitoring - R2 (MOGWO & Shared Optimization)

**R2: Khaled Tahawy Mohamed Metwally, student ID 231003483 | Team S2-03 | Dataset seed 2611**

Role R2 builds directly on the unmodified R1 seed-2611 foundation (`data/r1_instance.npz`) without altering any `r1_*` source, dataset, table, figure, or document. It implements:

- **Multi-Objective Grey Wolf Optimizer (`src/coastal_monitoring/mogwo.py`):** 30 wolves in `[0, 1]^12`, 3 archive leaders (`alpha`, `beta`, `delta`) selected per wolf via crowding-distance tournaments, linear encircling parameter `a` decreasing from `2.0` to `0.0` across `99` updates (`30 + 99 × 30 = 3,000` evaluations per run).
- **Feasibility checks & constraint violation (`src/coastal_monitoring/constraints.py`):** Map-boundary clipping to `[0, 1]`, pairwise station separation (`>= 0.08`), forbidden-zone clearance (`>= 0.09`), and exact feasibility threshold (`V <= 1e-9`).
- **Feasibility-first Pareto dominance & crowding distance (`src/coastal_monitoring/pareto.py`):** Deb-style feasibility-first ordering, 3-objective minimization Pareto dominance, seeded tie-breaking, and range-normalized crowding distance with zero-range handling and boundary-extreme (`+inf`) preservation.
- **Shared external Pareto archive (`src/coastal_monitoring/archive.py`):** Capacity-100 feasible non-dominated archive with exact duplicate removal, sequential smallest-crowding pruning, and verified small/empty-archive least-violation leader fallback.
- **Shared interface integration (`src/coastal_monitoring/shared_interfaces.py`):** Unified `EvaluationLedger` and archive interface integrated and verified against both **MOPSO** (R1 bitwise archive parity check: `max |diff| < 1e-16`) and **Uniform Random Search** (R3 baseline interface smoke test).

## Execute R2 Tests & Notebook

From the repository root using Python 3.11+:

```powershell
.\.venv\Scripts\python.exe -m unittest discover -s tests -v
.\.venv\Scripts\python.exe -m nbconvert --to notebook --execute --inplace --ExecutePreprocessor.timeout=1200 Coastal_Pollution_Monitoring_R2.ipynb
```

## R2 Evidence & Documentation

- **Executable R2 notebook:** `Coastal_Pollution_Monitoring_R2.ipynb`
- **R2 CSV tables (`10`):** `results/csv/r2_*.csv`
- **R2 visualizations (`8`):** `results/figures/r2_*.png`
- **Technical & team handoff documentation:** [docs/r2_documentation.md](docs/r2_documentation.md)
- **Verified R2 execution results:** [docs/r2_results.md](docs/r2_results.md)
- **R2 individual discussion & live-demo guide:** [docs/r2_discussion.md](docs/r2_discussion.md)
