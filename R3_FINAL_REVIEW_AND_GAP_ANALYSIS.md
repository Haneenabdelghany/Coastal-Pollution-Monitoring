# R3 final review and gap analysis

## 1. Executive status

R3 implemented and executed Random Search, Rastrigin PSO, a paired 15-run comparison,
exact hypervolume, full-history convergence, all required plots, fixed-coordinate
decision/stress analysis, result serialization, a clean-kernel notebook and a 4-page
PDF report. **15/15 official runs completed; 45,000 coastal
optimization evaluations; zero failed experiments.** Evidence: [R3/official/run_summary.csv](R3/official/run_summary.csv)
and [R3/official/failures.json](R3/official/failures.json).

The full experimental protocol is valid against the supplied user contract using
the explicitly documented R3 RNG/observer adapter. Existing source files and
optimizer code objects are preserved. The original course workbook and the named
master specification, handoff and agent prompt are absent; exact rubric equivalence
cannot be independently certified. No mandatory R3 computation remains blocked.

## 2. R1 review

The canonical notebook is `Coastal_Pollution_Monitoring_Integrated.ipynb`.
Cell numbers below are **one-based**, with IDs to remove ambiguity.

| Source | What exists / finding | Evidence |
|---|---|---|
| Cell 3, `shared-setup`, R1Settings | data seed 2611; 6 stations; population 30; archive 100; w=.7,c1=c2=1.5,vmax=.2 | inspected definitions; adapter delegates these unchanged |
| Cell 6, `r1-04`, CoastalData/create_coastal_data | saved 30x2 points,24x30 D,40-axis/40x40 risk; read-only data; seed verification | bridge verify; existing foundation tests |
| Cell 11, `r1-08`, objective_values | correctly uses worst-hour max; exposure via (axis,axis) bilinear interpolation; effort /(6 sqrt(2)) | R3 tests 17-18 independently reconstruct equations and four interpolation weights |
| Cell 15, `r1-10`, constraint_status | correct on bounded inputs; also adds boundary penalty to V | R3 tests 19-20; see F01 |
| Cell 24, `r1-14`, EvaluationLedger/optimize_particles | exact 30+99x30 budget; infeasible proposals counted; strict Pareto/feasibility memory; .2 velocity clip | full ledgers: 100 calls/run; R3 test 14 reproduces unadapted archive and velocity exactly |
| `results/figures/r1_data_modalities.png` | sampling points over risk and 24-hour demand already exist | decoded and displayed unchanged in R3 notebook |
| `results/figures/r1_objective_slice.png` | documented two-coordinate objective slice already exists | existing source cell `r1-18`, decoded and displayed unchanged |

The AST bridge in `src/coastal_monitoring/r1_bridge.py` loads only named definitions
and SETTINGS, initializes COAST from the existing NPZ and verifies it against R1's
generator. R3 does not execute embedded R1 experiments or save the original notebook.
There is no confirmed in-domain formula or MOPSO defect in the executed review.
Limits: only seed is exposed for initialization; native progress lacks full history.
Both limitations are handled externally and recorded below.

## 3. R2 review

| Source/function | Review | Evidence |
|---|---|---|
| `constraints.py:evaluate_constraints`, `constraint_status` | finite shape checks, bounds, pairwise .08, exclusion .09, tolerance 1e-9; boundary V difference outside bounds | R3 19-20; existing constraint tests |
| `pareto.py:feasibility_first_compare`, `dominates` | feasibility-first, lower V when infeasible, strict Pareto when feasible | R3 22 and existing tests |
| `pareto.py:crowding_distance` | range-normalized, constant axes skipped, extremes infinite | R3 21-22 and existing tests |
| `archive.py:ExternalArchive.update/admit/validate` | feasible, exact-objective uniqueness, paired locations/objectives, ND, capacity 100, smallest crowding pruned with seeded ties | every final archive validated against R1 objective values; R3 21; existing tests |
| `archive.py:guide/select_leaders/_tournament` | crowding tournaments; distinct 3 when possible; least-V fallback when empty | R3 21 and existing tests |
| `shared_interfaces.py:EvaluationLedger.score` | all candidates count; budget overruns rejected; calls R1 objectives | R3 1-2; retained per-candidate ledgers |
| `mogwo.py:run_mogwo`, `wolf_update`, `a_schedule` | 30 wolves, 3 leaders, a=2..0, clip [0,1], 30+99x30 evaluations | 100 batches per run; existing a-schedule tests; R3 15 reproduces unadapted final population/front |

