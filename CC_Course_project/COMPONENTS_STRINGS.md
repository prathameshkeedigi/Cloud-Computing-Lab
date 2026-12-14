# COMPONENTS_STRINGS.md — Current Code and Architecture Status

Status date: 2026-12-14. Scope: the code in this folder (`solution/`, `dashboard/`). Documents in `docs/`,
`reports/`, `project_research/` and `architecture/` are described only where code depends on them.

## 1. What the system is

An offline **simulation** of carbon-aware batch-job scheduling. Every hour, each waiting job is either held
(wait) or started in one of five US electricity-grid regions. A policy (a fixed rule or a trained RL agent)
makes the decision. A safety rule ensures every job can still meet its deadline. The simulator then
computes the CO₂ the job really emitted.

There is **no real cluster, no container platform and no network service**. The jobs come from a 1998
supercomputer log (SDSC-SP2); the carbon data comes from 2024 grid records (EIA-930). Each region is
modelled as one data centre with 128 CPUs.

## 2. Folder map

| Path | Content |
|---|---|
| `solution/src/` | Python modules: data, simulator, forecaster, policies, RL environment, experiment scripts |
| `solution/tests/` | pytest tests of the simulator, forecaster and RL environment |
| `solution/data/processed/carbon_2024.csv` | Hourly carbon intensity (g CO₂/kWh), 12 regions, 2024 |
| `solution/data/raw/` | Not in git: EIA-930 files and the SDSC-SP2 job log (download steps in `solution/README.md`) |
| `solution/results/` | Result CSV files; `results/rl/models/*.zip` = 12 trained MaskablePPO models |
| `dashboard/` | Streamlit dashboard: `app.py`, `backend.py`, `components.py`, `evidence.py`, `style.css`, tests |
| `docs/` | Problem statement, solution approach, dashboard requirements |
| `PROJECT_STATUS.md` | Verification checkpoints C1–C18 |
| `presentation/` | Review deck (not in git yet) |

## 3. How the components are connected

```
 data/raw (EIA-930, SDSC-SP2)
        │
        ▼
 carbon_data.py ──► data/processed/carbon_2024.csv ──► contested.py ──► results/contested_subsets.csv
                                   │                     (chose the 5 regions)
                                   ▼
                               data.py  (load_carbon, load_jobs, split)
                                   │
              ┌────────────────────┼──────────────────────────┐
              ▼                    ▼                          ▼
         forecast.py            sim.py  ◄──────────────  policies.py
      (F forecast, Q band)  (hourly simulator,       (5 fixed rules, read Obs only)
              │              safety + capacity mask,         │
              │              realised emission)              │
              │                    ▲                         │
              │                    │                    rl_env.py (Gymnasium env,
              │                    │                    featurize, make_rl_policy)
              │                    │                         │
              ▼                    │                         ▼
   run_baselines.py ── run_step3.py ── train_rl.py ── summarise_rl.py
              │              │              │               │
              └──────────────┴──────► solution/results/*.csv, results/rl/models/*.zip
                                                  │
                     ┌────────────────────────────┴──────────────┐
                     ▼                                           ▼
          dashboard/backend.py                         dashboard/evidence.py
   (replays Sim + policy or RL model,              (reads result CSVs, no numbers
    builds per-hour Trace and snapshot)                typed in)
                     │                                           │
                     ▼                                           │
          dashboard/components.py  (HTML + Altair charts)        │
                     │                                           │
                     └──────────────►  dashboard/app.py  ◄───────┘
                                     (Streamlit page, 3 tabs)
```

Dependency rule: `sim.py` imports nothing from the project. `policies.py` imports only `sim`. `rl_env.py`
imports `sim` and `policies`. The dashboard imports `data`, `sim`, `policies`, `run_baselines.get_forecaster`
and (for RL) `rl_env`; it never changes them.

## 4. Interfaces ("API")

**There are no HTTP/REST API endpoints.** The project exposes:

### 4.1 The dashboard URL (local only)

`streamlit run app.py` from `dashboard/` serves `http://localhost:8501` (`server.address = "localhost"` in
`dashboard/.streamlit/config.toml`). Optional query parameters open a scenario directly
(`app.py::scenario_from_url`, validated by `backend.validate`):

| Parameter | Allowed values | Default |
|---|---|---|
| `policy` | `greedy_ua`, `rl_ua_s0`, `rl_point_s0`, `greedy_point`, `place_now`, `threshold_home`, `run_now_home` | `greedy_ua` |
| `D` | `0`, `170`, `510` (g CO₂ per job moved off its home region) | `170` |
| `start` | a date with the whole window inside 2024-11-01 … 2024-12-31 | `2024-11-04` |
| `days` | 1–7 | 3 |

