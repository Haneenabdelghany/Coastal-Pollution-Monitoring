# R2 Execution Results — MOGWO & Shared Optimization

**Team S2–03 | Role R2: Khaled Tahawy Mohamed Metwally (`231003483`) | Dataset Seed `2611` | Normalized Simulation Units**

## 1. Seed-0 Official MOGWO Run (`3,000` Evaluations)

- **Population & Budget:** `30` wolves, `99` updates (`30 + 99 × 30 = 3000` candidate evaluations).
- **Feasible Proposals:** `1178` / `3000` (`0.392667`).
- **Final Feasible Pareto Archive Size:** `53` (capacity `100`).
- **Wall-Clock Runtime:** `0.305036` seconds.
- **Archived Objective Ranges:** `f1 in [0.424866, 0.779363]`, `f2 in [0.108073, 0.344337]`, `f3 in [0.101633, 0.326677]`.

## 2. Separate MOGWO Reproducibility Study (`Seeds 0–4`)

```text
 seed                          origin  data_seed  evaluations  feasible_proposals  feasible_fraction  archive_size  seconds   f1_min   f1_max   f2_min   f2_max   f3_min   f3_max
    0              primary seed-0 run       2611         3000                1178           0.392667            53 0.305036 0.424866 0.779363 0.108073 0.344337 0.101633 0.326677
    1 independent reproducibility run       2611         3000                1353           0.451000            38 0.291708 0.460891 0.931034 0.087330 0.272243 0.106099 0.415503
    2 independent reproducibility run       2611         3000                1336           0.445333            43 0.269199 0.480987 0.810942 0.080529 0.322117 0.091122 0.333357
    3 independent reproducibility run       2611         3000                1291           0.430333            58 0.306411 0.489857 0.821261 0.052434 0.381948 0.098540 0.341208
    4 independent reproducibility run       2611         3000                1074           0.358000            44 0.267180 0.486986 0.746886 0.089916 0.323134 0.099230 0.305399
```

### Summary Statistics Across Seeds `0–4`

```text
            metric     minimum     maximum        mean  sample_sd      median        IQR
feasible_proposals 1074.000000 1353.000000 1246.400000 118.090220 1291.000000 158.000000
 feasible_fraction    0.358000    0.451000    0.415467   0.039363    0.430333   0.052667
      archive_size   38.000000   58.000000   47.200000   8.105554   44.000000  10.000000
           seconds    0.267180    0.306411    0.287907   0.018907    0.291708   0.035837
            f1_min    0.424866    0.489857    0.468717   0.026997    0.480987   0.026094
            f1_max    0.746886    0.931034    0.817897   0.069619    0.810942   0.041898
            f2_min    0.052434    0.108073    0.083656   0.020208    0.087330   0.009387
            f2_max    0.272243    0.381948    0.328756   0.039817    0.323134   0.022220
            f3_min    0.091122    0.106099    0.099325   0.005457    0.099230   0.003093
            f3_max    0.305399    0.415503    0.344429   0.041902    0.333357   0.014530
```

## 3. Archive Pruning, Duplicate Removal & Fallback Verification

```text
                                          scenario  input_candidates  archive_size_after  duplicates_rejected  pruned_count  extremes_preserved                                                                               detail
                        K=0 empty archive fallback                 2                   0                    0             0                True                                             Returned least-violation wolf (V=0.0250)
             K=1 single point + 4 exact duplicates                 5                   1                    4             0                True        4 exact duplicates rejected; 3-leader request safely sampled with replacement
         K=2 two-point archive (< 3 MOGWO leaders)                 1                   2                    4             0                True                     MOGWO 3-leader tournament sampled with replacement without error
Capacity-100 pruning from 140 non-dominated points               140                 100                    0            40                True Pruned 40 lowest-crowding interior points; all 3 objective minima & maxima preserved
```

## 4. Shared Interface Integration (MOGWO, MOPSO & Random Search)

- **R1 Bitwise MOPSO Archive Parity (`seed=0`, `3,000` evaluations):** `56` archive points, `1063` feasible proposals, max objective difference `8.33e-17`, max coordinate difference `1.11e-16`.