No confirmed bounded-domain archive, leader, crowding or MOGWO defect was found.
`feasibility_first_compare` accepts objectives and V, not coordinates; callers must
check bounds upstream, as the actual ledger/archive path does. Native progress
contains per-generation diagnostics, not candidate history; the R3 observer retains
every actual score call without extra algorithm evaluations.

## 4. Whole-project checklist

| Requirement | Status / evidence |
|---|---|
| Fixed data and objective formulas | PASS; generator/digest check, independent R3 17-18 |
| Bounds, constraints, shared archive | PASS for all observed bounded candidates; F01 records out-of-domain semantic difference |
| Existing MOPSO / MOGWO reused | PASS; original code objects with local dependency injection, no copied update implementation |
| Independent initialization/internal streams; paired starts | PASS; observed first 30 rows and hashes match across each swarm pair |
| Exactly 15 runs, 3,000 evaluations each | PASS; run_summary, raw NPZ, completion.json |
| Uniform Random Search baseline | PASS; shared ledger/archive; 3,000 uniform proposals, infeasible counts retained |
| Rastrigin | PASS; 30 initial +49 updates, exactly 1,500 evaluations, actual best and surface |
| Four per-run metrics, median/IQR | PASS; run_summary.csv, metric_summary.csv; linear quartiles |
| Final HV from capacity-limited archive | PASS; reconstructed on reopen; hand examples + independent inclusion-exclusion |
| Ten cumulative unpruned history checkpoints | PASS; 150 rows in convergence.csv; monotonicity and final historical >= final archive HV |
| Required figures | PASS; four new PNGs; existing R1 modalities and slice reused |
| Decision and exact official stress | PASS; same original pool, 40 demand entries scaled, no coordinate movement / optimization |
| Raw results, provenance, versions | PASS; per-run NPZ/CSV, pool NPZ/provenance, configuration/dependency_versions |
| Notebook clean-kernel execution | R3 notebook executes top to bottom; execute_notebook.py verifies counts and no error outputs before saving |
| Concise final report | PASS; R3_Report.pdf is 4 pages; visual inspection recorded separately |
| Existing-file preservation | PASS; 67 SHA-256 matches; no missing/changed files |
| Course-specific rubric / individual attestation | External check; workbook absent, personal contribution must be truthful |

## 5. Findings table

