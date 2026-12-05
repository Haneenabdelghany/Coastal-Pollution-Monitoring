# Single-notebook integration protocol

All executable code lives in `Coastal_Pollution_Monitoring.ipynb`. Do not add
Python modules or another notebook. Keep the 18-section ordering and stable
cell IDs. Coordinate notebook edits before pushing to avoid JSON merge
conflicts; review cell source rather than unrelated output changes.

## Shared interfaces

- `Instance` carries the frozen data arrays. `generate_instance(2611)` is the
  only main-instance generator. `data_fingerprint` detects mutation.
- `evaluate_objectives(positions, instance, demand=None)` returns an `(n, 3)`
  array for an `(n, 12)` batch; each row is `(f1, f2, f3)`. A changed demand
  matrix is allowed only for explicitly labeled stress evaluation.
- `constraint_violation(positions, instance)` returns one violation per row.
  `evaluate_batch` calls both interfaces exactly once per candidate.
- `Archive.update` retains feasible, objective-unique non-dominated candidates.
  Capacity 100 is shared; `capacity=None` is used only for convergence history.
- `RunRecorder.observe` counts every evaluated row, including infeasible
  candidates, and updates cumulative history. It rejects budget overruns.
- `run_mopso`, `run_mogwo`, and `run_random_search` return `RunResult`.
  Main runs use 3,000 evaluations, 30 candidates per batch and seeds 0--4.
- Final HV uses `hypervolume_3d(result.archive.objectives)`. History HV uses
  cumulative feasible non-dominated points at equal checkpoints.
- `choose_operating_point` applies the risk-cap rule and reports its fallback.

## Change procedure

Edit only owned source cells and directly dependent explanations. Do not
duplicate objective, constraint, archive or metric code in an algorithm cell.
Restart the kernel and run all cells after an interface change. Preserve
dataset fingerprint, dimension, objective, constraint, archive, equal-budget
and convergence assertions. Regenerate outputs after changing any parameter.
Keep secrets and local environments out of version control.

Generated evidence includes `runs.csv`, `archives.csv`, `convergence.csv`,
`summary.csv`, `risk_cap.csv`, and `stress_archive.csv`. Archive rows include
method, seed, all objectives, coordinates and violation; run metrics join on
method and seed. The selected coordinates are exported separately.