An invalid value is ignored with an on-page error and the default scenario is shown.
Example: `http://localhost:8501/?start=2024-12-22&days=1`.

### 4.2 The policy interface (Python)

Every policy, rule or RL, is a function `policy(obs, hold_ok, start_ok) -> action`:
- `obs`: a `sim.Obs` (public information only, see 5.2);
- `hold_ok`: bool, False from the latest safe start onward;
- `start_ok`: bool array (5,), False for regions without enough free CPUs;
- `action`: `sim.HOLD` (−1) or a region index 0–4.

### 4.3 The simulator interface (Python)

`Sim.episode()` is a generator: it yields `(obs, hold_ok, start_ok)` for each waiting job each hour, receives
the action with `send()`, and returns a result dict with arrays `start`, `region`, `E` (g CO₂), `miss`
and counters `overflow`, `forced`. `run_policy(sim, policy)` drives it to the end.

## 5. Modules (`solution/src/`)

### 5.1 `data.py`
- Constants: `REGIONS = ["CISO","ERCO","ISNE","NYIS","TVA"]`, `CAPACITY = 128`, `P_PROC = 0.1` kW per CPU,
  `WINDOW = 12` h of waiting beyond the requested runtime, `SPLITS` (train Jan–Aug, calib Sep–Oct, test Nov–Dec 2024).
- `load_carbon(regions)` → `(C, slot_start, …)`: C is (hours × regions); missing hours interpolated.
- `load_jobs(slot_start, seed=0)` → job table: arrival, deadline, `w_hat` (requested runtime), `w` (true runtime),
  `procs`, `home` (random, seed 0).
- `split(jobs, name, T)`, `split_slots(slot_start)`, `summary()`.

### 5.2 `sim.py` (the core)
- `JobPublic` (idx, a, d, w_hat, procs, home, s_hat, p_kw) and `Obs` (t, job, F[t], Q[t], past carbon, free CPUs, ratios).
- Hidden from policies: true runtime `w`, and carbon of the current and future hours.
- `Sim(C, jobs, F, Q, ratios_calib, beta=0.05, D=0.0, capacity=128, p_proc=0.1, past_len=168)`.
- `_mask(t, j, free)`: HOLD not allowed from ŝ = ⌊d − Q_β·ŵ⌋ (latest safe start); START not allowed where CPUs are short.
- Overflow: HOLD not allowed and no region has room → the job starts at home and is counted.
- `realised_emission(C, s, m, w, p_kw)` = p · Σ clip(w − k, 0, 1) · C[s + k, m]; D is added if m ≠ home.
- `run_policy(sim, policy)`; `hindsight_bound(sim)` (uses hidden values; a bound, not a policy).

### 5.3 `forecast.py`
- `seasonal_naive(C)`: same hour yesterday.
- `ridge_conformal(C, train_end, calib_end, alpha=0.10, lam=1.0, method="split"|"aci", gamma=0.05)` → `F`, `Q`
  of shape (T, 24, R). Features: last 24 h, same 24 h a week earlier, hour of day (sin/cos).
- No-leak rule: F[t] reads C[0..t−1] only (tested).

### 5.4 `policies.py`
`POLICIES` = `run_now_home`, `place_now` (P31 reference), `threshold_home` (P01 style), `greedy_point`,
`greedy_ua` (ours: band F + Q and expected runtime overlap). Each reads only `Obs`.

### 5.5 `rl_env.py`
`DispatchEnv` (Gymnasium): one episode = jobs of a random 7-day training window. Action 0 = HOLD,
1–5 = START in the region ranked 1st–5th by estimated cost. Masks from `Sim`. Reward = −(E − E_run-now-home)/1000.
`featurize(...)`, `make_rl_policy(model, variant)` returns a function with the policy interface (4.2).

### 5.6 Experiment scripts
| Script | Output |
|---|---|
| `carbon_data.py` | `data/processed/carbon_2024.csv` |
| `contested.py` | `results/contested_subsets.csv` |
| `run_baselines.py [seasonal|ridge|aci]` | `results/baselines_<fc>.csv` (+ `get_forecaster`, used by the dashboard) |
| `run_step3.py` | `results/step3_*.csv` (forecast error, coverage, deadline stress test, ablation) |
| `train_rl.py --variant ua|point --seed N [--exclude R]` | `results/rl/models/*.zip`, `eval_*.csv`, `curve_*.csv`, logs |
| `summarise_rl.py` | `results/rl/rl_summary.csv` |

## 6. Dashboard (`dashboard/`)

