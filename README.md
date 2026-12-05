# Coastal Pollution Monitoring - R1

**Team S2-03 | Dataset seed 2611 | Normalized simulation units**

R1: Haneen Magdy Ata El-Ghany, student ID 231000549.

This is a fresh, self-contained R1 implementation. Its **only executable
source** is `Coastal_Pollution_Monitoring_R1.ipynb`. It contains data generation,
validation and visualization, mathematical formulation, the three objectives,
R1 constraint checks, MOPSO with locally defined support utilities, individual
discussion material, and the Explainable Objective Functions (XOF) bonus.
It contains no comparative algorithms or team-wide experimental protocol.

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
safety. One run cannot establish optimizer superiority. Small outage effects
do not establish redundancy; local sensitivity depends on feasible offsets.
The repository's earlier implementation was removed in a dedicated cleanup
commit. History remains available, but no earlier implementation or generated
output is included in the new main tree.
