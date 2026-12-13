"""Verified full-test results, read straight from the result CSV files (requirement R9).
No number is typed in here; every table is a view of a file in solution/results/."""
from pathlib import Path
import pandas as pd

RES = Path(__file__).resolve().parents[1] / "solution" / "results"


def savings_table():
    """Test-period saving vs place_now (%), forecaster = ridge + ACI, plus RL means over 3 seeds."""
    b = pd.read_csv(RES / "baselines_aci.csv")
    rows = b.rename(columns={"saving_vs_place_now_%": "saving_%"})[
        ["policy", "D_g", "E_kg", "saving_%", "miss_rate", "overflow"]].copy()
    rows["std_%"] = float("nan")
    s = pd.read_csv(RES / "rl/rl_summary.csv")
    rl = pd.DataFrame({"policy": "RL-" + s.variant + " (mean of 3 seeds)", "D_g": s.D_g,
                       "saving_%": s["mean"], "std_%": s["std"]})
    return pd.concat([rows, rl], ignore_index=True)


def coverage_by_region():
    """ACI band coverage on the test period, mean over the 24 lead times, per region."""
    a = pd.read_csv(RES / "step3_aci_coverage.csv")
    return a.groupby("region").coverage.mean()


def forecast_mae():
    e = pd.read_csv(RES / "step3_forecast_error.csv")
    return e.groupby("forecaster").mae.mean()


def deadline_table():
    return pd.read_csv(RES / "step3_p3_miss.csv")


def loro_table():
    e = pd.read_csv(RES / "rl/rl_eval_all.csv")
    e = e[e.excluded != "none"]
    return e.pivot_table(index="excluded", columns="D_g", values="saving_vs_place_now_%")
