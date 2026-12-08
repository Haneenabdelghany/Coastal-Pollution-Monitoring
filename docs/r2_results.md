# R2 Results - MOGWO and Shared Optimization

Team S2-03 | R2: Khaled Tahawy Mohamed Metwally (231003483) | dataset seed 2611 | normalized units.
Baseline report from the R2 run; deterministic metrics are checked against this evidence by
`Coastal_Pollution_Monitoring_Integrated.ipynb`.

## Built on R1

- R1 data fingerprint (from `data/r1_instance.npz`, equal to R1 generator output): `12179e82c221690619a34c25df61913234e1725d04d2f81b6f31dc1cfdd5a0d4`
- Objective values: R1 `objective_values`, unchanged. R1 files hashed around the R2 core and seed-study cells: unchanged.
- R2 constraint violation equals R1 `constraint_status` bit for bit on 20,000 random candidates.

## MOGWO seed 0 (3,000 evaluations)

- Feasible proposals: 1385 / 3000 (0.4617)
- Final archive size: 75 (capacity 100); runtime 0.250 s
- Archived ranges: f1 [0.4515, 0.8181], f2 [0.0568, 0.3719], f3 [0.0977, 0.3327]

## Shared interfaces

- R1's own MOPSO with R2's archive and constraints: identical to R1's run (1063 feasible proposals, 56 archive points, same coordinates and velocities).
- Uniform-sampling probe (interface contract only; the Random Search baseline is R3's):

```text
                                             check  evaluations  feasible  archive_size identical_to_r1
R1 MOPSO on R2 archive vs R1 MOPSO (seed 0, 3,000)         3000      1063            56            True
    Uniform-sampling interface probe (seed 0, 300)          300       159            10             NaN
    Uniform-sampling interface probe (seed 1, 300)          300       162            20             NaN
    Uniform-sampling interface probe (seed 2, 300)          300       172            18             NaN
```

## Archive verification

```text
                                                    scenario  offered  archive_size  duplicates_or_dominated  infeasible  pruned
              4 copies of one feasible layout + 1 infeasible        5             1                        3           1       0
              Empty archive: leader = least-violation member        0             0                        0           0       0
140 synthetic trade-off vectors -> capacity 100 (same as R1)      140           100                        0           0      40
```

## MOGWO seeds 0-4 (separate runs, MOGWO only)

```text
 seed  evaluations  feasible_proposals  feasible_fraction  archive_size  seconds  f1_min  f1_max  f2_min  f2_max  f3_min  f3_max
    0         3000                1385             0.4617            75   0.2496  0.4515  0.8181  0.0568  0.3719  0.0977  0.3327
    1         3000                1430             0.4767            66   0.2431  0.4851  0.9130  0.0803  0.3849  0.0980  0.4034
    2         3000                1226             0.4087            47   0.2319  0.4350  0.8254  0.0680  0.3412  0.1164  0.3776
    3         3000                1430             0.4767            73   0.2328  0.4290  0.7577  0.0610  0.3514  0.1176  0.3546
    4         3000                1478             0.4927            67   0.2455  0.4367  0.8349  0.0676  0.3278  0.1049  0.3999
```

```text
            metric    median     IQR      mean  sample_sd   minimum   maximum
feasible_proposals 1430.0000 45.0000 1389.8000    97.2944 1226.0000 1478.0000
 feasible_fraction    0.4767  0.0150    0.4633     0.0324    0.4087    0.4927
      archive_size   67.0000  7.0000   65.6000    11.0815   47.0000   75.0000
           seconds    0.2431  0.0127    0.2406     0.0079    0.2319    0.2496
            f1_min    0.4367  0.0166    0.4474     0.0226    0.4290    0.4851
            f1_max    0.8254  0.0167    0.8298     0.0554    0.7577    0.9130
            f2_min    0.0676  0.0070    0.0667     0.0089    0.0568    0.0803
            f2_max    0.3514  0.0306    0.3554     0.0230    0.3278    0.3849
            f3_min    0.1049  0.0184    0.1069     0.0096    0.0977    0.1176
            f3_max    0.3776  0.0454    0.3736     0.0301    0.3327    0.4034
```

## Live discussion demonstrations

- Leaders from sparse/extreme archive members: tournament 0.506 vs uniform 0.289.

```text
       scenario  min_separation  min_clearance  archive_points  still_feasible  best_f1  best_f2
         Looser            0.06           0.07              75              75   0.4515   0.0568
     Assignment            0.08           0.09              75              75   0.4515   0.0568
Separation 0.12            0.12           0.09              75              37   0.4515   0.0568
 Clearance 0.14            0.08           0.14              75              29   0.5824   0.0568
   Both tighter            0.12           0.14              75               5   0.5824   0.0568
```

## Executed checks (10)

1. R1 definitions and saved seed-2611 instance loaded; instance equals R1 generator output
2. Shared evaluation ledger returns exactly R1 objective_values
3. R2 violation equals R1 constraint_status bit for bit; 0.08, 0.09, 1e-9 and map edges hold
4. Dominance, crowding and archive pruning equal R1 local rules; duplicates, infeasible and empty fallback handled
5. Deterministic 300-evaluation MOGWO, linear a schedule and infeasible-budget accounting
6. Seed-0 MOGWO: 30 initial wolves plus 99 updates, archive passes R1 check_front and R2 validation
7. R1's own MOPSO on R2's archive and constraints is identical to R1's run; Random Search interface contract holds
8. Live leader and constraint modifications leave the stored MOGWO run unchanged
9. MOGWO seeds 0-4 use separate budgets and archives and leave the seed-0 run unchanged
10. R1 files, R1 data fingerprint and global random state unchanged; all R2 figures decode

## Limits

One synthetic normalized instance. Seeds 0-4 describe MOGWO seed variability only; cross-algorithm comparison, Hypervolume and the decision/stress analysis are R3's responsibility.
