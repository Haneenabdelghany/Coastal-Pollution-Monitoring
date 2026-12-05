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
| R1 | Haneen Magdy Ata El-Ghany | 231000549 | Data, formulation, MOPSO |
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
