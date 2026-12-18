# Submission review and professor discussion guide

Review date: **18 December 2026**. Source: GitHub revision **8330577**, which adds
`Web_App/Coastal_Pollution_Monitoring.html` after the final notebook commit.

## Review outcome

The final notebook and the new dashboard use the same saved scientific study.
The notebook passed another complete clean-kernel execution. The dashboard opened
directly from the packaged HTML in Chrome and its principal views rendered.
No numerical correction to R1, R2, R3 or the dashboard was needed for this package.
All 145 original repository files match the selected GitHub snapshot byte for byte.
The new additions are submission instructions, this review, a web launcher,
verification records and an integrity manifest.

## What we checked

| Check | Result |
|---|---|
| Fresh notebook execution in a separate copy | All 50 code cells completed; zero error outputs |
| Existing scientific cells | All 45 source cells still match the original notebooks exactly |
| Scientific checks | 16 R1 and 13 R2 check groups; 24 R3 + 29 existing unit tests passed |
| Protected inputs | All 81 published input hashes passed |
| Saved notebook figures | All 22 embedded PNG outputs decoded successfully |
| Numerical regression | Every array in all 15 fresh raw-run NPZ files exactly matches the submitted reference study |
| Dashboard instance | Nodes, demand, raster, coordinates and other compared model arrays equal the saved dataset exactly |
| Dashboard run replay | All 45,000 recorded candidate positions, objectives, violations and feasibility flags match after the app's float32 display conversion |
| Dashboard final archives | All 15 final archive memberships match the saved scientific runs |
| Dashboard tables | Run metrics, median/IQR tables and historical convergence records match the saved CSVs |
| Fixed decision pool | All 722 layouts and their baseline objectives match exactly |
| Browser model calculations | Recomputed all 722 baseline layouts and all four demand levels; maximum absolute objective difference was 4.45e-16 or less |
| Optional decision sensitivity | All 12 scenario selections agree with the recorded sensitivity study |
| Decision fallback | An unattainable risk cap correctly activates the minimum-risk fallback in the model check |
| Rastrigin | Full-precision reported history and final values match; animated positions match a regenerated trace within 0.0000005 |
| Sandbox smoke checks | All three methods respect a 200-candidate test budget, remain bounded and repeat deterministically for the same settings |
| Offline packaging | Embedded data/assets, 38 module imports and licences present; no external initial resource tags found |

These checks have different scopes. The 53 unit tests belong to the existing
scientific suite. The dashboard consistency checks and browser observations are
additional checks, not extra unit tests added to that count.

Evidence:

- [Fresh notebook execution](notebook_execution_2026-12-18.json)
- [Dashboard numerical consistency](dashboard_consistency.json)
- [Observed browser checks and limits](browser_smoke_review.json)
- [Repeatable consistency checker](review_submission.py)

To repeat the dashboard consistency checker, use the R3 Python environment and
install Node.js separately if it is not available. From the extracted root:

```powershell
R3/.venv313/Scripts/python.exe -B Submission_Review/review_submission.py
```

Node.js is required only for repeating these JavaScript model checks. It is not
required to open the app or run the scientific notebook.

## What the app adds

The dashboard is an interactive explanation layer over the completed project:

- A story about swarm behaviour, explicitly using an invented coast and synthetic data.
- A map for station movement, hourly demand and outage exploration.
- Saved official run replay, including candidates, leaders, archives and progression.
- A separately labelled browser sandbox with adjustable method settings.
- A decision view for the risk cap and morning-demand stress.
- Official comparative charts and a separate Rastrigin demonstration.

The notebook remains the complete mathematical and scientific discussion document.
The app helps demonstrate it. Both files are included, with their supporting files.

## A suggested discussion route

Adapt this route to the professor's actual time limit. The optional story lasts
about seven minutes according to the app, so use **Go straight to the tools** for
a shorter technical discussion.

