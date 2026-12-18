# Coastal Pollution Monitoring — team submission

Prepared and reviewed on **18 December 2026** from repository revision `8330577`
(the commit that adds the web app).

## Open these two items first

1. **Interactive web app:** open [Web_App/Coastal_Pollution_Monitoring.html](Web_App/Coastal_Pollution_Monitoring.html)
   in Chrome or Edge. Windows users can double-click `OPEN_WEB_APP.cmd`.
   Choose **Go straight to the tools** for the live discussion, or start the story.
2. **Complete project notebook:** open [Coastal_Pollution_Monitoring_FINAL.ipynb](Coastal_Pollution_Monitoring_FINAL.ipynb)
   in VS Code with notebook support, or Jupyter. Its saved code outputs and 22 figures
   are included; viewing them does not require rerunning the experiments.

**Extract the whole ZIP before opening either file.** Keep the folder structure.
The notebook needs its supporting data, Python modules and original source notebooks
when Run All is used. The web app is a single self-contained HTML file.

## What to use for discussion

- [Review and demonstration guide](Submission_Review/REVIEW_AND_DEMO_GUIDE.md):
  findings, validation, important limitations and a suggested presentation route.
- [Final notebook changes and discussion guide](docs/FINAL_NOTEBOOK_CHANGES_AND_DISCUSSION_GUIDE.md):
  full explanations of the integration and both additional sections.
- [Core R3 report](R3/final_results/20261208T163225Z_5e846e78/R3/official/R3_Report.pdf):
  the core comparative study; the final notebook also covers the full team workflow
  and later optional sensitivity analysis.

## Running the web app

Opening the HTML directly was tested successfully in Chrome, without a server.
No Python installation, Node.js installation, account or API key is needed for it.
Use a browser that supports **WebGL2**. The app embeds its fonts, JavaScript,
scientific data, images, models and media. It can run offline after extraction.
The HTML is about 31 MB because these resources are inside it. Allow the initial
"Building the coast" screen to finish. Sound starts only when the story is started.

If your browser restricts local files, run a local server from this folder:

```powershell
py -m http.server 8765 --bind 127.0.0.1
```

Then open `http://127.0.0.1:8765/Web_App/Coastal_Pollution_Monitoring.html`.
Stop the server with Ctrl+C after the discussion.

## Running the notebook again

Use Python 3.13. From this extracted folder in PowerShell:

```powershell
py -3.13 -m venv R3/.venv313
R3/.venv313/Scripts/python.exe -m pip install -r R3/requirements-r3.txt
R3/.venv313/Scripts/python.exe -B R3/execute_final_notebook.py
```

Installing dependencies needs an internet connection; the notebook computation
uses local project data. Do not combine the root and R3 exact-pin requirements.
The runner starts a clean kernel and uses an isolated copy so original R1/R2 files
and saved reference results are preserved. Each execution exports new files to
`R3/final_results/<run-id>/`. For interactive Run All, select the same environment,
restart the kernel, and start from this folder.

## Package contents

| Item | Purpose |
|---|---|
| `Coastal_Pollution_Monitoring_FINAL.ipynb` | Main discussion notebook: R1, R2, R3, XOF and decision sensitivity |
| `Web_App/` | Latest offline interactive dashboard and short operating instructions |
| `Submission_Review/` | New review notes, fresh execution evidence and repeatable dashboard consistency checks |
| `R3/final_results/20261208T163225Z_5e846e78/` | One authoritative final R3 study, including raw runs, bonus results and test logs |
| `src/`, `data/`, `tests/`, `R3/*.py` | Scientific code, saved dataset, checks and final execution support |
| Integrated and standalone R3 notebooks | Original scientific source references used by preservation checks; the FINAL notebook is the entry point |
| Other original tracked files | Original R1/R2 evidence and documentation preserved for traceability |
| `SUBMISSION_MANIFEST.json` | SHA-256 inventory of all other submitted files |

Environments, Git metadata, caches, temporary workspaces, intermediate all-team
drafts and duplicate validation runs are excluded. Source files and the original
web app are preserved without scientific changes. This package has not been
uploaded to a course portal or sent to anyone.
