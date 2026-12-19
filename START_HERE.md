# Start Here

Open `Coastal_Pollution_Monitoring_FINAL.ipynb` for the complete R1, R2, R3, XOF, and decision-sensitivity presentation.

Open `Web_App/Coastal_Pollution_Monitoring.html` or run `OPEN_WEB_APP.cmd` for the offline dashboard.

## Run the Integrated R1/R2 Notebook

```powershell
py -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
.\.venv\Scripts\python.exe -m nbconvert --to notebook --execute --inplace --ExecutePreprocessor.timeout=1200 Coastal_Pollution_Monitoring_Integrated.ipynb
```

## Run the R3 Study

```powershell
py -3.13 -m venv R3/.venv313
R3/.venv313\Scripts\python.exe -m pip install -r R3/requirements-r3.txt
R3/.venv313\Scripts\python.exe -m nbconvert --to notebook --execute --inplace --ExecutePreprocessor.timeout=1200 Coastal_Pollution_Monitoring_FINAL.ipynb
```

Generated evidence is written under `R3/final_results/` and temporary workspaces are excluded from source control.