1. **Problem and data:** six stations, 30 sampling points, 24 hours and a synthetic
   risk map. Coordinates and objectives are normalized, not real field measurements.
2. **Three goals:** minimize worst-hour unmet demand, station risk and deployment
   effort. Show the notebook equations and the app's Map view.
3. **Constraints and Pareto archive:** explain separation, excluded regions,
   feasibility first and why there is a set of trade-offs rather than one score.
4. **MOPSO versus MOGWO:** use an official Swarm replay. MOPSO uses speed and memory;
   MOGWO combines proposals from three archive leaders.
5. **Fair comparison:** three methods, five seeds, 3,000 candidates per run and
   45,000 coastal optimization evaluations. Final median hypervolume is approximately
   0.636298 for MOPSO, 0.585541 for MOGWO and 0.557052 for Random Search.
6. **Decision and required stress:** baseline cap 0.35 selects MOPSO seed 0,
   archive index 68. At 1.5x demand on `D[8:12,0:10]`, the fixed-pool choice switches
   to MOPSO seed 2, archive index 26. The stressed selected f1 is approximately
   0.416964; stations are rescored, not reoptimized.
7. **Additional work:** show one XOF station explanation from the notebook, then
   the 12-scenario risk/demand sensitivity. There are zero added optimizer evaluations;
   the three scaled pools add 2,166 postprocessing candidate evaluations.
8. **Limits:** five seeds on one synthetic instance support observations about this
   study, not general proof that MOPSO always wins or that a chosen layout is globally optimal.

## Bonus / additional sections

Both are retained in the FINAL notebook:

- **Extension A: XOF** — station contribution, outage and local relocation explanations.
- **Extension B: decision sensitivity** — three risk caps by four demand levels,
  with a table, figure, provenance and checked selections.

The required 1.5x demand stress test is core work. Bonus marks still depend on the
actual rubric, which was not available for this review.

## Remaining limits and practical notes

1. **WebGL2:** the 3D app needs a compatible browser/device. The scientific notebook
   and saved figures provide an alternative for presenting the results.
2. **Sandbox:** JavaScript uses its own random generator. Its runs are illustrative
   and explicitly separated from the NumPy-based official study. Bounds, repeatability
   and budget smoke checks do not establish full optimizer equivalence.
3. **Display precision:** coastal replays use float32 arrays and Rastrigin animation
   coordinates are rounded to six decimals. Use the full-precision Python NPZ/CSV
   files for numerical claims; small changes in animated coordinates are display effects.
4. **Constraint convention:** the JavaScript constraints check is appropriate to the
   bounded layouts checked here. The historical R1/R2 boundary-penalty convention
   remains documented in the notebook guide; no general out-of-bounds API equivalence
   is claimed.
5. **Data-error help text:** the original app has a fallback message mentioning
   `webapp/serve.py` and `webapp/tools/export_data.py`, neither of which belongs to this
   single-file distribution. Normal offline loading passed. Follow `START_HERE.md`
   for the correct local-server fallback; the original HTML was preserved unchanged.
6. **Browser review scope:** the principal views, official replay progression, sandbox
   initialization and stress preset were observed. The entire seven-minute story/audio,
   every control, every browser and accessibility behaviour were not exhaustively tested.
7. **Report/rubric:** the bundled PDF covers the core R3 study. Confirm with the course
   instructions whether a separate full-team report or particular submission name is required.

## Why supporting notebooks and original files remain in the ZIP

The final notebook copies the team's scientific cells unchanged and verifies their
sources and input hashes. Removing the canonical integrated notebook, the standalone
R3 source notebook, modules, data or original baseline artifacts would break Run All.
They are supporting references. Open the FINAL notebook for discussion.

Only one reference R3 study is included. Virtual environments, Git metadata,
caches, temporary workspaces, intermediate combined notebooks and duplicate
validation runs are excluded. The fresh review execution was performed outside
the submission folder, so its duplicate outputs do not inflate the ZIP.