| Finding ID | Component | Requirement | Evidence | Impact | Severity | Suggested owner | Recommended fix |
|---|---|---|---|---|---|---|---|
| F01 - Confirmed defect (off-domain contract discrepancy) | R1/R2 constraints | V is pair/exclusion deficits, bounds checked separately | `evaluate_constraints` adds boundary deficit; R3 test 20 input ends in (1.1,.5) with separated stations: supplied geometric V=0, actual V=0.1; bounds false | No impact on these bounded/clipped runs; changes infeasible ranking if an external caller supplies out-of-bounds points | Low for this study | R1/R2 | Owners clarify boundary-penalty convention against workbook; keep separate bound flag/penalty if exact V contract required; R3 did not edit it |
| F02 - Integration limitation, resolved for R3 | Optimizer API | independent paired initialization | seed-only `optimize_particles` and `run_mogwo`; no initial_positions or generator argument | Thin RNG facade needed; R3 results deliberately differ from old coupled-stream seed study | Medium | R1/R2 | Optional future explicit initial_positions/internal_rng parameters; retain current R3 adapter for reproducibility |
| F03 - Integration limitation, resolved for R3 | Optimizer histories | cumulative feasible ND HV | native progress only extrema/counts; no full objective observations | Native CSVs cannot reconstruct official historical HV; R3 ledger observer retains complete actual history | Medium | R1/R2 | Optional evaluation callback/ledger factory hook |
| F04 - Missing requirement (verification source unavailable) | Specification provenance | compare to original official workbook if available | no XLSX or named master/handoff/agent documents in 67-file baseline | Supplied mathematical contract verified; independent rubric certification unavailable | Medium | Team | Obtain original workbook for final rubric review; do not infer missing instructions from prior audit claims |
| F05 - Optional improvement | Timing | interpretable runtime comparison | observer+loader included; private namespace setup differs between methods | Reported wall time is valid but cannot isolate update speed | Low | R3 | Profile separate setup/iteration time if making speed claims; current report makes none |
| F06 - Unverified assumption | Course submission | truthful individual contribution / full team format | README and prior audits request personal statements; actual course rubric absent | Automated experiment completion does not certify authorship or oral readiness | External | Each student | Write/review personal statement and rehearse; no grade claim |
| F07 - Confirmed documentation defect | Existing PDF evidence | executable current paths | `docs/r1_r2_integration_evidence.pdf` still names removed standalone R1/R2 notebooks and 28 tests; repository now has the integrated notebook and 29 existing tests | Old reproduction command cannot run as printed; current README and consolidation report give correct paths | Low | R1/R2 | Refresh historical PDF or clearly label it historical; preserve this original during R3 work |

## 6. Actual results

R3 unit tests: **24 run, 0 failures,
0 errors**. Existing suite: **29 run,
0 failures, 0 errors**.
Detailed test logs live beside the results in `R3/official_validation/`; structured
counts are in [R3/official/test_results.json](R3/official/test_results.json).
Development runs are separate in `R3/development` and `R3/official_development`.
The initial environment import probe failed due to an inherited Anaconda/NumPy ABI
conflict, before experiments. A Python 3.13 environment resolved it. It is not hidden
or counted as a successful experiment. A subsequent optional renderer dependency
download filled the default C: temporary storage; the successful dependency install
used E: temporary storage and the existing renderer separately. No official run failed.

### Measured median and IQR

| method | metric | median | q1 | q3 | iqr |
|---|---|---|---|---|---|
| MOPSO | archive_size | 54 | 43 | 61 | 18 |
| MOPSO | final_hv | 0.636298 | 0.5991726 | 0.6431201 | 0.04394751 |
| MOPSO | feasible_fraction | 0.414 | 0.412 | 0.4346667 | 0.02266667 |
| MOPSO | seconds | 0.2601819 | 0.2558445 | 0.2793573 | 0.0235128 |
| MOGWO | archive_size | 57 | 49 | 58 | 9 |
| MOGWO | final_hv | 0.5855409 | 0.5779652 | 0.5918916 | 0.01392638 |
| MOGWO | feasible_fraction | 0.4153333 | 0.4086667 | 0.4243333 | 0.01566667 |
| MOGWO | seconds | 0.4458002 | 0.4412374 | 0.4470959 | 0.0058585 |
| Random Search | archive_size | 37 | 32 | 41 | 9 |
| Random Search | final_hv | 0.5570525 | 0.5567419 | 0.5710856 | 0.01434366 |
| Random Search | feasible_fraction | 0.5513333 | 0.5426667 | 0.5516667 | 0.009 |
| Random Search | seconds | 0.1039519 | 0.1019719 | 0.1047466 | 0.0027747 |

Runtime includes loading and observation; quartiles are linear/type 7.
Rastrigin best: **9.90580402274e-05** at **[0.0003433199729338497, 0.0006176052999914059]**, evaluations
**1500**. This benchmark and validation evaluations are separate
from the 45,000 coastal optimization candidates.

### Selected original placement

