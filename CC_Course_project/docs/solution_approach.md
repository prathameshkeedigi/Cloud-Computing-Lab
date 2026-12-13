# Solution Approach — Uncertainty-Aware, Safety-Masked Carbon-Aware Dispatcher

Status: implemented and tested (checkpoints C12–C17 in `PROJECT_STATUS.md`). Dashboard done (`dashboard/`, checkpoint C18); the final report is not yet done.

## 1. Problem

Cloud jobs arrive online. For each waiting job, every hour, the scheduler chooses **HOLD** or **START in region m**. A job cannot move after it starts. The goal is to minimise total grams of CO₂ while meeting each job's deadline.

## 2. Gaps addressed (from `reports/Verified_Gaps_and_Problem_Statement.md`)

| Gap | Statement | How this solution addresses it |
|---|---|---|
| G-U1 | RL cloud schedulers use point carbon forecasts without uncertainty | Ridge forecaster plus **adaptive conformal** bands; the band is part of the decision |
| G-U2 | Schedulers assume the job runtime is known | The scheduler sees only the user's estimate ŵ. Runtime uncertainty comes from the ratio w/ŵ measured on calibration jobs. A **safety mask** forbids waiting past the latest safe start |
| G-C | No held-out-region test | Region-agnostic features and actions; **leave-one-region-out** test |

## 3. Components

1. **Data** (C12, C13)
   - Hourly carbon intensity for 5 US grid regions (CISO, ERCO, ISNE, NYIS, TVA), computed from EIA-930 2024 generation by fuel. Emission factors come from P25 Table 1.
   - The 5 regions are *contested*, as defined in P31: no region is the cleanest more than 90 % of the time.
   - Jobs come from the SDSC-SP2 trace (Parallel Workloads Archive), which records both the requested and the actual runtime.
   - Periods: Jan–Aug train, Sep–Oct calibration, Nov–Dec test.
2. **Simulator** (`solution/src/sim.py`, C14)
   - Hourly slots, with a capacity of 128 processors per region.
   - The scheduler sees only public information. The true runtime and the current or future carbon are hidden.
3. **Forecaster + bands** (`solution/src/forecast.py`, C15, C16)
   - Ridge regression per region gives a 24-hour forecast.
   - Adaptive conformal inference (Gibbs & Candès 2021) gives the bands, with delayed feedback handled by interleaved copies.
4. **Safety mask**: HOLD is forbidden once t ≥ ŝ = ⌊d − Q_β·ŵ⌋. Here Q_β is the 95 % quantile of w/ŵ on calibration jobs.
5. **Policies**
   - Rule `greedy_ua` (`solution/src/policies.py`): picks the start hour and region with the lowest expected cost. It uses the upper band and the expected runtime overlap.
   - RL agent: MaskablePPO with ranked-region actions (`solution/src/rl_env.py`, `solution/src/train_rl.py`).

## 4. What is proved and what is measured

| ID | Claim | Status |
|---|---|---|
| P1 | Expected emission = power × Σ E[overlap of the job with hour k] × carbon of hour k (linearity of expectation) | Proved; Monte-Carlo test passes |
| P2 | Adaptive bands: long-run miscoverage stays within (max(α, 1−α) + γ)/(γn) of α for **any** data sequence | Proved (Gibbs & Candès 2021). The bound holds in every cell on real data (test). Measured coverage: 90.5 % (target 90 %) |
| P3 | Deadline-miss probability ≤ β = 5 % for **any** policy, if calibration and test jobs are exchangeable | Proved under that assumption. Tested on synthetic data with a worst-case policy. On real data, misses are ≤ 0.03 %, but the assumption did not hold (9.1 % vs 4.9 % of jobs exceed Q_β); whole-hour slack absorbed it |
| P4 | Hindsight bound ≤ every policy | Proved; holds in all runs |
| P5 | No information leak | 25 tests. 12 deliberately injected leaks or bugs were all caught |

## 5. Results (test period Nov–Dec 2024, 6,575 jobs)

Saving in total CO₂ versus `place_now`, which places each job in the cleanest region immediately (the reference P31 requires). D = grams added for running a job outside its home region (data transfer).

| Policy | D = 0 | D = 170 g | D = 510 g | Source |
|---|---|---|---|---|
| run_now_home (no carbon awareness) | −15.07 % | −8.73 % | −2.60 % | `solution/results/baselines_aci.csv` |
| greedy_point (point forecast, runtime = ŵ) | 1.21 % | 2.26 % | 3.64 % | same |
| **greedy_ua (this work, rule)** | 2.01 % | **4.83 %** | **6.67 %** | same |
| RL point (3 seeds, mean ± sd) | 2.15 ± 0.09 % | 3.10 ± 0.08 % | 4.68 ± 0.25 % | `solution/results/rl/rl_summary.csv` |
| **RL uncertainty-aware (this work, 3 seeds)** | **2.17 ± 0.07 %** | 4.18 ± 0.05 % | 6.24 ± 0.00 % | same |
| Hindsight bound (uses hidden data, not a policy) | 7.15 % | 9.04 % | 11.43 % | `solution/results/baselines_aci.csv` |

**Findings:**
- **Uncertainty pays.** At D = 170 and 510, the uncertainty-aware version beats the point version, for both the rule and the RL agent. The ablation in `solution/results/step3_ablation.csv` shows that the runtime part and the band part each help.
- **The rule is the strongest policy.** `greedy_ua` is best at D = 170 and 510. RL is best only at D = 0, and only by 0.15 points.
- **G-C is not met by RL.**
  - Models trained without one region score −2.4 % to −7.6 % at D = 0 when that region appears at test time (`solution/results/rl/rl_eval_all.csv`).
  - `greedy_ua` needs no training, so it works unchanged on any set of regions.
- **Deadlines:** the miss rate is 0 in all main runs.

## 6. Limits (stated, not hidden)

- **Assumptions:**
  - Power is 0.1 kW per processor.
  - Home regions are assigned at random.
  - Deadline = arrival + requested time + 12 h.
  - The 1998 job trace is replayed on 2024 carbon data.
  - Carbon intensity is production-based (imports are ignored).
- **Statistical scope:** one test period, 3 seeds, and no significance tests.
- **Test-data disclosure:** the first adaptive-band version was rejected after its test result was seen (C16).

## 7. Reproduce

```
cd solution
python src/carbon_data.py PJM,MISO,ERCO,SWPP,SOCO,CISO,TVA,FPL,NYIS,DUK,ISNE,BPAT   # needs raw EIA files in data/raw (C12)
python -m pytest -q tests        # 25 tests
python src/run_baselines.py aci
python src/run_step3.py
python src/train_rl.py --variant ua --seed 0 --steps 500000
python src/summarise_rl.py
```