```text
 seed                    method  budget_used  feasible_evaluations  infeasible_evaluations  archive_size  max_init_diff_from_canonical  archive_valid
    0                     MOGWO          300                   127                     173            13                           0.0           True
    0         MOPSO (shared R2)          300                   109                     191            23                           0.0           True
    0 Random Search (shared R2)          300                   159                     141            10                           0.0           True
    1                     MOGWO          300                   139                     161            20                           0.0           True
    1         MOPSO (shared R2)          300                   112                     188            17                           0.0           True
    1 Random Search (shared R2)          300                   162                     138            20                           0.0           True
    2                     MOGWO          300                   130                     170            31                           0.0           True
    2         MOPSO (shared R2)          300                   134                     166            24                           0.0           True
    2 Random Search (shared R2)          300                   172                     128            18                           0.0           True
```

## 5. Individual Discussion Live Modification Summary

- **Leader Selection Demo:** Top-quartile/extreme crowding members received `0.5655` of 3-leader tournament draws vs `0.3358` under uniform random archive selection.

```text
                                 scenario  min_separation  min_clearance  archive_tested  feasible_retained  feasible_share  max_violation  best_f1_among_feasible  best_f2_among_feasible
             Relaxed (sep=0.06, clr=0.07)            0.06           0.07              53                 53        1.000000       0.000000                0.424866                0.108073
            Official (sep=0.08, clr=0.09)            0.08           0.09              53                 53        1.000000       0.000000                0.424866                0.108073
Tightened separation (sep=0.12, clr=0.09)            0.12           0.09              53                 26        0.490566       0.070335                0.424866                0.114504
 Tightened clearance (sep=0.08, clr=0.14)            0.08           0.14              53                 14        0.264151       0.130618                0.572469                0.124085
     Strict combined (sep=0.12, clr=0.14)            0.12           0.14              53                  5        0.094340       0.148838                0.572469                0.124085
```

## 6. Validated R2 Figures (8)

- `results/figures/r2_archive_pruning_and_fallback.png`
- `results/figures/r2_constraint_landscape.png`
- `results/figures/r2_live_discussion_demos.png`
- `results/figures/r2_mogwo_dynamics.png`
- `results/figures/r2_mogwo_pareto_archive.png`
- `results/figures/r2_mogwo_reproducibility.png`
- `results/figures/r2_mogwo_station_deployments.png`
- `results/figures/r2_shared_interface_integration.png`

## 7. Executed Assertions (9 Passed Groups)

1. Loaded data/r1_instance.npz and verified exact SHA-256 parity with seed-2611 generator
2. Verified map bounds, clipping, exact 0.08 separation, 0.09 exclusion clearance, and 1e-9 tolerance
3. Verified Pareto dominance, crowding distance, duplicate removal, capacity-100 pruning, and leader fallback
4. Deterministic 300-evaluation MOGWO smoke test and archive invariants passed
5. Executed official 3,000-evaluation Seed-0 MOGWO run and verified archive reconstruction
6. Completed 5-seed MOGWO reproducibility study (Seeds 0–4, 3,000 evaluations each)
7. Verified bitwise R1 MOPSO archive parity (max diff < 1e-12) and 3-method shared interface integration
8. Executed R2 live leader-selection and constraint-modification demos without mutating stored state
9. Verified all 8 R2 figures, 10 R2 CSVs, untouched seed-2611 dataset, and preserved global RNG state

## 8. Scope & Scientific Limits

All values use normalized synthetic simulation units on the fixed seed-2611 instance. The Seeds 0–4 MOGWO table measures optimizer-seed variability for MOGWO alone; the full 15-run cross-algorithm comparison (MOPSO vs MOGWO vs Random Search), Rastrigin sanity check, 3-D Hypervolume metrics, and f2 <= 0.35 risk-cap / 1.5x demand-stress decision analysis belong to Role R3 (Ziyad Yasser Atef Azzaz | 231002972).