Source: **MOPSO, seed 0, archive index 68,
pool index 68**. Pool rule: Every final feasible archive member, all 15 runs, no pooling for per-run metrics; duplicates retained with provenance.
Pool size: 722. Objectives: [0.39965309125241255, 0.2866078458897055, 0.22343349657683712].
V=0.0; feasible=True; bounds=True;
minimum separation=0.199604136; minimum exclusion-center
distance=0.092034974; boundary clearance above radius
0.09=0.002034974. Risk fallback=False.

| station | x | y |
|---|---|---|
| 1 | 0.364761 | 0.8797205 |
| 2 | 0.2182569 | 0.460458 |
| 3 | 0.7319211 | 0.1364587 |
| 4 | 0.2151584 | 0.1950642 |
| 5 | 0.7156938 | 0.3354021 |
| 6 | 0.4922204 | 0.4118553 |

### Stress outcome

Selection changed: **True**. Stressed selection:
**MOPSO, seed 2, archive index 26,
pool index 309**, objectives [0.41696381669052446, 0.2517774401834522, 0.21403088409364557].
Original member under stress: [0.41987012702363025, 0.2866078458897055, 0.22343349657683712].
Stressed member under original demand: [0.41696381669052446, 0.2517774401834522, 0.21403088409364557].
Stressed feasibility=True, bounds=True,
V=0.0, separation=0.233536777,
exclusion-center distance=0.149596471; fallback=False.
All coordinates for both choices and all original/stressed pool objectives are saved
in `selection.json` and `decision_pool.npz`. Demand weighting changes which existing
coverage pattern is preferred. Each individual candidate keeps its original risk,
effort, bounds and feasibility. Comparing different selected members can change
risk/effort; it does not mean demand stress changes these objectives at fixed stations.
Compared with retaining the original choice under stressed demand, the stressed
choice reduces worst-hour unmet fraction by
0.002906310, has lower
risk by 0.034830406, and lower effort by
0.009402612. Under original demand the
stressed choice has higher unmet fraction by
0.017310725.

### Evidence links

- [Notebook](R3_Experiments_and_Decision_Analysis.ipynb)
- [Run metrics](R3/official/run_summary.csv), [summary](R3/official/metric_summary.csv), [history](R3/official/convergence.csv)
- [Selection](R3/official/selection.json), [pool provenance](R3/official/decision_pool_provenance.csv)
- [Figures](R3/official/figures), [report](R3/official/R3_Report.pdf)
- [Configuration](R3/official/configuration.json), [dependency versions](R3/official/dependency_versions.json)
- [Preservation](R3/official/preservation.json), [new-file manifest](R3/new_files_manifest.json)
- [Final execution and rendering verification](R3/FINAL_VERIFICATION.json)

## 7. Optional extensions / possible bonus work

Mandatory analysis is complete. Optional, not executed as official measurements:
risk caps 0.25/0.35/0.45; demand multipliers 1.25 and 2; station-level explanations
(R1 XOF already offers a foundation); a cautious paired comparison with n=5 and one
instance. No bonus marks are promised. Additional metrics or statistics must not
replace the required per-run summaries or imply population-level superiority.

## 8. Preservation verification

All **67** existing project files match their initial SHA-256 hashes. Missing: [].
Changed: []. The initial Git status was clean. No R1/R2 source, notebook output,
data, requirements, figure, report or documentation was edited. The baseline is
`R3/preservation_baseline.json`; final result is `R3/official/preservation.json`.
New deliverables are enumerated in `R3/new_files_manifest.json` (local environments,
bytecode and temporary renderer/kernel files are excluded; they are ignored).
No commit, push, history rewrite or visibility change was performed.

## 9. Prioritized next actions

**Must fix for correctness:** no unresolved defect affects these bounded experiments.
R1/R2 should reconcile F01 before using their V API on arbitrary out-of-bounds inputs.

**Must complete for submission:** team review against the original course workbook,
assemble the full team submission and truthful individual contribution statements.
R3 mandatory computational deliverables are complete; inspect this notebook/report
before submission. Push remains prohibited until the user explicitly requests it.

**Optional improvements:** expose clean RNG/initialization/observer hooks, separate
timing setup costs, extend sensitivity analysis, and cautiously assess paired variation.
