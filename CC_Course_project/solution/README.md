# solution/ — Code, Data, Tests and Results

The method, proofs and results are explained in [`../docs/solution_approach.md`](../docs/solution_approach.md).
Verification checkpoints C12–C17 are in [`../PROJECT_STATUS.md`](../PROJECT_STATUS.md).

## Folder map

| Path | Content |
|---|---|
| `src/carbon_data.py` | EIA-930 generation by fuel → hourly gCO₂/kWh per region (factors: P25 Table 1) |
| `src/contested.py` | P31 "contested" check; picks the 5-region set (CISO, ERCO, ISNE, NYIS, TVA) |
| `src/data.py` | Loads carbon and jobs; stated modelling choices; train / calib / test periods |
| `src/sim.py` | Simulator: hourly slots, capacity, safety mask, realised emissions, hindsight bound |
| `src/forecast.py` | Seasonal-naive forecaster; ridge forecaster with split or adaptive conformal (ACI) bands |
| `src/policies.py` | Rules: run_now_home, place_now, threshold_home, greedy_point, greedy_ua |
| `src/rl_env.py` | Gymnasium environment for MaskablePPO (region-agnostic ranked actions) |
| `src/train_rl.py` | Train one RL model, select the checkpoint on Sep–Oct, test once on Nov–Dec |
| `src/run_baselines.py`, `src/run_step3.py`, `src/summarise_rl.py` | Produce the result files |
| `tests/` | 25 tests: identities, no-leak, conformal coverage, miss bound, reward accounting |
| `data/processed/carbon_2024.csv` | Hourly carbon intensity, 12 regions, 2024 (built by `carbon_data.py`) |
| `data/raw/` | Not in git (about 90 MB); download as below |
| `results/` | All CSV results cited in the docs; `results/rl/models/*.zip` = 11 trained agents |

## Setup (Windows CMD)

Versions used: Python 3.13.5; packages in `requirements.txt`.

```
cd /d %USERPROFILE%\Desktop\Cloud-Computing-Lab\CC_Course_project\solution
pip install -r requirements.txt
```

Raw data (only needed to rebuild `data/processed/carbon_2024.csv` or the jobs). Save into `data\raw\`:

| File | URL | MD5 |
|---|---|---|
| `EIA930_BALANCE_2024_Jan_Jun.csv` | https://www.eia.gov/electricity/gridmonitor/sixMonthFiles/EIA930_BALANCE_2024_Jan_Jun.csv | 75669ae2c4b02d635930e815510e5059 |
| `EIA930_BALANCE_2024_Jul_Dec.csv` | https://www.eia.gov/electricity/gridmonitor/sixMonthFiles/EIA930_BALANCE_2024_Jul_Dec.csv | 545f301108bbfd933e724a08de948651 |
| `SDSC-SP2-1998-4.2-cln.swf.gz` | https://www.cs.huji.ac.il/labs/parallel/workload/l_sdsc_sp2/SDSC-SP2-1998-4.2-cln.swf.gz | 0da1d04fe168bf8bbe0e7912d657761f |

The job log is from the Parallel Workloads Archive (Feitelson et al.); educational use is permitted with its copyright notice kept.
**The job log is required to run the simulator and tests** (jobs are read from it directly).

## Run

```
python -m pytest -q tests
python src\carbon_data.py PJM,MISO,ERCO,SWPP,SOCO,CISO,TVA,FPL,NYIS,DUK,ISNE,BPAT
python src\contested.py
python src\run_baselines.py aci
python src\run_step3.py
python src\train_rl.py --variant ua --seed 0 --steps 500000
python src\summarise_rl.py
```

Times on the machine used (16 cores): tests about 45 s; one baseline run about 2 min; one RL model about 28 min
(11 were trained in parallel).
