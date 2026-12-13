"""Run every non-learned policy on the TEST period and write results/baselines_<forecaster>.csv.

Saving (%) is measured against place_now (carbon-aware placement, the reference required by P31.md
lines 400-403). Hindsight bound uses hidden values and is reported only as a bound.
Usage: python src/run_baselines.py [seasonal|ridge]
"""
import sys
import time
from pathlib import Path
import numpy as np
import pandas as pd

import data
import forecast
from sim import Sim, run_policy, hindsight_bound
from policies import POLICIES

ROOT = Path(__file__).resolve().parents[1]


def get_forecaster(name, C, ss):
    if name == "seasonal":
        return forecast.seasonal_naive(C)
    if name == "ridge":
        return forecast.ridge_conformal(C, *data.split_slots(ss))
    if name == "aci":
        return forecast.ridge_conformal(C, *data.split_slots(ss), method="aci")
    raise ValueError(name)


def main(fc="seasonal", D_values=(0.0, 170.0, 510.0), beta=0.05):
    C, ss, _ = data.load_carbon()
    jobs = data.load_jobs(ss)
    test = data.split(jobs, "test", len(C))
    calib = data.split(jobs, "calib", len(C))
    ratios = (calib.w / calib.w_hat).to_numpy()
    F, Q = get_forecaster(fc, C, ss)
    rows = []
    for D in D_values:
        mk = lambda: Sim(C, test, F, Q, ratios, beta=beta, D=D)
        lb = hindsight_bound(mk()).sum()
        for name, pol in POLICIES.items():
            t0 = time.time()
            r = run_policy(mk(), pol)
            rows.append({"forecaster": fc, "D_g": D, "policy": name, "E_kg": r["E"].sum() / 1000,
                         "miss_rate": r["miss"].mean(), "overflow": r["overflow"], "forced": r["forced"],
                         "off_home_share": float((r["region"] != test.home.to_numpy()).mean()),
                         "mean_delay_h": float((r["start"] - test.a.to_numpy()).mean()),
                         "secs": round(time.time() - t0, 1)})
        rows.append({"forecaster": fc, "D_g": D, "policy": "HINDSIGHT_BOUND (uses hidden values)",
                     "E_kg": lb / 1000})
    df = pd.DataFrame(rows)
    ref = df[df.policy == "place_now"].set_index("D_g").E_kg
    df["saving_vs_place_now_%"] = 100 * (1 - df.E_kg / df.D_g.map(ref))
    (ROOT / "results").mkdir(exist_ok=True)
    out = ROOT / f"results/baselines_{fc}.csv"
    df.round(4).to_csv(out, index=False)
    print("jobs", len(test), "Q_beta", round(Sim(C, test, F, Q, ratios, beta=beta).Qb, 4))
    print(df.round(3).to_string(index=False))
    print("wrote", out)


if __name__ == "__main__":
    main(sys.argv[1] if len(sys.argv) > 1 else "seasonal")
