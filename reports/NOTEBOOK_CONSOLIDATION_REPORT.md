# Notebook consolidation report

## Result

`Coastal_Pollution_Monitoring_Integrated.ipynb` is the canonical executable notebook. It combines the two audited workflows into an overview plus 12 numbered sections: environment, dataset, objectives, constraints, R1 MOPSO, R2 shared infrastructure, R2 MOGWO, integration verification, reproducibility experiments, results, XOF analysis, and discussion/conclusion. R1 and R2 algorithms and evidence remain separate; no R3 baseline or comparative study was added.

The notebook loads the saved seed-2611 NPZ without rewriting it, checks fingerprint `12179e82c221690619a34c25df61913234e1725d04d2f81b6f31dc1cfdd5a0d4`, and compares R1 and R2 seed-0 and seeds-0-to-4 metrics and archive coordinates with snapshots of the working-tree CSVs. Runtime is intentionally excluded from equality checks. The R1 bridge parses the integrated notebook.

## Baseline provenance and independent verification

The authoritative baseline is the following committed Git evidence at
`0e7a47e50ccbead1d89a9ee7712c6ddc1e558f7e`, which includes the newest remote R2
integration. These files are inputs to the notebook's baseline assertions:

- `results/csv/r1_mopso_run.csv`
- `results/csv/r1_mopso_archive.csv`
- `results/csv/r1_reproducibility_runs.csv`
- `results/csv/r1_reproducibility_archives.csv`
- `results/csv/r2_mogwo_run.csv`
- `results/csv/r2_mogwo_progress.csv`
- `results/csv/r2_mogwo_archive.csv`
- `results/csv/r2_reproducibility_runs.csv`
- `results/csv/r2_reproducibility_archives.csv`

The notebook itself does not invoke Git. It snapshots these paths from the
working tree before generating outputs; uncommitted changes to those files would
therefore change what the notebook compares against. A normal full run then
overwrites the CSVs at those paths and refreshes other results and reports. The
notebook and README warn about this; execute in a disposable copy when preserving
the current evidence matters.

To compare the regenerated CSVs in a disposable copy independently with the
committed blobs, run the following from the original repository after executing
the notebook in that copy. Set the example path to the copy's `results/csv`
directory. This optional verification requires Git, but notebook execution does not.

```powershell
$env:COASTAL_AUDIT_RESULTS = 'C:\path\to\disposable-copy\results\csv'
@'
import io
import os
from pathlib import Path
import subprocess

import pandas as pd

reference = '0e7a47e50ccbead1d89a9ee7712c6ddc1e558f7e'
results = Path(os.environ['COASTAL_AUDIT_RESULTS'])
names = [
    'r1_mopso_run.csv', 'r1_mopso_archive.csv',
    'r1_reproducibility_runs.csv', 'r1_reproducibility_archives.csv',
    'r2_mogwo_run.csv', 'r2_mogwo_progress.csv', 'r2_mogwo_archive.csv',
    'r2_reproducibility_runs.csv', 'r2_reproducibility_archives.csv',
]
for name in names:
    blob = subprocess.check_output(['git', 'show', f'{reference}:results/csv/{name}'])
    expected = pd.read_csv(io.BytesIO(blob)).drop(columns=['seconds'], errors='ignore')
    actual = pd.read_csv(results / name).drop(columns=['seconds'], errors='ignore')
    pd.testing.assert_frame_equal(actual, expected, check_dtype=False,
                                  check_exact=False, rtol=0, atol=1e-12)
    print('PASS:', name)
'@ | python -
```

The comparison preserves row and column order, checks all non-runtime values,
and uses absolute tolerance `1e-12`; timing is intentionally excluded.

## Source-cell mapping

All 60 original cells are represented. Source-cell numbers below are zero-based, matching the original notebooks.

### R1: `Coastal_Pollution_Monitoring_R1.ipynb` (37 cells)

