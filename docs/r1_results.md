# R1 execution results

Team S2-03 | Seed 2611 | Normalized simulation units

Official MOPSO velocity limit: 0.2. One seed-0 run: 3000 evaluations; 56 feasible archive points; 1063 feasible proposals.

## XOF layouts

```text
          layout  archive_index      f1       f2       f3  worst_hour  outages  relocation_proposals  feasible_proposals  reported_slopes  low_service_nodes
   minimum_unmet             43 0.40483 0.198483 0.247916           1        6                   294                 274               25                 11
minimum_exposure              2 0.71041 0.115306 0.233342           8        6                   294                 263               23                 21
```

XOF numerical analysis and validation: 0.062341 seconds, excluding figures and exports. No application budget added.

## Computed interpretation

**minimum_unmet:** station 4 serves the most 24-hour demand; station 2 has the highest location exposure; station 3 contributes the most effort. Removing station 6 raises worst-hour unmet demand most, by 0.14644.
minimum_unmet, change_f1: largest tested feasible movement effect is 0.01503 at station 3; smallest maximum effect is 0.00263 at station 4. Rankings are specific to this layout, objective and feasible grid.
minimum_unmet, change_f2: largest tested feasible movement effect is 0.01982 at station 2; smallest maximum effect is 0.00760 at station 5. Rankings are specific to this layout, objective and feasible grid.
minimum_unmet, change_f3: largest tested feasible movement effect is 0.00250 at station 3; smallest maximum effect is 0.00235 at station 1. Rankings are specific to this layout, objective and feasible grid.
**minimum_exposure:** station 6 serves the most 24-hour demand; station 4 has the highest location exposure; station 5 contributes the most effort. Removing station 4 raises worst-hour unmet demand most, by 0.07466.
minimum_exposure, change_f1: largest tested feasible movement effect is 0.01142 at station 4; smallest maximum effect is 0.00192 at station 6. Rankings are specific to this layout, objective and feasible grid.
minimum_exposure, change_f2: largest tested feasible movement effect is 0.01746 at station 3; smallest maximum effect is 0.00597 at station 1. Rankings are specific to this layout, objective and feasible grid.
minimum_exposure, change_f3: largest tested feasible movement effect is 0.00250 at station 6; smallest maximum effect is 0.00195 at station 3. Rankings are specific to this layout, objective and feasible grid.

## Executed checks

Assigned data dimensions, finite ranges, regeneration and saved instance
Independent f1/f3 calculation, bilinear f2 and invalid-input rejection
Map, separation, exclusion, exact-threshold and tolerance checks
R1 local dominance, duplicate removal, crowding, fallback and archive pruning
Deterministic 300-evaluation MOPSO, velocity bound and infeasible-budget accounting
One full R1 run: 30 initial candidates plus 99 updates, feasible Pareto archive
R1 objective landscape leaves the application evaluation ledger unchanged
R1 live change leaves the original coordinates, data and application budget intact
XOF direct identities, outages, relocation masking and all six stations
XOF preserves original layouts, MOPSO state, data and global randomness
Final R1 data, application budget, XOF state and seven generated figures

## Limits

Synthetic instance, one optimizer run, no comparative ranking or optimality proof. Outages are immediate availability models. Feasible-grid changes are local; sampled slopes need not be globally smooth. Station labels are layout-specific. Individual contribution statements must be written and verified by the student.
