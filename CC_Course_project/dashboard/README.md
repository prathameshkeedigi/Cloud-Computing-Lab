# Dashboard: live replay of the carbon-aware scheduler

A Streamlit page that replays the real simulator (`solution/src/sim.py`) with the real policies and the trained RL
models, hour by hour: which jobs wait, which start, in which grid region, and when the deadline safety rule
(latest safe start) forces a start. Requirements, stated choices and the test for each requirement:
[`docs/dashboard_requirements.md`](../docs/dashboard_requirements.md). Verification: `PROJECT_STATUS.md` checkpoint C18.

## 1. Run it (Windows CMD)
```
cd /d %USERPROFILE%\Desktop\Cloud-Computing-Lab\CC_Course_project
pip install -r solution\requirements.txt -r dashboard\requirements.txt
cd dashboard
streamlit run app.py
```
- Start it **from inside `dashboard\`**: Streamlit reads the theme and the offline settings from `dashboard\.streamlit\config.toml` in the current folder.
- The page opens at `http://localhost:8501`. The server listens on this computer only (`server.address = "localhost"`).
- The first load is slower than later ones: it reads the carbon data and fits the forecaster once, then caches them.
- No internet is needed: no CDN, no web fonts, usage statistics off.

## 2. What the page shows
| Tab | Content |
|---|---|
| Live replay | Scenario form (policy, transfer cost D, window start, 1–7 days) → **Run replay**. Playback: back / play / forward, speed, hour slider. KPI tiles, 5 region cards (carbon now, CPUs used, running jobs, status badges), carbon chart, cumulative CO₂ vs `place_now`, decision log, job queue (slack and latest safe start per job), jobs started this hour |
| Evidence · full test period | Full-test results read from `solution/results/*.csv` when the page loads (savings, forecast coverage and error, deadline safety, leave-one-region-out) |
| Simulation rules | The rules of the simulator (job, region, policy, safety rule, resource fit, overflow, no migration) and where each is in the code; what every policy can and cannot see |

- Window numbers are for **that window only**; the full-test results are in the Evidence tab.
- A scenario can be opened from the address bar, e.g. a busy day:
  `http://localhost:8501/?start=2024-12-22&days=1` (also `policy=` and `D=`; an invalid value shows an error and the default scenario).
- Window start must lie in the test period, 2024-11-01 to 2024-12-31 (the window must end by 2025-01-01).

## 3. Files
| File | Role |
|---|---|
| `app.py` | Streamlit page: state, controls, layout |
| `backend.py` | Runs Sim + policy, logs each decision, builds the per-hour trace; `snapshot()` = state at one hour |
| `components.py` | Pure HTML / Altair builders for tiles, cards, panels and charts (no Streamlit; tested directly) |
| `evidence.py` | Reads the result CSV files for the Evidence tab |
| `style.css`, `.streamlit/config.toml` | Styling and theme (dataviz reference palette) |
| `tests/` | `test_backend.py` (R1–R6, R9), `test_components.py` (R11), `test_app.py` (UI, R6, R8, R10, R11), `layout_check.js` (R7) |

## 4. Tests
```
cd /d %USERPROFILE%\Desktop\Cloud-Computing-Lab\CC_Course_project\dashboard
python -m pytest tests -q
```
Expected: `62 passed` (about 1 min).

Layout check (R7, optional; needs Node.js and Google Chrome). Install the browser driver once, outside the repository:
```
mkdir %USERPROFILE%\ui_check && cd /d %USERPROFILE%\ui_check && npm i puppeteer-core@23
```
Then, with the app running on port 8599 (`streamlit run app.py --server.port 8599`) in another window:
```
cd /d %USERPROFILE%\Desktop\Cloud-Computing-Lab\CC_Course_project\dashboard
set NODE_PATH=%USERPROFILE%\ui_check\node_modules
node tests\layout_check.js http://localhost:8599
```
It opens a normal and a busy scenario at 1366×768 and 1920×1080, visits the 3 tabs, and reports overlapping or
clipped text, horizontal overflow and external requests. Screenshots go to `tests\screens\` (git-ignored).
If Chrome is not at `C:\Program Files\Google\Chrome\Application\chrome.exe`, set `CHROME` to its path first.
