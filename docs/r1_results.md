# R1 execution results

Team S2-03 | Seed 2611 | Normalized simulation units

Official MOPSO velocity limit: 0.2. One seed-0 run: 3000 evaluations; 56 feasible archive points; 1063 feasible proposals.

## XOF layouts

```text
          layout  archive_index      f1       f2       f3  worst_hour  outages  relocation_proposals  feasible_proposals  reported_slopes  low_service_nodes
   minimum_unmet             43 0.40483 0.198483 0.247916           1        6                   294                 274               25                 11
minimum_exposure              2 0.71041 0.115306 0.233342           8        6                   294                 263               23                 21
```

## Validated figures (7)

r1_data_modalities.png
r1_mopso_demonstration.png
r1_objective_slice.png
r1_xof_direct.png
r1_xof_outage.png
r1_xof_relocation.png
r1_xof_spatial_hourly.png

XOF recorded numerical analysis and validation: 0.078384 seconds, excluding figures and exports. No application budget added.

## Separate MOPSO reproducibility study

```text
 seed                     origin  data_seed  evaluations  feasible_proposals  feasible_fraction  archive_size  seconds   f1_min   f1_max   f2_min   f2_max   f3_min   f3_max
    0     original demonstration       2611         3000                1063           0.354333            56 0.141671 0.404830 0.844948 0.115306 0.335993 0.086743 0.314784
    1 additional independent run       2611         3000                1199           0.399667            68 0.207041 0.458722 0.813262 0.101013 0.345251 0.102242 0.241324
    2 additional independent run       2611         3000                1107           0.369000            67 0.161720 0.408257 0.822328 0.120155 0.380985 0.088486 0.263348
    3 additional independent run       2611         3000                1265           0.421667            62 0.154427 0.430336 0.799457 0.093315 0.355421 0.089570 0.322365
    4 additional independent run       2611         3000                1121           0.373667            58 0.150195 0.451008 0.792578 0.098380 0.348736 0.092579 0.258389
```

The original seed0 archive remains unchanged. Seeds1-4 are separate 3000-evaluation applications. Timing in this study is measured in its current execution; retained baseline timing records may come from an earlier execution.

```text
            metric     minimum     maximum        mean  sample_sd      median       IQR
feasible_proposals 1063.000000 1265.000000 1151.000000  80.436310 1121.000000 92.000000
 feasible_fraction    0.354333    0.421667    0.383667   0.026812    0.373667  0.030667
      archive_size   56.000000   68.000000   62.200000   5.310367   62.000000  9.000000
           seconds    0.141671    0.207041    0.163011   0.025659    0.154427  0.011525
            f1_min    0.404830    0.458722    0.430631   0.024345    0.430336  0.042751
            f1_max    0.792578    0.844948    0.814515   0.020596    0.813262  0.022872
            f2_min    0.093315    0.120155    0.105634   0.011512    0.101013  0.016926
            f2_max    0.335993    0.380985    0.353277   0.017001    0.348736  0.010170
            f3_min    0.086743    0.102242    0.091924   0.006146    0.089570  0.004092
            f3_max    0.241324    0.322365    0.280042   0.036211    0.263348  0.056395
```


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

Loaded saved seed-2611 instance; dimensions, ranges, read-only arrays and fingerprint verified
Independent f1/f3 calculation, bilinear f2 and invalid-input rejection
Map, separation, exclusion, exact-threshold and tolerance checks
R1 local dominance, duplicate removal, crowding, fallback and archive pruning
Deterministic 300-evaluation MOPSO, velocity bound and infeasible-budget accounting
Seed-0 MOPSO reproduces baseline-snapshot counts, objective vectors and coordinates
One full R1 run: 30 initial candidates plus 99 updates, feasible Pareto archive
Required 2D slice keeps five stations, data and application budget fixed
MOPSO seeds 0-4 reproduce baseline-snapshot counts, objective ranges and archive coordinates
MOPSO seeds0-4 have separate budgets and archives and preserve the original run/data/random state
XOF direct identities, outages, relocation masking and all six stations
XOF preserves original layouts, MOPSO state, data and global randomness
Original seed0 values, independent archived objectives, proposal accounting and local archive behavior
Reported slope denominators, valid stencils, hourly XOF accounting and preserved state
R1 live change leaves the original coordinates, data and application budget intact
Final R1 data, application budget, XOF state and seven verified figures

## Limits

One fixed synthetic instance; original seed0 plus four independent optimizer runs. No comparative ranking or optimality proof. Outages are immediate availability models. Feasible-grid changes are local; sampled slopes need not be globally smooth. Station labels are layout-specific. Individual contribution statements must be written and verified by the student.