| Cell | Original content | Integrated section |
|---:|---|---|
| 0 | Project overview | Overview |
| 1 | Environment and execution notes | Overview, §1 |
| 2 | Imports, settings, paths and helpers | §1 |
| 3 | Dataset description | §2 |
| 4 | Dataset model, generator and validation | §2; saved-data loader replaces notebook-time regeneration |
| 5 | Data visualization description | §2 |
| 6 | Data visualizations | §2 |
| 7 | Mathematical formulation | §3 |
| 8 | Objective functions and checks | §3 |
| 9 | Constraint formulation | §4 |
| 10 | R1 constraint implementation and checks | §4 |
| 11 | Local MOPSO support description | §5 |
| 12 | Local MOPSO support types and helpers | §5 |
| 13 | MOPSO implementation description | §5 |
| 14 | MOPSO implementation and seed-0 run | §5; adds baseline comparison |
| 15 | Seed-0 demonstration description | §5 |
| 16 | Seed-0 demonstration | §5 |
| 17 | Two-dimensional objective slice description | §5 |
| 18 | Objective-slice visualization | §5 |
| 19 | R1 discussion and live modification description | §12 |
| 20 | R1 live modification | §12 |
| 21 | Station-level attribution description | §11 |
| 22 | Layout explanation and attribution | §11 |
| 23 | Immediate-outage description | §11 |
| 24 | Outage analysis | §11 |
| 25 | Relocation and local-slope description | §11 |
| 26 | Relocation and sensitivity analysis | §11 |
| 27 | XOF invariance-check description | §11 |
| 28 | State digest and XOF analysis | §5 helper and §11 analysis |
| 29 | XOF visualization description | §11 |
| 30 | XOF visualizations | §11 |
| 31 | Mathematical traceability | §12 |
| 32 | XOF execution and invariance checks | §11 |
| 33 | Reproducibility-study description | §9 |
| 34 | MOPSO seeds 0–4 | §9; adds committed-baseline comparisons |
| 35 | R1 conclusions and limitations | §12 |
| 36 | Final R1 validation and report generation | §12 |

### R2: `Coastal_Pollution_Monitoring_R2.ipynb` (23 cells)

| Cell | Original content | Integrated section |
|---:|---|---|
| 0 | R2 overview | Overview |
| 1 | R1/R2 ownership and scope | Overview, §§1, 4, 8 |
| 2 | Imports, paths, aliases, checks and file snapshots | §§1, 4, 6, 8–10; split across setup and R2 validation points |
| 3 | Reuse of R1 objectives | §3 |
| 4 | Shared-ledger objective equivalence | §8 |
| 5 | Feasibility and constraint formulation | §4 |
| 6 | R2 constraint checks | §4 |
| 7 | Constraint visualization | §4 |
| 8 | Shared archive and dominance description | §6 |
| 9 | Archive mechanics checks | §6 |
| 10 | Archive visualization | §6 |
| 11 | MOGWO method description | §7 |
| 12 | MOGWO seed-0 run and validation | §7; adds baseline comparison |
| 13 | MOGWO demonstration description | §7 |
| 14 | MOGWO visualizations | §7 |
| 15 | Shared-interface description | §8 |
| 16 | R1 MOPSO/shared-archive and interface checks | §8 |
| 17 | R2 live-modification description | §7 |
| 18 | R2 live demonstrations | §7 |
| 19 | MOGWO reproducibility description | §9 |
| 20 | MOGWO seeds 0–4 | §9; adds committed-baseline comparisons |
| 21 | R2 validation, conclusions and limitations | §10 |
| 22 | Final R2 validation and results report generation | §10 |

The existing small uniform-sampling interface probe remains only as an R2 contract check; it is not an R3 baseline or comparative experiment. The integrated notebook uses explicit R2 aliases and distinct R1/R2 check lists to avoid global-name collisions.

## Corrective changes

- The bridge and notebook now explain how to restore a missing saved dataset;
  neither regenerates or overwrites it.
- Corrected the R1 data description, R2 constraint ownership, R1/R2 scope,
  and the descriptions of R1 output writes during the full integrated run.
- The notebook warns before it overwrites baseline CSVs. Its shared-interface
  comparison uses the R1 baseline snapshot taken before output generation.
