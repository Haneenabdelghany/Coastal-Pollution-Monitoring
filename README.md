# Coastal Pollution Monitoring

**Multi-Objective Swarm Optimization for Coastal Monitoring Station Placement**

Team **S2-03** | Dataset seed **2611** | Python / CPU

The entire executable project is contained in **one notebook**:
[`Coastal_Pollution_Monitoring.ipynb`](Coastal_Pollution_Monitoring.ipynb).
There are no separate Python modules or additional notebooks. The notebook
generates the assigned synthetic instance, implements shared constraints and
Pareto utilities, runs MOPSO, MOGWO and uniform random search, and produces the
comparison, risk-cap decision and fixed-coordinate demand stress analysis.

## Run from a clean environment

From this repository's root, using Python 3.11 or later:

```powershell
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
.\.venv\Scripts\python.exe -m nbconvert --to notebook --execute --inplace --ExecutePreprocessor.timeout=1200 Coastal_Pollution_Monitoring.ipynb
```

Alternatively, open the notebook in Jupyter or VS Code, select the installed
environment, restart the kernel and run all cells from top to bottom. Execution
regenerates `data\instance.npz`, figures, run-level and archive CSVs, and the
results report. All outputs use normalized simulation units. Run from the
repository root so the notebook's relative output paths resolve correctly.

## Team ownership

| Role | Member | Student ID | Assigned responsibility |
|---|---|---|---|
| R1 | Haneen Magdy Ata El-Ghany | 231000549 | Data, formulation, MOPSO, XOF bonus |
| R2 | Khaled Tahawy Mohamed Metwally | 231003483 | MOGWO, shared optimization |
| R3 | Ziyad Yasser Atef Azzaz | 231002972 | Experiments, decision analysis |

Section ownership denotes the official integration/review responsibility, not
a claim about an individual's completed work. Each member must review their
section and write their own contribution summary before submission.

## Experimental protocol

The same seed-2611 instance is used for all methods. Each method uses run seeds
0--4, with exactly 3,000 evaluated candidates per run, including infeasible
ones. Both swarms share initial positions: 30 initial evaluations and 99
updates of 30 candidates. Archive capacity is 100. Final HV uses the capped
archive and reference `[1.1, 1.1, 1.1]`; convergence HV uses cumulative uncapped
feasible non-dominated history at evaluations 300, 600, ..., 3000.

**Specification difference:** the supplied project request explicitly requires
MOPSO velocity clipping at `[-2, 2]`, whereas the official assignment workbook
specifies `[-0.2, 0.2]`. The notebook retains the explicitly requested `2.0`
limit in a visible configuration constant. This is a departure from the
workbook and should be resolved with the instructor before official submission.
Changing this constant requires rerunning all experiments.

## Explainable Objective Functions (XOF)

The notebook's R1 bonus explains *why* two feasible placements from the
median-final-hypervolume MOPSO run behave differently. It runs after
optimization, adds no objective, and consumes none of the official budget.
The two layouts are selected by the risk-cap rule and by minimum exposure.

- **Attribution:** Nearest-station Gaussian service partitions served and
  residual hourly demand. The residual shares sum to `f1` at the same global
  worst hour; they are not removal effects. Bilinearly interpolated station
  risk and normalized depot distances add up to `f2` and `f3`, respectively.
- **Outage:** Disable one station without moving the other five. Demand uses
  the nearest survivor, exposure is the survivors' mean, and only active
  deployment distances count under the original normalization. This is
  an immediate counterfactual, not re-optimization or recovery of sunk costs.
- **Relocation:** Move one station at a time on a ±0.020 normalized grid with
  0.005 spacing. The official evaluator scores only feasible proposals.
  Central slopes are withheld if feasibility or local stability checks fail.

The `xof_` figures show direct shares, signed outages and rankings, hourly
accounting, spatial attribution, and relocation changes and feasibility.
The [XOF summary](results/csv/xof_summary.csv) reports 12 outages and 972
relocation proposals (771 feasible). Numeric analysis and validation took
about 0.03 seconds in the recorded run, excluding plotting and export.
Assertions check all six stations, objective identities, independently
recomputed outages, relocation feasibility, and unchanged dataset and MOPSO
state. Results depend on the sampled layouts and grid; a small outage effect
does not establish operational redundancy.

## Contents

The notebook has 18 numbered sections: overview; imports/configuration;
dataset; dataset visualization; formulation; constraints; shared Pareto
utilities; MOPSO; MOGWO; random search; Rastrigin; experimental protocol;
metrics; convergence/Pareto analysis; risk-cap decision; demand stress;
comparative analysis; conclusions.

`data\` contains the instance; `results\figures\` and `results\csv\` contain
generated evidence; `docs\` contains project context, role ownership,
integration instructions and an execution-generated results report.

Numerical results and plots in the committed notebook come from execution,
not invented values. Timing is machine-dependent; five simulation seeds do
not establish statistical superiority or validate real coastal deployment.
