# Coastal Pollution Monitoring: execution results

Team S2-03 | Seed 2611 | Normalized simulation units

## Protocol
Three methods, five seeds each, 3,000 evaluations per run (45,000 total). All methods share the same dataset, constraints, objective equations and archive cap 100. The swarms have identical initial positions per seed. Final HV reference: [1.1,1.1,1.1].

## Median and IQR over five seeds

```text
               HV_median    HV_IQR  feasible_fraction_median  feasible_fraction_IQR  archive_size_median  archive_size_IQR  seconds_median  seconds_IQR
method
MOPSO           0.568971  0.024732                  0.612000               0.012667                 55.0               8.0        0.139406     0.011259
MOGWO           0.619252  0.029893                  0.416000               0.038667                 45.0               9.0        0.262024     0.008502
Random Search   0.558930  0.005754                  0.543667               0.007333                 34.0               9.0        0.060419     0.003960
```

Highest median final HV: **MOGWO**.
Highest median feasible fraction: **MOPSO**.
Largest median archive (descriptive): **MOPSO**.
Lowest median measured runtime: **Random Search**.

## Pareto interpretation
Objectives compete: covering remote sampling points can require more deployment effort or expose a station to a hazardous location. Pairwise projections omit the third objective. No weighted-sum ranking or claim of global optimality is made.

## Risk-cap operating decision
Cap met: True. Selected objective vector: f1=0.428830, f2=0.300101, f3=0.242811. Source: MOGWO, seed 3. Unique pooled qualifying points: 676/701.
The minimum-f1 pooled point has risk 0.300101; it already meets the cap.

## Fixed-coordinate demand stress
D[8:12,0:10] multiplied by 1.5. The original selected point changes f1 by +0.000000. Reselection changes the chosen frozen archive point: False. Stress-reselected f1=0.428830. Exposure, effort and feasibility are unchanged for every original archived point. Normalized unmet fractions can either rise or fall depending on coverage of the stressed subset.

The worst unmet-demand hour is 4 before stress and 4 after stress. This hour is outside the stressed interval; changed hourly fractions remain below the unchanged worst-hour value.

## Sanity check and validation
Rastrigin PSO used exactly 1,500 evaluations; best F=2.966943938e-05. Dataset dimensions, exact regeneration, saved arrays, objective calculations, bilinear interpolation, constraint boundaries, feasibility-first dominance, crowding, duplicates, capacity, empty-archive fallback, deterministic swarm smoke runs, analytic HV and exact main budgets were asserted.

## Limitations and future work
One synthetic instance and five seeds do not establish statistical superiority or real-world safety. Coverage is a Gaussian nearest-station proxy with no capacity or travel model. Risk is simulated and static. Runtime includes shared convergence-metric overhead. Capped archives may discard useful points. Before official submission, resolve the requested velocity clip [-2,2] versus workbook [-0.2,0.2]; rerun all experiments if the limit changes. Future work should use calibrated coastal data, multiple instances, uncertainty analysis, station capacity and route-aware deployment.

## Team integration
R2 and R3 sections are implemented and integration-ready, not empty placeholders. Members must review owned sections, perform their live demonstrations, and provide their own truthful contribution summaries (maximum 150 words each).
