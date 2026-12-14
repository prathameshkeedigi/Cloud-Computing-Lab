# Dashboard — Requirements (SDLC step 1)

Purpose: a live, replayable view of the carbon-aware scheduler for the review. It shows jobs, the five
grid regions and the deadline safety rule in the project's own words (no Kubernetes terms; R12).
The dashboard **replays the real simulator** (`solution/src/sim.py`) with the real policies
(`solution/src/policies.py`) and the trained RL models (`solution/results/rl/models/`). It does not
compute any result of its own that is not traceable to these.

Location: `dashboard/` (code, tests), started from inside `dashboard/` with `streamlit run app.py`
(Streamlit reads `.streamlit/config.toml` from the folder it is started in). Run steps: `dashboard/README.md`.

## Stated choices

| # | Choice | Reason |
|---|---|---|
| S1 | Front end: Streamlit 1.56 with custom CSS; charts with Altair 6.1 | the user's choice; Altair ships with Streamlit and needs no internet |
| S2 | Forecaster: ridge + adaptive conformal (ACI), the one used for the headline results | same F, Q as `results/baselines_aci.csv` |
| S3 | A scenario = test-period jobs arriving in a window of 1–7 days, starting from empty regions | same simplification as the RL training episodes (`rl_env.py`) |
| S4 | Window savings are labelled "this window"; the full-test results are shown only in the Evidence tab, read from the CSV files | a short window is not the full test |
| S5 | The display (not the policy) uses the true runtime and the observed carbon to draw running jobs and per-hour CO₂ | it shows what happened; policies still see only the public `Obs` |
| S6 | RL models offered: `ua_s0` and `point_s0` (seed 0 of each variant) | one model per variant keeps the list short; all seeds are in the Evidence tab |
| S7 | Light theme with the dataviz reference palette; region colours = categorical slots 1–5 in fixed order | colour follows the region, never its rank |

## Rules the replay must obey (from `sim.py`)

- Policies see only public information: arrival a, deadline d, runtime estimate ŵ, processors, home,
  latest safe start ŝ, past carbon, forecast F and band Q, free capacity, calibration runtime ratios.
- HOLD is masked at t ≥ ŝ = ⌊d − Q_β·ŵ⌋ (the "latest safe start"); START in a region is masked when it
  lacks free processors.
- If HOLD is masked and no region has room, the job starts at home anyway (overflow).
- A started job runs to the end in one region (no migration).
- Emission of a job = p · Σ_k clip(w − k, 0, 1) · C[s + k, m] + D if m ≠ home.

## Requirements and acceptance tests

| ID | Requirement | Acceptance test (file) |
|---|---|---|
| R1 | The replay runs the real Sim and policy: per-job start, region and emission equal a plain `run_policy` run on the same jobs, for every offered policy | `test_backend.py::test_r1_replay_equals_run_policy` |
| R2 | The decision logger passes the policy the simulator's `Obs` unchanged and adds nothing; R1 holds with the logger on | `test_backend.py::test_r2_logger_is_transparent` |
| R3a | Region usage ≤ 128 processors in every hour, except hours with a recorded overflow start | `test_backend.py::test_r3_capacity` |
| R3b | Every job starts exactly once, in [a, max(a, ŝ)] | `test_backend.py::test_r3_start_window` |
| R3c | Queue size at hour t = number of jobs with a ≤ t < start | `test_backend.py::test_r3_queue` |
| R3d | Running jobs in a region at hour t = jobs with start ≤ t < start + ⌈w⌉ in that region | `test_backend.py::test_r3_running` |
| R4 | Per-hour CO₂ sums to the total of the job emissions, for the policy and for the place_now reference | `test_backend.py::test_r4_hourly_co2_sums` |
| R5 | Bad inputs are rejected with a clear error: unknown policy, D not in {0, 170, 510}, window outside the test period, days outside 1–7 | `test_backend.py::test_r5_validation` |
| R6 | The UI shows: scenario controls; playback (hour slider, step, play/pause); KPI tiles; 5 region cards (carbon now, capacity bar, running jobs, cleanest badge); job queue with slack and latest safe start; carbon chart and cumulative CO₂ chart with a now-cursor; decision log; Evidence tab | `test_app.py` (Streamlit AppTest) |
| R7 | No overlapping text and no horizontal overflow at 1366×768 and 1920×1080 | `dashboard/tests/layout_check.js` (headless Chrome) + inspected screenshots |
| R8 | Works offline: no CDN, no web fonts, no external requests from our code | `test_app.py::test_r8_no_external_urls` |
| R9 | Evidence numbers equal the result CSV files | `test_backend.py::test_r9_evidence_matches_csv` |
| R11 | Every component shows the same hour and the same numbers: KPI tiles, region cards, job queue, started list, both charts; checked for every policy and every hour in a quiet and a busy scenario, and on the rendered page | `test_components.py`, `test_app.py::test_r11_rendered_page_matches_simulator` |
| R12 | No Kubernetes terms (pod, node, taint, NoSchedule, Kubernetes) anywhere on the page or in the dashboard code and README: the simulator does not use Kubernetes, so the words would mislead (change request 2026-12-14) | `test_app.py::test_r12_no_kubernetes_terms` |
| R10 | Accessibility: status never by colour alone (icon + text label); legends on multi-series charts; tabular figures in tables | `test_app.py::test_r10_status_has_text` + screenshot review |

## Out of scope

- Training models or changing results from the dashboard.
- Multi-user hosting; the dashboard runs locally.
