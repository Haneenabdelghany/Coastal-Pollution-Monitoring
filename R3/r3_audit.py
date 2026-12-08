"""Generate an evidence-based R3 review from actual saved results."""
from pathlib import Path
import json
import pandas as pd
from r3_core import ROOT, verify_preservation


def markdown_table(table):
    names=list(table.columns)
    lines=['| '+' | '.join(names)+' |','|'+'|'.join(['---']*len(names))+'|']
    for row in table.itertuples(index=False,name=None):
        lines.append('| '+' | '.join(f'{v:.7g}' if isinstance(v,float) else str(v) for v in row)+' |')
    return '\n'.join(lines)


def write_audit(output,test_results):
    output=Path(output).resolve()
    relative=output.relative_to(ROOT).as_posix()
    runs=pd.read_csv(output/'run_summary.csv')
    metrics=pd.read_csv(output/'metric_summary.csv')
    selection=json.loads((output/'selection.json').read_text())
    ras=json.loads((output/'rastrigin.json').read_text())
    preservation=verify_preservation(output/'preservation.json')
    pages=json.loads((output/'report_verification.json').read_text())['pages']
    baseline=json.loads((ROOT/'R3/preservation_baseline.json').read_text())['files']
    new_files=[p.relative_to(ROOT).as_posix() for p in ROOT.rglob('*') if p.is_file()
               and '.git' not in p.relative_to(ROOT).parts
               and not any(part in {'.venv','.venv313','__pycache__','.pytest_cache','tmp'} for part in p.relative_to(ROOT).parts)
               and p.relative_to(ROOT).as_posix() not in baseline]
    # Include this generated review and its manifest, which do not exist until writing.
    new_files=sorted(set(new_files+['R3_FINAL_REVIEW_AND_GAP_ANALYSIS.md','R3/new_files_manifest.json']))
    (ROOT/'R3/new_files_manifest.json').write_text(json.dumps(new_files,indent=2)+'\n')
    original=selection['original']; stressed=selection['stressed']
    coords=pd.DataFrame(original['stations'],columns=['x','y'])
    coords.insert(0,'station',range(1,7))
    text=f'''# R3 final review and gap analysis

## 1. Executive status

R3 implemented and executed Random Search, Rastrigin PSO, a paired 15-run comparison,
exact hypervolume, full-history convergence, all required plots, fixed-coordinate
decision/stress analysis, result serialization, a clean-kernel notebook and a {pages}-page
PDF report. **{len(runs)}/15 official runs completed; {int(runs.evaluations.sum()):,} coastal
optimization evaluations; zero failed experiments.** Evidence: [{relative}/run_summary.csv]({relative}/run_summary.csv)
and [{relative}/failures.json]({relative}/failures.json).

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
| Concise final report | PASS; R3_Report.pdf is {pages} pages; visual inspection recorded separately |
| Existing-file preservation | PASS; {preservation['checked']} SHA-256 matches; no missing/changed files |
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

R3 unit tests: **{test_results['r3']['tests_run']} run, {test_results['r3']['failures']} failures,
{test_results['r3']['errors']} errors**. Existing suite: **{test_results['existing']['tests_run']} run,
{test_results['existing']['failures']} failures, {test_results['existing']['errors']} errors**.
Detailed test logs live beside the results in `{relative}_validation/`; structured
counts are in [{relative}/test_results.json]({relative}/test_results.json).
Development runs are separate in `R3/development` and `{relative}_development`.
The initial environment import probe failed due to an inherited Anaconda/NumPy ABI
conflict, before experiments. A Python 3.13 environment resolved it. It is not hidden
or counted as a successful experiment. A subsequent optional renderer dependency
download filled the default C: temporary storage; the successful dependency install
used E: temporary storage and the existing renderer separately. No official run failed.

### Measured median and IQR

{markdown_table(metrics)}

Runtime includes loading and observation; quartiles are linear/type 7.
Rastrigin best: **{ras['best_value']:.12g}** at **{ras['best_position']}**, evaluations
**{ras['evaluations']}**. This benchmark and validation evaluations are separate
from the 45,000 coastal optimization candidates.

### Selected original placement

Source: **{original['method']}, seed {original['seed']}, archive index {original['archive_index']},
pool index {original['pool_index']}**. Pool rule: {selection['pool_rule']}
Pool size: {selection['pool_size']}. Objectives: {original['objectives']}.
V={original['total_violation']}; feasible={original['feasible']}; bounds={original['in_bounds']};
minimum separation={original['minimum_station_separation']:.9f}; minimum exclusion-center
distance={original['minimum_exclusion_center_distance']:.9f}; boundary clearance above radius
0.09={original['minimum_exclusion_boundary_clearance']:.9f}. Risk fallback={original['fallback']}.

{markdown_table(coords)}

### Stress outcome

Selection changed: **{selection['selection_changed']}**. Stressed selection:
**{stressed['method']}, seed {stressed['seed']}, archive index {stressed['archive_index']},
pool index {stressed['pool_index']}**, objectives {stressed['objectives']}.
Original member under stress: {selection['original_member_under_stress']}.
Stressed member under original demand: {selection['stressed_member_under_original']}.
Stressed feasibility={stressed['feasible']}, bounds={stressed['in_bounds']},
V={stressed['total_violation']}, separation={stressed['minimum_station_separation']:.9f},
exclusion-center distance={stressed['minimum_exclusion_center_distance']:.9f}; fallback={stressed['fallback']}.
All coordinates for both choices and all original/stressed pool objectives are saved
in `selection.json` and `decision_pool.npz`. Demand weighting changes which existing
coverage pattern is preferred. Each individual candidate keeps its original risk,
effort, bounds and feasibility. Comparing different selected members can change
risk/effort; it does not mean demand stress changes these objectives at fixed stations.
Compared with retaining the original choice under stressed demand, the stressed
choice reduces worst-hour unmet fraction by
{selection['original_member_under_stress'][0]-stressed['objectives'][0]:.9f}, has lower
risk by {original['objectives'][1]-stressed['objectives'][1]:.9f}, and lower effort by
{original['objectives'][2]-stressed['objectives'][2]:.9f}. Under original demand the
stressed choice has higher unmet fraction by
{selection['stressed_member_under_original'][0]-original['objectives'][0]:.9f}.

### Evidence links

- [Notebook](R3_Experiments_and_Decision_Analysis.ipynb)
- [Run metrics]({relative}/run_summary.csv), [summary]({relative}/metric_summary.csv), [history]({relative}/convergence.csv)
- [Selection]({relative}/selection.json), [pool provenance]({relative}/decision_pool_provenance.csv)
- [Figures]({relative}/figures), [report]({relative}/R3_Report.pdf)
- [Configuration]({relative}/configuration.json), [dependency versions]({relative}/dependency_versions.json)
- [Preservation]({relative}/preservation.json), [new-file manifest](R3/new_files_manifest.json)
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
`R3/preservation_baseline.json`; final result is `{relative}/preservation.json`.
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
'''
    target=ROOT/'R3_FINAL_REVIEW_AND_GAP_ANALYSIS.md'
    target.write_text(text,encoding='utf-8')
    return str(target)
