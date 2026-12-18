# Final notebook: run and review

Open `Coastal_Pollution_Monitoring_FINAL.ipynb` from the repository root.
The integrated R1/R2 notebook and the standalone R3 notebook are retained as
scientific source references; the FINAL notebook contains their combined work.

Create a clean Python 3.13 environment, then run:

```powershell
py -3.13 -m venv R3/.venv313
R3/.venv313/Scripts/python.exe -m pip install -r R3/requirements-r3.txt
R3/.venv313/Scripts/python.exe -B R3/execute_final_notebook.py
```

Do not combine the root and R3 exact-pin requirements files. The final runner
uses its own temporary kernel and runs the original code in an isolated copy.
New runs go under `R3/final_results/<run-id>/`. Existing evidence is preserved.
Do not run the original integrated notebook in place: its cells overwrite results.

The delivered reference study is in
`R3/final_results/20261208T163225Z_5e846e78/R3/official/`.
It includes the 15-run raw archives, summaries, figures, core report, and optional
12-scenario sensitivity. Sibling `official_validation/` contains test logs.
See `docs/FINAL_NOTEBOOK_CHANGES_AND_DISCUSSION_GUIDE.md` for interpretation.

`preservation_baseline.json` protects the 67 original R1/R2 files.
`publication_preservation_baseline.json` additionally protects published runtime
inputs, without requiring local drafts or earlier validation runs. Keep original
file bytes unchanged; the tracked `.gitattributes` specifies LF text line endings.
If a preservation check fails, inspect the changed file rather than regenerating
the baseline to bypass it. The final notebook's scientific cells remain unchanged.

Earlier builders, intermediate notebooks, environments and duplicate runs are
local development history and are intentionally excluded from publication.