- Clarified that notebook comparisons use working-tree snapshots and documented
  the independent committed-blob procedure above.

## Final regression verification

The following checks were run after the corrections:

| Check | Result |
|---|---|
| `git diff --check` | PASS |
| Notebook format and isolated clean-kernel execution | PASS; nbformat 4, all 36 code cells executed without errors, with both standalone notebooks absent |
| Saved outputs | PASS; 30 code cells emitted outputs and six were intentionally silent in the clean run; all 15 embedded PNGs decoded |
| Unit tests | PASS; 29 tests, including all 28 existing tests and one new missing-dataset test |
| Notebook validation records | PASS; 16 R1 and 13 R2 checks |
| Committed baselines | PASS; all nine regenerated CSVs above matched the Git blobs at absolute tolerance `1e-12`, excluding `seconds` |
| Dataset | PASS; fingerprint `12179e82c221690619a34c25df61913234e1725d04d2f81b6f31dc1cfdd5a0d4`; file SHA-256 `e2f317312d73c5e4b219dd412005d7c866818b3fca7b55f47e3cd00f698f3e4d` |
| Parameters and implementation | PASS; 22 common R1 definitions, including all 17 bridge definitions and R1 settings, matched the originals; six R2 modules matched remote commit `86137785be97a8f835c7ea78bfdc546aa4366aec` |
| Evidence preservation | PASS; all 50 existing files under `data`, `results`, and `docs` were unchanged during isolated execution |

Each seed used exactly 3,000 evaluations. Feasible proposals and archive sizes
matched the committed evidence:

| Seed | R1 feasible / archive | R2 feasible / archive |
|---:|---:|---:|
| 0 | 1063 / 56 | 1385 / 75 |
| 1 | 1199 / 68 | 1430 / 66 |
| 2 | 1107 / 67 | 1226 / 47 |
| 3 | 1265 / 62 | 1430 / 73 |
| 4 | 1121 / 58 | 1478 / 67 |

The six silent cells are `r1-state-digest-helper`, `r2-r1-snapshot`,
`r2-pre-repro-snapshot`, `r1-22`, `r1-24`, and `r1-26`; they define functions
or capture state and do not produce output. The Git-filtered working-tree
baseline blobs matched the reference before execution; four R1 CSVs had CRLF
working-tree line endings while their committed blobs used LF.

## Diff review and staging selection

The tracked text diff, deleted notebook sources, and all untracked files were
reviewed. All 60 original source cells remain mapped in the integrated notebook.
The historical figure is moved without changing its bytes, so it remains
available without interfering with R2's exact active-figure check. The original
committed notebook blobs remain in `safety/notebook-consolidation-20261208` at
`0e7a47e50ccbead1d89a9ee7712c6ddc1e558f7e`.

The exact paths selected for staging are:

```text
A  Coastal_Pollution_Monitoring_Integrated.ipynb
D  Coastal_Pollution_Monitoring_R1.ipynb
D  Coastal_Pollution_Monitoring_R2.ipynb
M  README.md
M  docs/r2_discussion.md
M  docs/r2_documentation.md
M  docs/r2_results.md
M  src/coastal_monitoring/r1_bridge.py
M  tests/test_r2_mogwo_and_interfaces.py
A  reports/NOTEBOOK_CONSOLIDATION_REPORT.md
D  results/figures/r2_archive_pruning_and_fallback.png
A  results/archive/figures/r2_archive_pruning_and_fallback.png
```

`docs/R1_Integration_Verification_Report.md` and
`reports/REPOSITORY_AUDIT_AND_DEDUPLICATION_REPORT.md` are pre-existing local
historical reports; they were preserved but excluded from this commit. No
environment, cache, dataset change, or regenerated result file was selected.

## Commit and remote verification

The user selected a single commit. A commit cannot contain its own final hash or
a later push result without changing that hash, so the exact commit hash, push
result, and remote `main` verification are reported separately after pushing.
The pre-commit remote `main` was `86137785be97a8f835c7ea78bfdc546aa4366aec`,
an ancestor of the local pre-commit HEAD.