| File | Role | Depends on |
|---|---|---|
| `backend.py` | `load_context()` (carbon, test jobs, F, Q, ratios), `get_policy(name)`, `validate(...)`, `replay(sim, policy)` (logs every decision), `build_trace(...)` → `Trace` (per-hour usage, running, queue, CO₂ for the policy and for place_now, decisions, totals), `snapshot(trace, k)` (state at hour k) | `data`, `sim`, `policies`, `run_baselines`, `rl_env`, sb3-contrib |
| `components.py` | Pure builders, no Streamlit: `kpi_tiles`, `region_cards`, `queue_panel`, `started_panel`, `carbon_chart`, `co2_chart`, `region_legend`, `badge`, `fmt_kg`, `fmt_co2` | `backend` |
| `evidence.py` | `savings_table`, `coverage_by_region`, `forecast_mae`, `deadline_table`, `loro_table` (read CSVs) | `solution/results/` |
| `app.py` | Streamlit page: tab 1 Live replay (scenario form, playback, tiles, region cards, charts, decision log, queue, started list), tab 2 Evidence, tab 3 Simulation rules | all of the above |
| `style.css` | Page styles (class names `.node`, `.pod`, `.kpi`, …) | — |
| `.streamlit/config.toml` | Theme, localhost only, no usage statistics | — |
| `tests/test_backend.py` | R1–R5, R9: replay equals `run_policy`, capacity, queue, CO₂ sums, validation, evidence = CSV | — |
| `tests/test_components.py` | R11: every component shows the same numbers for every policy and hour | — |
| `tests/test_app.py` | R6, R8, R10, R11 on the running page (Streamlit AppTest) | — |
| `tests/layout_check.js` | R7: no overlap/overflow in headless Chrome (optional; needs Node.js) | — |

Requirements R1–R11 and stated choices S1–S7: `docs/dashboard_requirements.md`.

## 7. Tests and how to run

```
cd /d %USERPROFILE%\Desktop\Cloud-Computing-Lab\CC_Course_project
python -m pytest solution\tests -q      (25 passed, Session 32)
python -m pytest dashboard\tests -q     (61 passed, Session 32)
cd dashboard
streamlit run app.py
```

## 8. Kubernetes terminology: inventory and impact (change request 2026-12-14)

The simulator does not use Kubernetes. The dashboard borrowed three Kubernetes words as a display
metaphor (job = "pod", region = "node", safety rule = "taint `hold=NoSchedule`"). This can mislead a reader
into thinking Kubernetes was used. **Only the dashboard and the documents describing it are affected;
`solution/` has no such term** (grep hits for "taint" there are inside the word "uncertainty").

| Location | What it contains | Connected to |
|---|---|---|
| `dashboard/app.py` | Header sentence; section titles "Regions (nodes)", "Pods (jobs)"; decision-log column "Pod", "No (taint)"; empty-state text; Rules tab table "Kubernetes idea → Here" | `components.py`, `backend.py` (column `pod`) |
| `dashboard/components.py` | Function `node_cards`; HTML classes `node*`, `pod*`, `pod-taint`; visible text "Pods in this window", "Pod queue", "Taint hold=NoSchedule …", "Forced by taint", "pods scheduled", "No pod …", "Running pods", "Waiting pods" | `app.py`, `style.css`, `tests/test_components.py`, `tests/layout_check.js` |
| `dashboard/backend.py` | Job label column `pod` with values `pod-<id>`; `dec["pod"]`; comments | `components.py`, `app.py` |
| `dashboard/style.css` | Classes `.nodes`, `.node*`, `.pod*`, `.pod-taint` | `components.py`, `layout_check.js` |
| `dashboard/tests/*` | Selectors and comments using `pod`/`node` | the code above |
| `dashboard/README.md`, `docs/dashboard_requirements.md`, `README.md` (line 61), `PROJECT_STATUS.md` (line 9) | Describe the pod/node/taint mapping | documentation only |

Not changed (stated): `docs/project_overview.md` and `docs/research_methodology.md` name Kubernetes only as an
example of real-world orchestrators in the literature context, not as part of this project;
`architecture/README.md` is a pre-implementation draft that uses "Nodes" in the generic sense;
`PROJECT_STATUS.md` checkpoint C18 is a dated record and stays as written (a new checkpoint records the change).
"Node.js" in the dashboard README is the JavaScript runtime used by the optional layout check.

Replacement words: pod → **job**, node → **region**, taint → **safety rule / latest safe start**.

**Status: done (2026-12-14), checkpoint C19 in `PROJECT_STATUS.md`.** Every row above was changed with the
replacement words. Code renames: `node_cards` → `region_cards`; classes `node*` → `region*`, `pod*` → `job*`,
`pod-taint` → `job-deadline`; column `pod` ("pod-<id>") → `name` ("job-<id>"); tab "Rules and mapping" →
"Simulation rules". Guarded by `dashboard/tests/test_app.py::test_r12_no_kubernetes_terms` (requirement R12).
