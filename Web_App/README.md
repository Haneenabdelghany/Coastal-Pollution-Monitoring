# Interactive coastal monitoring dashboard

Open **Coastal_Pollution_Monitoring.html** in Chrome or Edge after extracting the ZIP.
This is the complete app, including its assets and data; no separate build is needed.
Opening it directly as a local file was tested in Chrome on Windows.

Navigation:

- **Story:** an optional illustrated introduction with sound.
- **Map:** move stations, inspect the three objectives and explore an outage.
- **Swarm:** replay saved official runs, or select the separately labelled live sandbox.
- **Decision:** change the risk cap and morning demand; compare official and stressed choices.
- **Results:** compare the three methods over the five official seeds.
- **Rastrigin test:** replay the separate PSO benchmark with its known minimum.

Official results come from the notebook's saved 15-run study. Sandbox searches
use a JavaScript random generator and are demonstrations, not replacement official
experiments. Extra slider settings rescore the same saved 722 layouts; they do not
run another coastal optimization.

WebGL2 is required. If local-file loading is restricted, use the local-server
instructions in `../START_HERE.md`. Do not try the historical `webapp/serve.py`
or `webapp/tools/export_data.py` paths mentioned by the app's generic data-error
message: those development scripts are not part of this single-file distribution.
Its embedded licences and asset credits are retained inside the HTML.
